from itertools import count

import pytest

from agenthub.single_agent import (
    AgentError,
    ModelTurn,
    ToolCall,
    ToolResult,
    lookup_topic,
    run_agent,
)


class ScriptedModel:
    def __init__(self, *turns: ModelTurn) -> None:
        self.turns = iter(turns)
        self.feedback: list[list[ToolResult]] = []

    def __call__(self, feedback: list[ToolResult]) -> ModelTurn:
        self.feedback.append(list(feedback))
        return next(self.turns)


def lookup_call(call_id: str = "call-1") -> ToolCall:
    return ToolCall(call_id, "lookup_topic", '{"topic":"AgentHub"}')


def test_lookup_result_is_returned_to_model() -> None:
    model = ScriptedModel(
        ModelTurn(calls=(lookup_call(),)),
        ModelTurn(text="AgentHub is an extensible multi-agent orchestration platform."),
    )
    events: list[str] = []

    answer = run_agent(model, lookup_topic, events.append)

    assert "orchestration" in answer
    result = model.feedback[1][0]
    assert result.call_id == "call-1"
    assert result.status == "ok"
    assert "orchestration" in result.detail
    assert any("lookup succeeded" in event for event in events)


@pytest.mark.parametrize(
    "arguments", ["{}", '{"topic":" "}', '{"topic":7}', '{"topic":"ok","x":1}', "{"]
)
def test_invalid_arguments_can_be_corrected(arguments: str) -> None:
    model = ScriptedModel(
        ModelTurn(calls=(ToolCall("bad", "lookup_topic", arguments),)),
        ModelTurn(calls=(lookup_call("corrected"),)),
        ModelTurn(text="Found it."),
    )
    topics: list[str] = []
    events: list[str] = []

    def lookup(topic: str) -> str:
        topics.append(topic)
        return "Catalog value"

    assert run_agent(model, lookup, events.append) == "Found it."
    assert topics == ["AgentHub"]
    assert model.feedback[1][0].status == "validation_error"
    assert model.feedback[2][0].status == "ok"
    assert any("topic" in event for event in events)


@pytest.mark.parametrize(
    "calls",
    [
        (ToolCall("other", "write_file", '{"topic":"AgentHub"}'),),
        (lookup_call("first"), lookup_call("second")),
    ],
)
def test_batch_is_rejected_before_any_dispatch(calls: tuple[ToolCall, ...]) -> None:
    model = ScriptedModel(ModelTurn(calls=calls), ModelTurn(text="Direct answer."))
    events: list[str] = []

    def forbidden_lookup(topic: str) -> str:
        pytest.fail(f"Unexpected lookup for {topic}")

    assert run_agent(model, forbidden_lookup, events.append) == "Direct answer."
    assert [r.call_id for r in model.feedback[1]] == [c.call_id for c in calls]
    assert all(r.status == "validation_error" for r in model.feedback[1])


@pytest.mark.parametrize("final", ["Recovered.", "AGENTHUB_UNABLE_TO_ANSWER"])
def test_tool_error_feedback_and_recovery(final: str) -> None:
    recovered = final == "Recovered."
    turns = [ModelTurn(calls=(lookup_call(),))]
    if recovered:
        turns.append(ModelTurn(calls=(lookup_call("retry"),)))
    turns.append(ModelTurn(text=final))
    model = ScriptedModel(*turns)
    attempts = count()
    events: list[str] = []

    def lookup(topic: str) -> str:
        if next(attempts) == 0:
            raise RuntimeError("private tool exception")
        return "Catalog value"

    if recovered:
        assert run_agent(model, lookup, events.append) == final
        assert model.feedback[2][0].status == "ok"
    else:
        with pytest.raises(AgentError, match="unable to answer"):
            run_agent(model, lookup, events.append)

    assert next(attempts) == (2 if recovered else 1)
    assert model.feedback[1][0].status == "tool_error"
    assert any("lookup failed" in event for event in events)
    assert "private tool exception" not in repr((events, model.feedback))


@pytest.mark.parametrize("final_answer", [True, False])
def test_fourth_turn_can_answer_but_cannot_dispatch(final_answer: bool) -> None:
    final = (
        ModelTurn(text="Final.")
        if final_answer
        else ModelTurn(calls=(lookup_call("last"),))
    )
    model = ScriptedModel(
        *(ModelTurn(calls=(lookup_call(str(i)),)) for i in range(3)), final
    )
    topics: list[str] = []

    def lookup(topic: str) -> None:
        topics.append(topic)
        return None

    events: list[str] = []
    if final_answer:
        assert run_agent(model, lookup, events.append) == "Final."
    else:
        with pytest.raises(AgentError, match="Turn limit reached"):
            run_agent(model, lookup, events.append)

    assert len(model.feedback) == 4
    assert topics == ["AgentHub"] * 3
    assert all(turn[0].status == "not_found" for turn in model.feedback[1:])
