import sys
from pathlib import Path

from fastapi.testclient import TestClient

from backend import db
from backend.main import app

client = TestClient(app)

ALLOWED_DATA = {
    "claims.json",
    "policies.json",
    "customers.json",
    "plans.json",
    "handlers.json",
    "company.json",
    "policy_wording.md",
}

opened: list[str] = []


def _audit(event, args):
    if event == "open" and isinstance(args[0], str):
        opened.append(args[0])


sys.addaudithook(_audit)


def test_queue_is_in_order_and_waiting():
    claims = client.get("/api/claims").json()
    assert [c["claim_id"] for c in claims] == [f"CLM-{n}" for n in range(1001, 1026)]
    assert {c["status"] for c in claims} == {"waiting"}


def test_records():
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["amount_claimed"] == 420
    assert claim["documents"]
    assert client.get("/api/policies/POL-2001").json()["plan"] == "premium"
    assert "Trip Delay" in client.get("/api/policy-wording").json()["content"]
    assert "UnderCover Agent" in client.get("/api/instructions").json()["content"]
    assert len(client.get("/api/handlers").json()) == 3


def test_unknown_ids():
    for path in ("claims/CLM-9999", "policies/POL-9999", "customers/CUS-9999/claims"):
        assert client.get(f"/api/{path}").status_code == 404


def test_history_has_no_contact_details():
    response = client.get("/api/customers/CUS-3001/claims")
    assert {entry["source"] for entry in response.json()} == {"earlier", "queue"}
    for private in ("email", "phone", "address", "date_of_birth", "@example.com"):
        assert private not in response.text


def test_only_listed_data_files_are_read():
    opened.clear()
    db.reset()
    for path in (
        "claims",
        "claims/CLM-1001",
        "policies/POL-2001",
        "customers/CUS-3001/claims",
        "policy-wording",
        "instructions",
        "handlers",
    ):
        client.get(f"/api/{path}")
    read = {
        Path(path).relative_to(db.ROOT).as_posix()
        for path in opened
        if path.startswith((str(db.DATA), str(db.ROOT / "context")))
    }
    assert read == {f"data/{name}" for name in ALLOWED_DATA}


def test_reset_returns_every_claim_to_waiting():
    with db.transaction() as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    db.reset()
    assert {c["status"] for c in client.get("/api/claims").json()} == {"waiting"}


def test_every_operation_is_described_and_has_no_optional_inputs():
    schema = client.get("/openapi.json").json()
    components = schema.get("components", {}).get("schemas", {})
    for path in schema["paths"].values():
        for operation in path.values():
            assert operation["operationId"]
            assert operation["description"]
            assert "\n" not in operation["description"]
            assert all(p["required"] for p in operation.get("parameters", []))
            if body := operation.get("requestBody"):
                assert body["required"]
                ref = body["content"]["application/json"]["schema"]["$ref"]
                model = components[ref.rsplit("/", 1)[1]]
                assert set(model["required"]) == set(model["properties"])
