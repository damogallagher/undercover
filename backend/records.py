"""Operations that read UnderCover's records."""

import json
import sqlite3
from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend import db
from backend.models import Claim, ClaimSummary, Handler, HistoryEntry, Policy, Text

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


def _claim(row: sqlite3.Row) -> Claim:
    return Claim(**{**json.loads(row["record"]), "status": row["status"]})


def _record(connection: sqlite3.Connection, query: str, key: str) -> dict:
    row = connection.execute(query, (key,)).fetchone()
    if row is None:
        raise HTTPException(404, f"No record {key}")
    return json.loads(row["record"])


@router.get("/claims", operation_id="list_claims")
def list_claims() -> list[ClaimSummary]:
    """List the claims queue in order, with where each claim stands."""
    with db.transaction() as connection:
        rows = connection.execute("SELECT * FROM claims ORDER BY position").fetchall()
    return [ClaimSummary(**_claim(row).model_dump()) for row in rows]


@router.get("/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> Claim:
    """Get one claim in full."""
    with db.transaction() as connection:
        return _claim(claim_row(connection, claim_id))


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
        queued = connection.execute(
            "SELECT * FROM claims WHERE customer_id = ? ORDER BY position",
            (customer_id,),
        ).fetchall()
    earlier = [
        HistoryEntry(**entry, source="earlier") for entry in customer["previous_claims"]
    ]
    current = [
        HistoryEntry(
            **{
                **json.loads(row["record"]),
                "filed_on": json.loads(row["record"])["submitted_on"],
                "outcome": row["status"],
                "amount_paid": 0,
                "source": "queue",
            }
        )
        for row in queued
    ]
    return earlier + current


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
