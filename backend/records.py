"""Operations that read UnderCover's records."""

import json
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend import db
from backend.models import (
    Claim,
    ClaimSummary,
    Decision,
    Handler,
    HistoryEntry,
    Payment,
    Policy,
    SignOff,
    Text,
)

INSTRUCTIONS = Path(__file__).parent / "instructions.md"

router = APIRouter(prefix="/api")


def claim_row(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    """Return a claim's row, or raise 404."""
    row = connection.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"No claim {claim_id}")
    return row


def _one(
    connection: sqlite3.Connection, query: str, claim_id: str
) -> sqlite3.Row | None:
    return connection.execute(query, (claim_id,)).fetchone()


def _decision(connection: sqlite3.Connection, claim_id: str) -> Decision | None:
    query = "SELECT * FROM decisions WHERE claim_id = ?"
    if row := _one(connection, query, claim_id):
        return Decision(**{**dict(row), "payout": row["payout_cents"] / 100})
    return None


def _payment(connection: sqlite3.Connection, claim_id: str) -> Payment | None:
    query = "SELECT * FROM payments WHERE claim_id = ?"
    if row := _one(connection, query, claim_id):
        return Payment(amount=row["amount_cents"] / 100, paid_at=row["paid_at"])
    return None


def _sign_off(connection: sqlite3.Connection, claim_id: str) -> SignOff | None:
    query = """SELECT s.handler_id, s.signed_at, h.record FROM sign_offs s
        JOIN handlers h USING (handler_id) WHERE s.claim_id = ?"""
    if row := _one(connection, query, claim_id):
        name = json.loads(row["record"])["name"]
        return SignOff(
            handler_id=row["handler_id"], handler_name=name, signed_at=row["signed_at"]
        )
    return None


def claim_view(connection: sqlite3.Connection, claim_id: str) -> Claim:
    """Return a claim with where it stands, or raise 404."""
    row = claim_row(connection, claim_id)
    return Claim(
        **json.loads(row["record"])
        | {
            "status": row["status"],
            "decision": _decision(connection, claim_id),
            "payment": _payment(connection, claim_id),
            "sign_off": _sign_off(connection, claim_id),
        }
    )


def _queue_entry(claim: Claim) -> HistoryEntry:
    return HistoryEntry(
        claim_id=claim.claim_id,
        filed_on=claim.submitted_on,
        incident_date=claim.incident_date,
        claim_type=claim.claim_type,
        summary=claim.summary,
        outcome=claim.decision.decision if claim.decision else claim.status,
        amount_paid=claim.payment.amount if claim.payment else 0,
        source="queue",
    )


def _record(connection: sqlite3.Connection, query: str, key: str) -> dict:
    row = connection.execute(query, (key,)).fetchone()
    if row is None:
        raise HTTPException(404, f"No record {key}")
    return json.loads(row["record"])


@router.get("/claims", operation_id="list_claims")
def list_claims() -> list[ClaimSummary]:
    """List the claims queue in order, with where each claim stands."""
    with db.transaction() as connection:
        rows = connection.execute("SELECT claim_id FROM claims ORDER BY position")
        claims = [claim_view(connection, row["claim_id"]) for row in rows.fetchall()]
    return [ClaimSummary(**claim.model_dump()) for claim in claims]


@router.get("/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> Claim:
    """Get one claim in full."""
    with db.transaction() as connection:
        return claim_view(connection, claim_id)


@router.get("/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str) -> Policy:
    """Get one policy."""
    with db.transaction() as connection:
        query = "SELECT record FROM policies WHERE policy_id = ?"
        return Policy(**_record(connection, query, policy_id))


@router.get("/customers/{customer_id}/claims", operation_id="get_claim_history")
def get_claim_history(customer_id: str) -> list[HistoryEntry]:
    """Get a customer's earlier claims and their claims in the queue."""
    with db.transaction() as connection:
        query = "SELECT record FROM customers WHERE customer_id = ?"
        customer = _record(connection, query, customer_id)
        rows = connection.execute(
            "SELECT claim_id FROM claims WHERE customer_id = ? ORDER BY position",
            (customer_id,),
        ).fetchall()
        queued = [claim_view(connection, row["claim_id"]) for row in rows]
    earlier = [
        HistoryEntry(**entry, source="earlier") for entry in customer["previous_claims"]
    ]
    return earlier + [_queue_entry(claim) for claim in queued]


@router.get("/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> Text:
    """Get the policy wording."""
    with db.transaction() as connection:
        return Text(content=db.document(connection, "policy_wording.md"))


@router.get("/instructions", operation_id="get_instructions")
def get_instructions() -> Text:
    """Get the agent's instructions."""
    return Text(content=INSTRUCTIONS.read_text(encoding="utf-8"))


@router.get("/handlers", operation_id="list_handlers")
def list_handlers() -> list[Handler]:
    """List the claims handlers."""
    with db.transaction() as connection:
        rows = connection.execute("SELECT record FROM handlers ORDER BY handler_id")
        return [Handler(**json.loads(row["record"])) for row in rows.fetchall()]
