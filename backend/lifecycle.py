"""Operations that change a claim, and the rules they enforce."""

import json
import sqlite3
from datetime import UTC, datetime
from decimal import Decimal

from fastapi import APIRouter, HTTPException

from backend import db
from backend.models import (
    Claim,
    DecisionInput,
    PaymentInput,
    SignOffInput,
    Step,
    StepInput,
)
from backend.records import claim_row, claim_view

router = APIRouter(prefix="/api/claims/{claim_id}")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _cents(amount: Decimal) -> int:
    return int(amount * 100)


def _approval_limit_cents(connection: sqlite3.Connection) -> int:
    company = json.loads(db.document(connection, "company.json"))
    return _cents(Decimal(str(company["payout_approval_limit"])))


def _set_status(connection: sqlite3.Connection, claim_id: str, status: str) -> None:
    connection.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ?", (status, claim_id)
    )


def _pay(connection: sqlite3.Connection, claim_id: str, amount_cents: int) -> None:
    """Pay a claim, if every payment rule allows it."""
    decision = connection.execute(
        "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    claim = claim_view(connection, claim_id)
    if decision is None or decision["decision"] != "approve":
        raise HTTPException(409, "Only an approved claim can be paid")
    if claim.payment:
        raise HTTPException(409, "This claim has already been paid")
    if amount_cents != decision["payout_cents"]:
        raise HTTPException(409, "The amount must equal the approved payout")
    over_limit = amount_cents > _approval_limit_cents(connection)
    if over_limit and claim.sign_off is None:
        raise HTTPException(409, "This payout is waiting for a handler's sign-off")
    connection.execute(
        "INSERT INTO payments VALUES (?, ?, ?)", (claim_id, amount_cents, _now())
    )


@router.post("/start", operation_id="start_claim")
def start_claim(claim_id: str) -> Claim:
    """Start work on a claim, clearing the steps of any earlier run."""
    with db.transaction() as connection:
        status = claim_row(connection, claim_id)["status"]
        if status not in ("waiting", "in_progress"):
            raise HTTPException(409, "This claim already has a decision")
        _set_status(connection, claim_id, "in_progress")
        connection.execute("DELETE FROM steps WHERE claim_id = ?", (claim_id,))
        return claim_view(connection, claim_id)


@router.post("/steps", operation_id="add_step")
def add_step(claim_id: str, step: StepInput) -> Step:
    """Record one step of the agent's work on a claim."""
    created_at = _now()
    with db.transaction() as connection:
        if claim_row(connection, claim_id)["status"] == "waiting":
            raise HTTPException(409, "Work on this claim has not started")
        cursor = connection.execute(
            "INSERT INTO steps (claim_id, kind, text, created_at) VALUES (?, ?, ?, ?)",
            (claim_id, step.kind, step.text, created_at),
        )
    return Step(
        **step.model_dump(), step_id=cursor.lastrowid or 0, created_at=created_at
    )


@router.get("/steps", operation_id="list_steps")
def list_steps(claim_id: str) -> list[Step]:
    """List the steps of the agent's work on a claim, oldest first."""
    with db.transaction() as connection:
        claim_row(connection, claim_id)
        rows = connection.execute(
            "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
        )
        return [Step(**dict(row)) for row in rows.fetchall()]


@router.post("/decision", operation_id="record_decision")
def record_decision(claim_id: str, decision: DecisionInput) -> Claim:
    """Record the decision on a claim that is in progress."""
    payout = _cents(decision.payout)
    if (decision.decision == "approve") != (payout > 0):
        raise HTTPException(
            409, "An approval needs a payout above zero; other decisions pay zero"
        )
    with db.transaction() as connection:
        if claim_row(connection, claim_id)["status"] != "in_progress":
            raise HTTPException(409, "Only a claim in progress can be decided")
        connection.execute(
            "INSERT INTO decisions VALUES (?, ?, ?, ?, ?)",
            (
                claim_id,
                decision.decision,
                payout,
                decision.explanation,
                decision.policy_section,
            ),
        )
        over_limit = payout > _approval_limit_cents(connection)
        _set_status(
            connection, claim_id, "awaiting_sign_off" if over_limit else "decided"
        )
        return claim_view(connection, claim_id)


@router.post("/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: PaymentInput) -> Claim:
    """Pay an approved claim its approved payout."""
    with db.transaction() as connection:
        _pay(connection, claim_id, _cents(payment.amount))
        return claim_view(connection, claim_id)


@router.post("/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: SignOffInput) -> Claim:
    """Sign off a claim that is waiting, which pays its approved payout."""
    with db.transaction() as connection:
        if claim_row(connection, claim_id)["status"] != "awaiting_sign_off":
            raise HTTPException(409, "This claim is not waiting for sign-off")
        row = connection.execute(
            "SELECT record FROM handlers WHERE handler_id = ?", (sign_off.handler_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(404, f"No handler {sign_off.handler_id}")
        if not json.loads(row["record"])["can_approve_over_limit"]:
            raise HTTPException(409, "This handler cannot sign off payouts")
        connection.execute(
            "INSERT INTO sign_offs VALUES (?, ?, ?)",
            (claim_id, sign_off.handler_id, _now()),
        )
        payout = connection.execute(
            "SELECT payout_cents FROM decisions WHERE claim_id = ?", (claim_id,)
        ).fetchone()
        _pay(connection, claim_id, payout["payout_cents"])
        _set_status(connection, claim_id, "decided")
        return claim_view(connection, claim_id)
