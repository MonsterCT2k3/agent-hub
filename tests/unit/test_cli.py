import json
import re
from collections.abc import Callable
from importlib.metadata import version

import pytest
from openai import OpenAI

from agenthub.cli import main
from agenthub.single_agent import ModelTurn, ToolCall, ToolResult, lookup_topic


def test_version_uses_installed_package_metadata(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])

    assert exit_info.value.code == 0
    output = capsys.readouterr()
    assert output.out == f"agenthub {version('agenthub')}\n"
    assert output.err == ""


@pytest.mark.parametrize("arguments", [[], ["-h"], ["--help"]])
def test_help_lists_available_options(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    if arguments:
        with pytest.raises(SystemExit) as exit_info:
            main(arguments)
        assert exit_info.value.code == 0
    else:
        assert main(arguments) == 0

    output = capsys.readouterr()
    assert re.search(r"^usage: agenthub\b", output.out)
    assert "--help" in output.out
    assert "--version" in output.out
    assert output.err == ""


def test_unknown_argument_exits_with_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--unknown"])

    assert exit_info.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "--unknown" in output.err


def test_run_rejects_blank_input_before_setup(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(SystemExit) as exit_info:
        main(["run", "   "])

    assert exit_info.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "nonblank" in output.err


def test_run_reports_missing_credentials(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    assert main(["run", "Explain AgentHub"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "GROQ_API_KEY" in output.err


def test_run_keeps_answer_on_stdout_and_starts_fresh(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:

    requests: list[str] = []

    def make_turn(
        client: OpenAI, request: str
    ) -> Callable[[list[ToolResult]], ModelTurn]:
        requests.append(request)

        def next_turn(feedback: list[ToolResult]) -> ModelTurn:
            assert feedback == []
            return ModelTurn(text=f"Answer for {request}")

        return next_turn

    monkeypatch.setenv("GROQ_API_KEY", "unit-test-key")
    monkeypatch.setattr("agenthub.cli.GroqTurn", make_turn)

    for request in ("first", "second"):
        assert main(["run", request]) == 0
        output = capsys.readouterr()
        assert output.out == f"Answer for {request}\n"
        assert output.err == "Turn 1/4: requesting model response.\n"

    assert requests == ["first", "second"]


def test_run_reports_terminal_failure_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:

    from agenthub.single_agent import AgentError

    def make_turn(
        client: OpenAI, request: str
    ) -> Callable[[list[ToolResult]], ModelTurn]:
        def fail(feedback: list[ToolResult]) -> ModelTurn:
            raise AgentError("Groq request timed out.")

        return fail

    monkeypatch.setenv("GROQ_API_KEY", "unit-test-key")
    monkeypatch.setattr("agenthub.cli.GroqTurn", make_turn)

    assert main(["run", "AgentHub"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "request timed out" in output.err


def _script_runs(
    monkeypatch: pytest.MonkeyPatch,
    *runs: tuple[ModelTurn, ...],
) -> list[list[ToolResult]]:
    feedback_seen: list[list[ToolResult]] = []
    scripts = iter(runs)

    def make_turn(
        client: OpenAI, request: str, *, structured: bool = False
    ) -> Callable[[list[ToolResult]], ModelTurn]:
        assert structured
        responses = iter(next(scripts))

        def next_turn(feedback: list[ToolResult]) -> ModelTurn:
            feedback_seen.append(feedback)
            return next(responses)

        return next_turn

    monkeypatch.setenv("GROQ_API_KEY", "unit-test-key")
    monkeypatch.setattr("agenthub.cli.GroqTurn", make_turn)
    return feedback_seen


def _call(reference: str, topic: str) -> ModelTurn:
    return ModelTurn(
        calls=(ToolCall(reference, "lookup_topic", json.dumps({"topic": topic})),)
    )


def test_json_answer_quotes_an_earlier_lookup(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _script_runs(
        monkeypatch,
        (
            _call("first", " AgentHub "),
            _call("second", "Phase 1"),
            ModelTurn(text='{"status":"answered","evidence_ref":"first"}'),
        ),
    )

    assert main(["run", "--json", "Describe AgentHub"]) == 0
    out = capsys.readouterr()
    assert out.out.count("\n") == 1
    quote = lookup_topic("AgentHub")
    assert json.loads(out.out) == {
        "status": "answered",
        "answer": quote,
        "evidence": [{"topic": "agenthub", "text": quote}],
    }
    assert out.err.count("lookup succeeded") == 2


@pytest.mark.parametrize("topic", ["missing", "AgentHub"])
def test_json_insufficiency_is_a_valid_terminal_result(
    topic: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _script_runs(
        monkeypatch,
        (
            _call("ref", topic),
            ModelTurn(text='{"status":"insufficient_evidence","evidence_ref":null}'),
        ),
    )

    assert main(["run", "--json", "Answer if supported"]) == 1
    out = capsys.readouterr()
    assert json.loads(out.out) == {
        "status": "insufficient_evidence",
        "answer": None,
        "evidence": [],
    }
    assert "Insufficient evidence" in out.err


@pytest.mark.parametrize(
    "decision",
    [
        "Private extra prose; not JSON",
        '{"status":"answered"}',
        '{"status":"answered","evidence_ref":7}',
        '{"status":"answered","evidence_ref":"ref","answer":"Private extra claim"}',
        '{"status":"answered","evidence_ref":"ref","evidence_ref":"ref"}',
        '{"status":"other","evidence_ref":null}',
        '{"status":"insufficient_evidence","evidence_ref":"ref"}',
        '```json\n{"status":"answered","evidence_ref":"ref"}\n```',
    ],
)
def test_json_rejects_invalid_final_decisions(
    decision: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    requests = _script_runs(
        monkeypatch, (_call("ref", "agenthub"), ModelTurn(text=decision))
    )

    assert main(["run", "--json", "Describe AgentHub"]) == 1
    out = capsys.readouterr()
    assert len(requests) == 2
    assert out.out == ""
    assert "Invalid model decision" in out.err
    assert "Private" not in out.err


def test_json_source_must_come_from_a_success_in_this_run(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    decision = ModelTurn(text='{"status":"answered","evidence_ref":"ref"}')
    _script_runs(
        monkeypatch,
        (_call("ref", "agenthub"), decision),
        (decision,),
        (_call("ref", "missing"), decision),
    )

    arguments = ["run", "--json", "Describe AgentHub"]
    assert main(arguments) == 0
    capsys.readouterr()
    for _ in range(2):
        assert main(arguments) == 1
        out = capsys.readouterr()
        assert out.out == ""
        assert "Invalid evidence reference" in out.err


def test_json_exhaustion_leaves_stdout_empty(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    requests = _script_runs(
        monkeypatch, tuple(_call(str(i), "agenthub") for i in range(4))
    )

    assert main(["run", "--json", "Describe AgentHub"]) == 1
    out = capsys.readouterr()
    assert len(requests) == 4
    assert out.out == ""
    assert out.err.count("lookup succeeded") == 3
    assert "Turn limit reached" in out.err
