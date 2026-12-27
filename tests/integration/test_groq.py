import json
from typing import cast

import httpx
import pytest
from openai import OpenAI

from agenthub.groq import BASE_URL, MODEL, GroqTurn
from agenthub.single_agent import (
    AgentError,
    lookup_topic,
    run_agent,
    run_structured_agent,
)


def response_body(
    message: dict[str, object], finish_reason: str = "stop"
) -> dict[str, object]:
    return {
        "id": "chat-test",
        "object": "chat.completion",
        "model": MODEL,
        "created": 0,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", **message},
                "finish_reason": finish_reason,
            }
        ],
    }


def test_replays_correlated_tool_result_through_groq() -> None:
    call: dict[str, object] = {
        "type": "function",
        "id": "call-test",
        "function": {"name": "lookup_topic", "arguments": '{"topic":"AgentHub"}'},
    }
    requests: list[dict[str, object]] = []
    responses = iter(
        [
            response_body(
                {"tool_calls": [call], "content": None, "reasoning": "private detail"},
                "tool_calls",
            ),
            response_body({"content": "Verified answer."}),
        ]
    )

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == f"{BASE_URL}/chat/completions"
        assert request.headers["Authorization"] == "Bearer offline-key"
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=next(responses))

    events: list[str] = []
    with OpenAI(
        api_key="offline-key",
        base_url=BASE_URL,
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    ) as client:
        assert (
            run_agent(
                GroqTurn(client, "Find the purpose."), lookup_topic, events.append
            )
            == "Verified answer."
        )

    assert len(requests) == 2
    for request in requests:
        assert request["model"] == MODEL
        assert request["include_reasoning"] is False
        assert request["tools"] == requests[0]["tools"]
    follow_up = requests[1]["messages"]
    assert isinstance(follow_up, list)
    history = cast(list[dict[str, object]], follow_up)
    assert history[2] == {"role": "assistant", "content": None, "tool_calls": [call]}
    assert history[3]["role"] == "tool"
    assert history[3]["tool_call_id"] == "call-test"
    result = history[3]["content"]
    assert isinstance(result, str)
    assert json.loads(result) == {"status": "ok", "detail": lookup_topic("AgentHub")}
    assert "private detail" not in repr(events)


def test_json_mode_exposes_only_successful_evidence_on_the_wire() -> None:
    def call(reference: str, topic: str) -> dict[str, object]:
        return {
            "type": "function",
            "id": reference,
            "function": {
                "name": "lookup_topic",
                "arguments": json.dumps({"topic": topic}),
            },
        }

    responses = iter(
        [
            response_body({"tool_calls": [call("miss", "unknown")]}, "tool_calls"),
            response_body({"tool_calls": [call("hit", "AgentHub")]}, "tool_calls"),
            response_body({"content": '{"status":"answered","evidence_ref":"hit"}'}),
        ]
    )
    requests: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=next(responses))

    with OpenAI(
        api_key="offline-key",
        base_url=BASE_URL,
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    ) as client:
        result = run_structured_agent(
            GroqTurn(client, "Find the purpose.", structured=True), lookup_topic, print
        )

    assert result.answer == lookup_topic("AgentHub")
    assert len(requests) == 3
    for request in requests:
        assert request["tools"] == requests[0]["tools"]
        assert "response_format" not in request
    history = cast(list[dict[str, object]], requests[-1]["messages"])
    instruction = history[0]["content"]
    assert isinstance(instruction, str) and "evidence_ref" in instruction
    assert history[3]["role"] == "tool"
    assert history[3]["tool_call_id"] == "miss"
    missed = cast(str, history[3]["content"])
    assert "evidence_ref" not in json.loads(missed)
    assert history[5]["role"] == "tool"
    assert history[5]["tool_call_id"] == "hit"
    found = cast(str, history[5]["content"])
    assert json.loads(found)["evidence_ref"] == "hit"


@pytest.mark.parametrize("structured", [False, True])
@pytest.mark.parametrize(
    ("case", "expected"),
    [
        ("timeout", "timed out"),
        ("provider", "rate limit reached"),
        ("authentication", "rejected GROQ_API_KEY"),
        ("tool_use_failed", "rejected a generated tool call"),
        ("incomplete", "unusable response"),
        ("malformed", "unusable response"),
        ("refusal", "unable to answer"),
        ("filter", "unable to answer"),
    ],
)
def test_reports_provider_failures_without_raw_details(
    case: str, expected: str, structured: bool
) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if case == "timeout":
            raise httpx.ReadTimeout("private transport detail", request=request)
        if case == "provider":
            return httpx.Response(
                429, json={"error": {"message": "private provider detail"}}
            )
        if case == "authentication":
            return httpx.Response(
                401, json={"error": {"message": "private authentication detail"}}
            )
        if case == "tool_use_failed":
            return httpx.Response(
                400,
                json={
                    "error": {"code": "tool_use_failed", "message": "private detail"}
                },
            )
        if case == "incomplete":
            return httpx.Response(
                200, json=response_body({"content": "truncated"}, "length")
            )
        if case == "malformed":
            return httpx.Response(200, json={"choices": [{}]})
        if case == "filter":
            return httpx.Response(200, json=response_body({}, "content_filter"))
        return httpx.Response(
            200,
            json=response_body({"content": None, "refusal": "private refusal detail"}),
        )

    events: list[str] = []
    with OpenAI(
        api_key="offline-key",
        base_url=BASE_URL,
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    ) as client:
        execute = run_structured_agent if structured else run_agent
        with pytest.raises(AgentError, match=expected) as exc:
            execute(
                GroqTurn(client, "Request", structured=structured),
                lookup_topic,
                events.append,
            )

    assert len(calls) == 1
    assert "private" not in str(exc.value) + repr(events)
