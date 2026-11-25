import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, SystemMessage

from agent import __main__ as cli
from agent import client, main
from agent.tools import claim_tools
from backend.main import app

api = TestClient(app)


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies and records what it was sent."""

    seen: list = []

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, *args, **kwargs):
        self.seen.append(list(messages))
        return super()._generate(messages, *args, **kwargs)


@pytest.fixture(autouse=True)
def in_process_backend(monkeypatch):
    monkeypatch.setattr(client, "backend", lambda: TestClient(app))


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def approval(payout):
    return call(
        "record_decision",
        decision="approve",
        payout=payout,
        explanation="The delay is covered. The receipts add up.",
        policy_section="3. Trip Delay",
    )


def stub(*replies):
    return StubModel(messages=iter(replies), seen=[])


def claim(claim_id="CLM-1001"):
    return api.get(f"/api/claims/{claim_id}").json()


def steps():
    return api.get("/api/claims/CLM-1001/steps").json()


def test_approves_and_pays_under_the_limit():
    model = stub(
        call("get_claim"),
        call("get_policy"),
        call("get_claim_history"),
        call("get_policy_wording"),
        approval(420),
        call("pay_claim", amount=420),
        AIMessage(content="Approved and paid."),
    )
    assert main.run("CLM-1001", "thread-1", model) == "Approved and paid."
    assert (claim()["status"], claim()["payment"]["amount"]) == ("decided", 420)

    recorded = steps()
    assert [s["kind"] for s in recorded] == ["tool_call", "tool_result"] * 6 + [
        "message"
    ]
    assert recorded[0]["text"] == "get_claim {}"
    assert "POL-2001" in recorded[3]["text"]
    assert "CLM-0412" in recorded[5]["text"]
    assert "CLM-1001" not in recorded[5]["text"]
    assert all(len(s["text"]) <= main.STEP_LENGTH + 3 for s in recorded)


def test_cannot_pay_over_the_limit():
    model = stub(
        approval(1200),
        call("pay_claim", amount=1200),
        AIMessage(content="Waiting for sign-off."),
    )
    main.run("CLM-1001", "thread-1", model)
    assert (claim()["status"], claim()["payment"]) == ("awaiting_sign_off", None)
    reason = model.seen[-1][-1].text
    assert reason == "Refused: This payout is waiting for a handler's sign-off"


def test_system_prompt_is_the_served_instructions():
    model = stub(AIMessage(content="Done."))
    main.run("CLM-1001", "thread-1", model)
    system = model.seen[0][0]
    assert isinstance(system, SystemMessage)
    assert system.text == api.get("/api/instructions").json()["content"]


def test_no_tool_takes_an_id_and_none_signs_off():
    tools = claim_tools("CLM-1001")
    assert {t.name for t in tools} == {
        "get_claim",
        "get_policy",
        "get_claim_history",
        "get_policy_wording",
        "record_decision",
        "pay_claim",
    }
    arguments = {name for t in tools for name in t.args}
    assert arguments == {
        "decision",
        "payout",
        "explanation",
        "policy_section",
        "amount",
    }


def test_command_works_waiting_claims_in_order(monkeypatch):
    api.post("/api/claims/CLM-1002/start")
    worked = []
    monkeypatch.setattr(cli, "run", lambda claim_id, *_: worked.append(claim_id))
    cli.main([])
    assert worked == [f"CLM-{n}" for n in range(1001, 1026) if n != 1002]


def test_command_works_one_claim(capsys):
    cli.main(["CLM-1001"], stub(approval(420), AIMessage(content="Done.")))
    cli.main(["CLM-1001"])
    assert claim("CLM-1002")["status"] == "waiting"
    output = capsys.readouterr().out
    assert "CLM-1001: approve $420.00, not paid, decided" in output
    assert "CLM-1001 already has a decision." in output


def test_command_reports_a_run_without_a_decision(capsys):
    cli.main(["CLM-1001"], stub(AIMessage(content="I am not sure.")))
    assert "no decision recorded" in capsys.readouterr().out
    assert claim()["status"] == "in_progress"


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
