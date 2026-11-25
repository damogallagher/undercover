"""Work the queue with `uv run -m agent`, or one claim with `uv run -m agent ID`."""

import sys
from uuid import uuid4

from langchain_core.language_models import BaseChatModel

from agent import client
from agent.main import run


def waiting_claims() -> list[str]:
    """Return the IDs of the waiting claims, in queue order."""
    response = client.request("GET", "claims")
    response.raise_for_status()
    return [c["claim_id"] for c in response.json() if c["status"] == "waiting"]


def result(claim: dict) -> str:
    """Describe where a claim stands after a run."""
    decision = claim["decision"]
    if decision is None:
        return (
            f"{claim['claim_id']}: no decision recorded. "
            f"Repeat with: uv run -m agent {claim['claim_id']}"
        )
    paid = "paid" if claim["payment"] else "not paid"
    status = claim["status"].replace("_", " ")
    return (
        f"{claim['claim_id']}: {decision['decision']} "
        f"${decision['payout']:,.2f}, {paid}, {status}"
    )


def main(claim_ids: list[str], llm: BaseChatModel | None = None) -> None:
    for claim_id in claim_ids or waiting_claims():
        claim = client.fetch(f"claims/{claim_id}")
        if claim["decision"]:
            print(f"{claim_id} already has a decision.")
        else:
            run(claim_id, str(uuid4()), llm)
            claim = client.fetch(f"claims/{claim_id}")
        print(result(claim), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
