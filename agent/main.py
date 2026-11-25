"""The UnderCover Agent."""

import json
import os
from collections.abc import Iterator

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent import client
from agent.tools import claim_tools

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
STEP_LENGTH = 600


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
    )


def _steps(message: BaseMessage) -> Iterator[tuple[str, str]]:
    """Describe a message as the steps a handler sees."""
    if isinstance(message, ToolMessage):
        yield "tool_result", f"{message.name}: {message.text}"
    elif isinstance(message, AIMessage):
        if message.text.strip():
            yield "message", message.text
        for call in message.tool_calls:
            yield "tool_call", f"{call['name']} {json.dumps(call['args'])}"


def _record(claim_id: str, kind: str, text: str) -> None:
    if len(text) > STEP_LENGTH:
        text = f"{text[:STEP_LENGTH]}..."
    step = {"kind": kind, "text": text}
    client.request("POST", f"claims/{claim_id}/steps", step).raise_for_status()


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Run the agent on one claim and return its final reply."""
    llm = llm or model()
    client.request("POST", f"claims/{claim_id}/start").raise_for_status()
    agent = create_agent(
        llm,
        tools=claim_tools(claim_id),
        system_prompt=client.fetch("instructions")["content"],
    )
    reply = ""
    for update in agent.stream(
        {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
        config={"configurable": {"thread_id": thread_id}},
        stream_mode="updates",
    ):
        for node in update.values():
            for message in (node or {}).get("messages", []):
                for kind, text in _steps(message):
                    _record(claim_id, kind, text)
                if isinstance(message, AIMessage):
                    reply = message.text
    return reply
