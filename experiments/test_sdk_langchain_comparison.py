import json

import pytest
from experiments.sdk_langchain_comparison import compare_offline
from experiments.sdk_langchain_fixtures import SCENARIOS, Scenario, tool_reply

_CATALOG_TEXT = (
    "AgentHub is an extensible multi-agent orchestration and automation platform."
)


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.name)
def test_offline_comparison_runs_the_same_scenario_twice(scenario: Scenario) -> None:
    sdk, langchain = compare_offline(scenario)

    for run in (sdk, langchain):
        assert (run.status, run.model_requests, run.lookups) == scenario.expected
        assert run.events[-1].category == run.status
        if run.status == "answered":
            assert run.answer is not None and _CATALOG_TEXT in run.answer
        assert run.mode == "offline"

    assert [event.category for event in sdk.events] == [
        event.category for event in langchain.events
    ]


@pytest.mark.parametrize(
    "rejected",
    [
        tool_reply(("wrong", "write_file", '{"topic":"AgentHub"}')),
        tool_reply(
            ("first", "lookup_topic", '{"topic":"AgentHub"}'),
            ("second", "lookup_topic", '{"topic":"AgentHub"}'),
        ),
        tool_reply(
            ("invalid-json", "lookup_topic", "{"),
            ("valid", "lookup_topic", '{"topic":"AgentHub"}'),
        ),
        tool_reply(("bad-fields", "lookup_topic", '{"topic":"AgentHub","extra":1}')),
        tool_reply(("blank", "lookup_topic", '{"topic":" " }')),
        tool_reply(("missing", "lookup_topic", json.dumps({}))),
    ],
)
def test_rejects_entire_batch_before_either_version_executes_a_tool(
    rejected: dict[str, object],
) -> None:
    scenario = Scenario(
        "rejected batch", (rejected, "Direct final answer."), ("answered", 2, 0)
    )
    for run in compare_offline(scenario):
        assert (run.status, run.model_requests, run.lookups) == scenario.expected
        assert any(e.category == "tool_rejected" and e.turn == 1 for e in run.events)


def test_provider_error_counts_one_attempt_and_does_not_leak_payload() -> None:
    scenario = Scenario("provider fails", (429,), ("model_error", 1, 0))
    for run in compare_offline(scenario):
        assert (run.status, run.model_requests, run.lookups) == scenario.expected
        assert "private fixture message" not in repr(run)


def test_offline_runs_are_isolated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    first = compare_offline(SCENARIOS[0])
    repeat = compare_offline(SCENARIOS[0])
    assert first == repeat
