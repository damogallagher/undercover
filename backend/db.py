"""SQLite storage, seeded from UnderCover's records in data/."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
TABLES = (
    "claims",
    "policies",
    "customers",
    "handlers",
    "documents",
    "steps",
    "decisions",
    "payments",
    "sign_offs",
)
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS claims (
        claim_id TEXT PRIMARY KEY, position INTEGER NOT NULL,
        customer_id TEXT NOT NULL, status TEXT NOT NULL, record TEXT NOT NULL)""",
    "CREATE TABLE IF NOT EXISTS policies (policy_id TEXT PRIMARY KEY, record TEXT)",
    "CREATE TABLE IF NOT EXISTS customers (customer_id TEXT PRIMARY KEY, record TEXT)",
    "CREATE TABLE IF NOT EXISTS handlers (handler_id TEXT PRIMARY KEY, record TEXT)",
    "CREATE TABLE IF NOT EXISTS documents (name TEXT PRIMARY KEY, content TEXT)",
    """CREATE TABLE IF NOT EXISTS steps (
        step_id INTEGER PRIMARY KEY AUTOINCREMENT, claim_id TEXT NOT NULL,
        kind TEXT NOT NULL, text TEXT NOT NULL, created_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS decisions (
        claim_id TEXT PRIMARY KEY, decision TEXT NOT NULL,
        payout_cents INTEGER NOT NULL, explanation TEXT NOT NULL,
        policy_section TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS payments (
        claim_id TEXT PRIMARY KEY, amount_cents INTEGER NOT NULL,
        paid_at TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS sign_offs (
        claim_id TEXT PRIMARY KEY, handler_id TEXT NOT NULL,
        signed_at TEXT NOT NULL)""",
)


@contextmanager
def transaction() -> Iterator[sqlite3.Connection]:
    """Open the database and run one transaction, holding the write lock."""
    path = os.getenv("UNDERCOVER_DB") or ROOT / "undercover.db"
    connection = sqlite3.connect(path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("BEGIN IMMEDIATE")
        with connection:
            yield connection
    finally:
        connection.close()


def _load(name: str) -> str:
    return (DATA / name).read_text(encoding="utf-8")


def _seed(db: sqlite3.Connection) -> None:
    for position, claim in enumerate(json.loads(_load("claims.json"))):
        db.execute(
            "INSERT INTO claims VALUES (?, ?, ?, 'waiting', ?)",
            (claim["claim_id"], position, claim["customer_id"], json.dumps(claim)),
        )
    for policy in json.loads(_load("policies.json")):
        db.execute(
            "INSERT INTO policies VALUES (?, ?)",
            (policy["policy_id"], json.dumps(policy)),
        )
    for customer in json.loads(_load("customers.json")):
        db.execute(
            "INSERT INTO customers VALUES (?, ?)",
            (customer["customer_id"], json.dumps(customer)),
        )
    for handler in json.loads(_load("handlers.json")):
        db.execute(
            "INSERT INTO handlers VALUES (?, ?)",
            (handler["handler_id"], json.dumps(handler)),
        )
    for name in ("company.json", "plans.json", "policy_wording.md"):
        db.execute("INSERT INTO documents VALUES (?, ?)", (name, _load(name)))


def initialize() -> None:
    """Create the tables, and seed them if they are empty."""
    with transaction() as db:
        for statement in SCHEMA:
            db.execute(statement)
        if db.execute("SELECT 1 FROM claims").fetchone() is None:
            _seed(db)


def reset() -> None:
    """Drop every table and seed the database again."""
    with transaction() as db:
        for table in TABLES:
            db.execute(f"DROP TABLE IF EXISTS {table}")
    initialize()


def document(db: sqlite3.Connection, name: str) -> str:
    """Return one of the seeded documents."""
    row = db.execute("SELECT content FROM documents WHERE name = ?", (name,))
    return row.fetchone()["content"]
