"""Compare the direct AgentHub loop with a LangChain agent on the catalog task."""

import argparse
import json
import os
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Literal, cast

import httpx
from experiments.sdk_langchain_fixtures import (
    CATALOG_TEXT,
    PROMPT,
    SCENARIOS,
    Scenario,
    Status,
)
from groq import GroqError
from langchain.agents import create_agent  # pyright: ignore[reportUnknownVariableType]
from langchain.agents.middleware import (
    AgentState,
    ModelRequest,
    ModelResponse,
    after_model,
    wrap_model_call,
)
from langchain.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langchain_groq import ChatGroq
from langgraph.runtime import Runtime
from langsmith import tracing_context  # pyright: ignore[reportUnknownVariableType]
from openai import OpenAI
from pydantic import SecretStr

from agenthub.groq import (
    AGENT_INSTRUCTIONS,
    BASE_URL,
    LOOKUP_TOOL,
    MAX_OUTPUT_TOKENS,
    MODEL,
    TIMEOUT_SECONDS,
    GroqTurn,
)
from agenthub.single_agent import (
    MAX_TURNS,
    UNABLE_TO_ANSWER,
    AgentError,
    ModelTurn,
    ToolCall,
    ToolResult,
    lookup_topic,
    run_agent,
    validate_lookup_request,
)

Mode = Literal["offline", "live"]
Path = Literal["SDK", "LangChain"]
Lookup = Callable[[str], str | None]


@dataclass(frozen=True)
class Event:
    turn: int
    category: str


@dataclass
class Trace:
    """Request, lookup, and safe event counts for one invocation."""

    model_requests: int = 0
    lookups: int = 0
    events: list[Event] = field(default_factory=lambda: list[Event]())

    def request(self) -> None:
        if self.model_requests >= MAX_TURNS:
            raise AgentError("Model request limit reached.")
        self.model_requests += 1
        self.events.append(Event(self.model_requests, "model_request"))

    def tool_outcome(self, status: str, turn: int | None = None) -> None:
        category = {
            "ok": "tool_succeeded",
            "not_found": "tool_miss",
            "tool_error": "tool_failed",
            "validation_error": "tool_rejected",
        }[status]
        self.events.append(
            Event(self.model_requests if turn is None else turn, category)
        )


@dataclass(frozen=True)
class Run:
    scenario: str
    implementation: Path
    mode: Mode
    model_requests: int
    lookups: int
    events: tuple[Event, ...]
    status: Status
    answer: str | None


def run_sdk(client: OpenAI, lookup: Lookup, trace: Trace) -> tuple[Status, str | None]:
    """Instrument the existing direct loop at its model and tool boundaries."""
    groq = GroqTurn(client, PROMPT)
    last: ModelTurn | None = None

    def next_turn(feedback: list[ToolResult]) -> ModelTurn:
        for result in feedback:
            trace.tool_outcome(result.status)
        trace.request()
        nonlocal last
        last = None
        last = groq(feedback)
        return last

    def catalog(topic: str) -> str | None:
        trace.lookups += 1
        return lookup(topic)

    try:
        return "answered", run_agent(next_turn, catalog, lambda _: None)
    except AgentError:
        if last is not None:
            if last.calls and trace.model_requests == MAX_TURNS:
                return "turn_limit", None
            if not last.calls and (
                last.refused or last.text.strip() == UNABLE_TO_ANSWER
            ):
                return "unable_to_answer", None
        return "model_error", None


def _tool_batch(message: AIMessage) -> tuple[ToolCall, ...]:
    calls = [
        ToolCall(call["id"] or "", call["name"], json.dumps(call["args"]))
        for call in message.tool_calls
    ]
    calls.extend(
        ToolCall(call["id"] or "", call["name"] or "", call["args"] or "")
        for call in message.invalid_tool_calls
    )
    return tuple(calls)


def run_langchain(
    model: ChatGroq, lookup: Lookup, trace: Trace
) -> tuple[Status, str | None]:
    """Let LangChain drive turns while AgentHub enforces the experiment policy."""
    call_ids: set[str] = set()
    limited = False

    def catalog(topic: str) -> str:
        trace.lookups += 1
        try:
            entry = lookup(topic)
        except Exception:
            status, detail = "tool_error", "The catalog lookup failed."
        else:
            if entry is None:
                status, detail = "not_found", "Topic not found in the catalog."
            else:
                status, detail = "ok", entry
        trace.tool_outcome(status)
        return json.dumps({"status": status, "detail": detail})

    definition = LOOKUP_TOOL["function"]
    tool = StructuredTool.from_function(
        func=catalog,
        name=definition["name"],
        description=definition.get("description"),
        args_schema=definition.get("parameters"),
    )

    @wrap_model_call
    def count_call(
        request: ModelRequest[None],
        handler: Callable[[ModelRequest[None]], ModelResponse[None]],
    ) -> ModelResponse[None]:
        trace.request()
        return handler(request)

    @after_model(can_jump_to=["model", "end"])
    def check_batch(
        state: AgentState[None], runtime: Runtime[None]
    ) -> dict[str, object] | None:
        nonlocal limited
        message = state["messages"][-1]
        if not isinstance(message, AIMessage):
            raise AgentError("Unexpected model response.")
        reason = message.response_metadata.get("finish_reason")
        if reason == "content_filter":
            return {"jump_to": "end"}
        if reason not in ("stop", "tool_calls"):
            raise AgentError("Unexpected model response.")
        batch = _tool_batch(message)
        if not batch:
            if reason == "tool_calls":
                raise AgentError("Unexpected model response.")
            return None
        incoming = {call.call_id for call in batch}
        if "" in incoming or len(incoming) != len(batch) or incoming & call_ids:
            raise AgentError("Invalid tool call correlation.")
        call_ids.update(incoming)
        if trace.model_requests == MAX_TURNS:
            limited = True
            return {"jump_to": "end"}
        try:
            validate_lookup_request(batch)
        except ValueError as error:
            for _ in batch:
                trace.tool_outcome("validation_error")
            return {
                "messages": [
                    ToolMessage(
                        content=json.dumps(
                            {"status": "validation_error", "detail": str(error)}
                        ),
                        tool_call_id=call.call_id,
                    )
                    for call in batch
                ],
                "jump_to": "model",
            }
        return None

    try:
        with tracing_context(enabled=False):
            agent = create_agent(
                model,
                tools=[tool],
                system_prompt=AGENT_INSTRUCTIONS,
                middleware=[count_call, check_batch],
            )
            final: object = agent.invoke(  # pyright: ignore[reportUnknownMemberType]
                {"messages": [HumanMessage(content=PROMPT)]}
            )
    except (AgentError, GroqError, ValueError):
        return "model_error", None

    if limited:
        return "turn_limit", None
    if not isinstance(final, dict):
        return "model_error", None
    messages = cast(dict[str, object], final).get("messages")
    if not isinstance(messages, list) or not messages:
        return "model_error", None
    message = cast(Sequence[object], messages)[-1]
    if not isinstance(message, AIMessage):
        return "model_error", None
    answer = message.text.strip()
    if (
        answer == UNABLE_TO_ANSWER
        or message.additional_kwargs.get("refusal")
        or message.response_metadata.get("finish_reason") == "content_filter"
    ):
        return "unable_to_answer", None
    return ("answered", answer) if answer else ("model_error", None)


def _run(
    implementation: Path,
    scenario: str,
    mode: Mode,
    key: str,
    lookup: Lookup,
    transport: httpx.BaseTransport | None = None,
) -> Run:
    trace = Trace()
    with httpx.Client(transport=transport) as http:
        if implementation == "SDK":
            with OpenAI(
                api_key=key,
                base_url=BASE_URL,
                timeout=TIMEOUT_SECONDS,
                max_retries=0,
                http_client=http,
            ) as sdk:
                status, answer = run_sdk(sdk, lookup, trace)
        else:
            model = ChatGroq(
                model=MODEL,
                api_key=SecretStr(key),
                timeout=TIMEOUT_SECONDS,
                max_retries=0,
                reasoning_effort="low",
                model_kwargs={
                    "max_completion_tokens": MAX_OUTPUT_TOKENS,
                    "include_reasoning": False,
                },
                http_client=http,
            )
            status, answer = run_langchain(model, lookup, trace)
    trace.events.append(Event(trace.model_requests, status))
    return Run(
        scenario,
        implementation,
        mode,
        trace.model_requests,
        trace.lookups,
        tuple(trace.events),
        status,
        answer,
    )


def _fixture_transport(
    scenario: Scenario, requests: list[dict[str, object]]
) -> httpx.MockTransport:
    replies = iter(scenario.replies)

    def respond(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == f"{BASE_URL}/chat/completions"
        requests.append(json.loads(request.content))
        reply = next(replies)
        if isinstance(reply, int):
            return httpx.Response(
                reply, json={"error": {"message": "private fixture message"}}
            )
        message = (
            {"role": "assistant", "content": reply} if isinstance(reply, str) else reply
        )
        if isinstance(reply, dict):
            message = {"role": "assistant", "content": None, **reply}
        return httpx.Response(
            200,
            json={
                "id": f"fixture-{len(requests)}",
                "object": "chat.completion",
                "created": 0,
                "model": MODEL,
                "choices": [
                    {
                        "index": 0,
                        "message": message,
                        "finish_reason": "tool_calls"
                        if "tool_calls" in message
                        else "stop",
                    }
                ],
            },
        )

    return httpx.MockTransport(respond)


def compare_offline(scenario: Scenario) -> tuple[Run, Run]:
    """Drive both real SDK adapters with independent copies of scripted replies."""

    def catalog(topic: str) -> str | None:
        if scenario.fail_lookup:
            raise RuntimeError("private fixture tool error")
        return lookup_topic(topic)

    sdk_requests: list[dict[str, object]] = []
    framework_requests: list[dict[str, object]] = []
    sdk = _run(
        "SDK",
        scenario.name,
        "offline",
        "fixture-key",
        catalog,
        _fixture_transport(scenario, sdk_requests),
    )
    framework = _run(
        "LangChain",
        scenario.name,
        "offline",
        "fixture-key",
        catalog,
        _fixture_transport(scenario, framework_requests),
    )

    for run, requests in ((sdk, sdk_requests), (framework, framework_requests)):
        if run.model_requests != len(requests):
            raise ValueError(
                f"{run.implementation} model count differs from HTTP requests."
            )
        settings = {
            "model": MODEL,
            "reasoning_effort": "low",
            "include_reasoning": False,
            "max_completion_tokens": MAX_OUTPUT_TOKENS,
        }
        if any(
            request.get(key) != value
            for request in requests
            for key, value in settings.items()
        ):
            raise ValueError(f"{run.implementation} sent unexpected model settings.")
    if (
        sdk_requests
        and framework_requests
        and any(
            sdk_requests[0][field] != framework_requests[0][field]
            for field in ("messages", "tools")
        )
    ):
        raise ValueError("The starting messages or tool definitions differ.")
    return sdk, framework


def print_comparison(sdk: Run, framework: Run) -> None:
    print(f"\n{sdk.scenario} ({sdk.mode})")
    for run in (sdk, framework):
        print(
            f"  {run.implementation:<9} {run.status:<16} "
            f"model={run.model_requests} lookup={run.lookups}"
        )
        print(
            "    "
            + " -> ".join(f"{event.turn}:{event.category}" for event in run.events)
        )
        if run.answer is not None:
            print(f"    Answer: {run.answer}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare the direct SDK and LangChain catalog loops."
    )
    parser.add_argument(
        "--live", action="store_true", help="Run one comparison on Groq"
    )
    arguments = parser.parse_args(argv)
    print("SDK: AgentHub controls the model–tool loop.")
    print(
        "LangChain: its agent graph routes turns; AgentHub validates calls and limits execution."
    )
    if arguments.live:
        key = os.environ.get("GROQ_API_KEY", "").strip()
        if not key:
            parser.exit(1, "Set GROQ_API_KEY before running the live comparison.\n")
        sdk = _run("SDK", "successful lookup", "live", key, lookup_topic)
        framework = _run("LangChain", "successful lookup", "live", key, lookup_topic)
        print_comparison(sdk, framework)
        return (
            0
            if all(
                run.status == "answered" and run.lookups == 1
                for run in (sdk, framework)
            )
            else 1
        )

    matched = True
    for scenario in SCENARIOS:
        try:
            sdk, framework = compare_offline(scenario)
        except ValueError as error:
            parser.exit(1, f"{scenario.name}: {error}\n")
        print_comparison(sdk, framework)
        for run in (sdk, framework):
            counts = (run.status, run.model_requests, run.lookups)
            valid_answer = run.status != "answered" or CATALOG_TEXT in (
                run.answer or ""
            )
            if counts != scenario.expected or not valid_answer:
                print(f"  Unexpected result for {run.implementation}.")
                matched = False
    return int(not matched)


if __name__ == "__main__":
    raise SystemExit(main())
