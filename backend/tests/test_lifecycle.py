import json

import pytest
from fastapi.testclient import TestClient

from backend import db
from backend.main import app

client = TestClient(app)
CLAIM = "/api/claims/CLM-1001"


def post(action, body=None):
    return client.post(f"{CLAIM}/{action}", json=body)


def decide(decision="approve", payout: float = 420):
    return post(
        "decision",
        {
            "decision": decision,
            "payout": payout,
            "explanation": "The delay is covered. The receipts add up.",
            "policy_section": "3. Trip Delay",
        },
    )


def pay(amount):
    return post("payment", {"amount": amount})


def sign_off(handler_id="HND-01"):
    return post("sign-off", {"handler_id": handler_id})


def claim():
    return client.get(CLAIM).json()


def test_start_and_steps():
    step = {"kind": "message", "text": "Reading the claim"}
    assert post("steps", step).status_code == 409
    assert post("start").json()["status"] == "in_progress"
    assert post("steps", step).status_code == 200
    assert [s["text"] for s in client.get(f"{CLAIM}/steps").json()] == [step["text"]]
    assert post("start").status_code == 200
    assert client.get(f"{CLAIM}/steps").json() == []


def test_decision_needs_a_claim_in_progress():
    assert decide().status_code == 409
    post("start")
    assert decide().json()["status"] == "decided"
    assert decide().status_code == 409
    assert post("start").status_code == 409


@pytest.mark.parametrize(
    ("decision", "payout"), [("approve", 0), ("decline", 10), ("refer", 10)]
)
def test_payout_must_match_the_decision(decision, payout):
    post("start")
    assert decide(decision, payout).status_code == 409
    assert claim()["status"] == "in_progress"


@pytest.mark.parametrize("payout", [-1, 10.001, "NaN"])
def test_bad_amounts_are_rejected(payout):
    post("start")
    assert decide("approve", payout).status_code == 422


def test_every_decision_field_is_required():
    post("start")
    assert post("decision", {"decision": "decline", "payout": 0}).status_code == 422


def test_no_payment_without_a_decision():
    assert pay(420).status_code == 409
    post("start")
    assert pay(420).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_no_payment_unless_approved(decision):
    post("start")
    assert decide(decision, 0).json()["status"] == "decided"
    assert pay(0).status_code == 409
    assert claim()["payment"] is None


def test_pays_the_approved_amount_once():
    post("start")
    decide()
    assert pay(419.99).status_code == 409
    assert pay(420).json()["payment"]["amount"] == 420
    assert pay(420).status_code == 409


def test_over_the_limit_waits_for_sign_off():
    post("start")
    assert decide(payout=1200).json()["status"] == "awaiting_sign_off"
    assert "sign-off" in pay(1200).json()["detail"]
    assert pay(600).status_code == 409
    assert pay(600).status_code == 409
    assert claim()["payment"] is None

    signed = sign_off().json()
    assert signed["status"] == "decided"
    assert signed["payment"]["amount"] == 1200
    assert signed["sign_off"]["handler_name"] == "Dana Whitfield"
    assert sign_off().status_code == 409
    assert pay(1200).status_code == 409


@pytest.mark.parametrize(
    ("payout", "status", "paid"),
    [(1000.00, "decided", 200), (1000.01, "awaiting_sign_off", 409)],
)
def test_the_limit_itself_needs_no_sign_off(payout, status, paid):
    post("start")
    assert decide(payout=payout).json()["status"] == status
    assert pay(payout).status_code == paid


def test_refused_sign_off():
    assert sign_off().status_code == 409
    post("start")
    decide(payout=1200)
    assert sign_off("HND-99").status_code == 404
    with db.transaction() as connection:
        connection.execute(
            "UPDATE handlers SET record = ? WHERE handler_id = 'HND-03'",
            (json.dumps({"name": "Priya Raman", "can_approve_over_limit": False}),),
        )
    assert sign_off("HND-03").status_code == 409
    assert claim()["sign_off"] is None
    assert claim()["payment"] is None


def test_history_shows_the_decision_and_payment():
    post("start")
    decide()
    pay(420)
    history = client.get("/api/customers/CUS-3001/claims").json()
    entry = next(e for e in history if e["claim_id"] == "CLM-1001")
    assert (entry["outcome"], entry["amount_paid"]) == ("approve", 420)
