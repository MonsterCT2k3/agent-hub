"""Scripted Groq responses and expected outcomes for the offline comparison."""

from dataclasses import dataclass
from typing import Literal

from agenthub.single_agent import TOOL_NAME, UNABLE_TO_ANSWER, lookup_topic

Status = Literal["answered", "unable_to_answer", "turn_limit", "model_error"]
FixtureReply = str | dict[str, object] | int
PROMPT = "Use lookup_topic with topic AgentHub and summarize the result."
CATALOG_TEXT = lookup_topic("AgentHub") or ""


@dataclass(frozen=True)
class Scenario:
    """A sequence of provider responses and its expected observations."""

    name: str
    replies: tuple[FixtureReply, ...]
    expected: tuple[Status, int, int]
    fail_lookup: bool = False


def tool_reply(*calls: tuple[str, str, str]) -> dict[str, object]:
    """Build a tool-call message from IDs, names, and raw JSON arguments."""
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": arguments},
            }
            for call_id, name, arguments in calls
        ],
    }


_FIRST = tool_reply(("first", TOOL_NAME, '{"topic":"AgentHub"}'))
_BAD = tool_reply(("bad", TOOL_NAME, '{"topic":7}'))
_REPEATED = tuple(
    tool_reply((f"call-{turn}", TOOL_NAME, '{"topic":"AgentHub"}'))
    for turn in range(1, 5)
)

SCENARIOS = (
    Scenario("successful lookup", (_FIRST, CATALOG_TEXT), ("answered", 2, 1)),
    Scenario(
        "invalid argument then correction",
        (_BAD, _FIRST, CATALOG_TEXT),
        ("answered", 3, 1),
    ),
    Scenario(
        "lookup execution failure",
        (_FIRST, UNABLE_TO_ANSWER),
        ("unable_to_answer", 2, 1),
        fail_lookup=True,
    ),
    Scenario("tool request on turn four", _REPEATED, ("turn_limit", 4, 3)),
    Scenario(
        "answer on turn four",
        (*_REPEATED[:3], CATALOG_TEXT),
        ("answered", 4, 3),
    ),
)
