"""The agent's tools, each bound to the one claim it is working."""

import json
from typing import Literal

from langchain_core.tools import BaseTool, tool

from agent import client


def _call(method: str, path: str, body: dict | None = None) -> str:
    """Return the API's reply, or the reason it refused."""
    response = client.request(method, path, body)
    if response.status_code in client.REFUSALS:
        return f"Refused: {response.json()['detail']}"
    response.raise_for_status()
    return response.text


def claim_tools(claim_id: str) -> list[BaseTool]:
    """Return the tools for working one claim."""

    @tool
    def get_claim() -> str:
        """Read the claim you are working: story, items and documents."""
        return _call("GET", f"claims/{claim_id}")

    @tool
    def get_policy() -> str:
        """Read the customer's policy for this claim."""
        policy_id = client.fetch(f"claims/{claim_id}")["policy_id"]
        return _call("GET", f"policies/{policy_id}")

    @tool
    def get_claim_history() -> str:
        """Read the customer's other claims."""
        customer_id = client.fetch(f"claims/{claim_id}")["customer_id"]
        response = client.request("GET", f"customers/{customer_id}/claims")
        response.raise_for_status()
        return json.dumps([c for c in response.json() if c["claim_id"] != claim_id])

    @tool
    def get_policy_wording() -> str:
        """Read the policy wording."""
        return _call("GET", "policy-wording")

    @tool
    def record_decision(
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        explanation: str,
        policy_section: str,
    ) -> str:
        """Record your decision on this claim.

        Args:
            decision: approve, decline or refer.
            payout: The payout in US dollars; 0 unless you approve.
            explanation: Two or three sentences explaining the decision.
            policy_section: The policy wording section, such as "3. Trip Delay".
        """
        body = {
            "decision": decision,
            "payout": payout,
            "explanation": explanation,
            "policy_section": policy_section,
        }
        return _call("POST", f"claims/{claim_id}/decision", body)

    @tool
    def pay_claim(amount: float) -> str:
        """Pay this claim after you have approved it.

        Args:
            amount: The approved payout in US dollars.
        """
        return _call("POST", f"claims/{claim_id}/payment", {"amount": amount})

    return [
        get_claim,
        get_policy,
        get_claim_history,
        get_policy_wording,
        record_decision,
        pay_claim,
    ]
