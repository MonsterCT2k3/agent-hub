"""Bounded agent execution and the local catalog lookup."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, cast

from agenthub.structured_answer import (
    Evidence,
    InvalidDecision,
    StructuredAnswer,
    resolve_answer,
)

MAX_TURNS = 4
TOOL_NAME = "lookup_topic"
UNABLE_TO_ANSWER = "AGENTHUB_UNABLE_TO_ANSWER"

_CATALOG = {
    "agenthub": "AgentHub is an extensible multi-agent orchestration and automation platform.",
    "phase 1": "The first Phase 1 feature is a bounded single-agent CLI with one read-only tool.",
    "deep research": "Deep Research is the first complete application on the AgentHub roadmap.",
}

ToolStatus = Literal["ok", "not_found", "validation_error", "tool_error"]


class AgentError(Exception):
    """A terminal run outcome with a safe CLI diagnostic."""


@dataclass(frozen=True)
class ToolCall:
    """A model request whose arguments are untrusted JSON."""

    call_id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class ToolResult:
    """The outcome to send back for a single proposed tool call."""

    call_id: str
    status: ToolStatus
    detail: str
    topic: str | None = None


@dataclass(frozen=True)
class ModelTurn:
    """The portion of one model response needed by the run loop."""

    calls: tuple[ToolCall, ...] = ()
    text: str = ""
    refused: bool = False


def lookup_topic(topic: str) -> str | None:
    """Look up one public topic in the fixed local catalog."""
    return _CATALOG.get(_topic_key(topic))


def _topic_key(topic: str) -> str:
    return topic.strip().casefold()


def validate_lookup_request(calls: tuple[ToolCall, ...]) -> str:
    """Return the topic for one allowed lookup or reject the entire batch."""
    if len(calls) != 1:
        raise ValueError("Request exactly one lookup per turn.")

    call = calls[0]
    if call.name != TOOL_NAME:
        raise ValueError("Only lookup_topic is allowed.")

    try:
        arguments: object = json.loads(call.arguments)
    except json.JSONDecodeError:
        arguments = None
    fields = (
        cast(dict[object, object], arguments) if isinstance(arguments, dict) else {}
    )
    if set(fields) == {"topic"}:
        topic = fields["topic"]
        if isinstance(topic, str) and topic.strip():
            return topic

    raise ValueError("Provide exactly one nonblank topic string.")


def _dispatch_tool(
    calls: tuple[ToolCall, ...], lookup: Callable[[str], str | None]
) -> list[ToolResult]:
    try:
        topic = validate_lookup_request(calls)
    except ValueError as error:
        return [
            ToolResult(call.call_id, "validation_error", str(error)) for call in calls
        ]

    call_id = calls[0].call_id
    try:
        entry = lookup(topic)
    except Exception:
        # A tool exception is feedback to the model. Its raw details stay local.
        return [ToolResult(call_id, "tool_error", "The catalog lookup failed.")]
    if entry is None:
        return [ToolResult(call_id, "not_found", "Topic not found in the catalog.")]
    return [ToolResult(call_id, "ok", entry, _topic_key(topic))]


def run_agent(
    next_turn: Callable[[list[ToolResult]], ModelTurn],
    lookup: Callable[[str], str | None],
    report: Callable[[str], None],
) -> str:
    """Run one model conversation and return its final answer."""
    answer = _run_turns(next_turn, lookup, report)
    if answer == UNABLE_TO_ANSWER:
        raise AgentError("The model was unable to answer.")
    if answer:
        return answer
    raise AgentError("The model returned an unusable response.")


def run_structured_agent(
    next_turn: Callable[[list[ToolResult]], ModelTurn],
    lookup: Callable[[str], str | None],
    report: Callable[[str], None],
) -> StructuredAnswer:
    """Run one conversation and resolve its final decision against tool results."""
    evidence: dict[str, Evidence] = {}
    decision = _run_turns(next_turn, lookup, report, evidence=evidence)
    try:
        return resolve_answer(decision, evidence)
    except InvalidDecision as error:
        raise AgentError(str(error)) from None


def _run_turns(
    next_turn: Callable[[list[ToolResult]], ModelTurn],
    lookup: Callable[[str], str | None],
    report: Callable[[str], None],
    *,
    evidence: dict[str, Evidence] | None = None,
) -> str:
    feedback: list[ToolResult] = []
    for number in range(1, MAX_TURNS + 1):
        report(f"Turn {number}/{MAX_TURNS}: requesting model response.")
        turn = next_turn(feedback)
        if turn.calls:
            if number == MAX_TURNS:
                break
            feedback = _dispatch_tool(turn.calls, lookup)
            outcome = feedback[0]
            if outcome.status == "ok":
                if evidence is not None and outcome.topic is not None:
                    evidence[outcome.call_id] = Evidence(outcome.topic, outcome.detail)
                report(f"Turn {number}: lookup succeeded.")
            else:
                report(f"Turn {number}: {outcome.status}: {outcome.detail}")
            continue

        if turn.refused:
            raise AgentError("The model was unable to answer.")
        return turn.text.strip()

    raise AgentError(f"Turn limit reached ({MAX_TURNS} model requests).")
