import json
import sqlite3
import stat
import threading
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from openai import OpenAI

from agenthub import cli
from agenthub.research import ResearchError, ResearchSource
from agenthub.research_checkpoints import (
    CHECKPOINT_DB_NAME,
    pause_research,
    resume_research,
)
from agenthub.research_sources import SourceError, SourcePage, SourceURL

FIRST = "https://docs.example/parse"
SECOND = "https://docs.example/request?secret=hidden"
QUESTION = "How do parsing and requests differ?"


class _Synthesis:
    def __init__(
        self,
        responses: Sequence[str | ResearchError] | None = None,
    ) -> None:
        self._responses = list(responses) if responses is not None else None
        self.calls: list[tuple[str, tuple[ResearchSource, ...]]] = []

    def __call__(self, question: str, sources: Sequence[ResearchSource]) -> str:
        self.calls.append((question, tuple(sources)))
        if self._responses is not None:
            item = self._responses.pop(0)
            if isinstance(item, ResearchError):
                raise item
            return item
        findings = [
            {
                "claim": "The page describes " + source.text,
                "citations": [{"source_id": source.source_id, "quote": source.text}],
            }
            for source in sources
        ]
        return json.dumps(
            {
                "status": "answered",
                "answer": "Parsing and requests differ.",
                "findings": findings,
            }
        )


def _configure_cli(
    monkeypatch: pytest.MonkeyPatch,
    store_dir: Path,
    fetch: Callable[[SourceURL], SourcePage],
    synthesize: _Synthesis,
    *,
    api_key: str | None = "test-key",
) -> None:
    monkeypatch.setenv("XDG_STATE_HOME", str(store_dir))
    if api_key is None:
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GROQ_API_KEY", api_key)
    monkeypatch.setattr(cli, "fetch_source", fetch)

    def respond(
        client: OpenAI, question: str, sources: Sequence[ResearchSource]
    ) -> str:
        return synthesize(question, sources)

    monkeypatch.setattr(cli, "synthesize_research", respond)


def _extract_run_id(stdout: str) -> str:
    for line in stdout.splitlines():
        if line.startswith("Run ID: "):
            return line.removeprefix("Run ID: ").strip()
    raise AssertionError(f"Missing Run ID in stdout:\n{stdout}")


def _fetch_trap(source: SourceURL) -> SourcePage:
    raise AssertionError(f"Unexpected fetch during resume: {source.url}")


def _mixed_fetch(source: SourceURL) -> SourcePage:
    if source.url == FIRST:
        raise SourceError("source request timed out.")
    return SourcePage(source.url, "Requests retrieve resources.")


def _reversed_fetch(source: SourceURL) -> SourcePage:
    if source.url == SECOND:
        return SourcePage(source.url, "Requests retrieve resources.")
    return SourcePage(FIRST + "/guide", "Parsing separates URL components.")


def test_pause_saves_checkpoint_without_key_or_model_call_and_resume_skips_fetch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, _mixed_fetch, synthesize, api_key=None)

    assert (
        cli.main(
            ["research", QUESTION, "--source", FIRST, "--source", SECOND, "--pause"]
        )
        == 0
    )
    paused = capsys.readouterr()
    run_id = _extract_run_id(paused.out)
    assert "Status: awaiting_approval" in paused.out
    assert "[S1] skipped (docs.example): source request timed out." in paused.out
    assert (
        f"[S2] read ({len('Requests retrieve resources.')} chars) {SECOND}"
        in paused.out
    )
    assert f"Resume: agenthub research --resume {run_id}" in paused.out
    assert "secret" not in paused.err
    assert f"Paused before synthesis. Run ID: {run_id}" in paused.err
    assert len(synthesize.calls) == 0

    checkpoint_dir = tmp_path / "agenthub" / "checkpoints"
    db_path = checkpoint_dir / CHECKPOINT_DB_NAME
    assert db_path.is_file()
    assert stat.S_IMODE(checkpoint_dir.stat().st_mode) == 0o700
    assert stat.S_IMODE(db_path.stat().st_mode) == 0o600
    raw_bytes = db_path.read_bytes()
    assert b"test-key" not in raw_bytes
    assert b"GROQ_API_KEY" not in raw_bytes

    _configure_cli(monkeypatch, tmp_path, _fetch_trap, synthesize, api_key="resume-key")
    assert cli.main(["research", "--resume", run_id]) == 0
    resumed = capsys.readouterr()
    assert len(synthesize.calls) == 1
    assert [source.source_id for source in synthesize.calls[0][1]] == ["S2"]
    assert "Reading source" not in resumed.err
    assert "[S1]" not in resumed.out
    assert "[S2] “Requests retrieve resources.”" in resumed.out
    assert SECOND in resumed.out
    assert b"resume-key" not in db_path.read_bytes()

    # Replaying a completed run must fail with empty stdout and zero extra model calls.
    assert cli.main(["research", "--resume", run_id]) == 1
    replay = capsys.readouterr()
    assert replay.out == ""
    assert "already completed" in replay.err
    assert len(synthesize.calls) == 1


def test_pause_with_reversed_completion_preserves_ids_on_resume(
    tmp_path: Path,
) -> None:
    s2_done = threading.Event()
    events: list[str] = []

    def fetch(source: SourceURL) -> SourcePage:
        if source.url == FIRST:
            assert s2_done.wait(timeout=5.0), "S2 did not finish before S1"
            return SourcePage(FIRST + "/guide", "Parsing separates URL components.")
        page = SourcePage(source.url, "Requests retrieve resources.")
        s2_done.set()
        return page

    from agenthub.research import research_request

    summary = pause_research(
        research_request(QUESTION, [FIRST, SECOND]),
        fetch,
        events.append,
        store_dir=tmp_path,
    )
    assert events.index("Read source 2/2 (S2, docs.example).") < events.index(
        "Read source 1/2 (S1, docs.example)."
    )
    assert [source.source_id for source in summary.sources] == ["S1", "S2"]

    synthesize = _Synthesis()
    report = resume_research(
        summary.run_id, synthesize, events.append, store_dir=tmp_path
    )
    assert len(synthesize.calls) == 1
    assert [source.source_id for source in synthesize.calls[0][1]] == ["S1", "S2"]
    assert synthesize.calls[0][1][0].url == FIRST + "/guide"
    assert synthesize.calls[0][1][1].url == SECOND
    assert report.answer == "Parsing and requests differ."


def test_retry_after_synthesis_and_citation_failures_skips_refetch(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    bad_citation = json.dumps(
        {
            "status": "answered",
            "answer": "An answer",
            "findings": [
                {
                    "claim": "Claim",
                    "citations": [{"source_id": "S1", "quote": "Invented quote"}],
                }
            ],
        }
    )
    good_payload = json.dumps(
        {
            "status": "answered",
            "answer": "# <img src=x>",
            "findings": [
                {
                    "claim": "[fake](https://bad.invalid/)",
                    "citations": [
                        {
                            "source_id": "S1",
                            "quote": "Parsing separates URL components.",
                        }
                    ],
                }
            ],
        }
    )
    synthesize = _Synthesis(
        [
            ResearchError("Groq request failed: rate limit reached."),
            bad_citation,
            good_payload,
        ]
    )
    _configure_cli(monkeypatch, tmp_path, _reversed_fetch, synthesize, api_key=None)
    assert cli.main(["research", QUESTION, "--source", FIRST, "--pause"]) == 0
    run_id = _extract_run_id(capsys.readouterr().out)

    _configure_cli(monkeypatch, tmp_path, _fetch_trap, synthesize)
    assert cli.main(["research", "--resume", run_id]) == 1
    first_try = capsys.readouterr()
    assert first_try.out == ""
    assert "rate limit" in first_try.err

    assert cli.main(["research", "--resume", run_id]) == 1
    second_try = capsys.readouterr()
    assert second_try.out == ""
    assert "citation" in second_try.err.lower()

    assert cli.main(["research", "--resume", run_id]) == 0
    third_try = capsys.readouterr()
    assert len(synthesize.calls) == 3
    assert "Reading source" not in third_try.err
    assert "<img" not in third_try.out
    assert "[fake](https://" not in third_try.out
    assert FIRST + "/guide" in third_try.out


def test_pause_when_all_sources_fail_creates_no_checkpoint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def fail_all(source: SourceURL) -> SourcePage:
        raise SourceError("HTTP 404")

    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, fail_all, synthesize, api_key=None)
    assert (
        cli.main(
            ["research", QUESTION, "--source", FIRST, "--source", SECOND, "--pause"]
        )
        == 1
    )
    result = capsys.readouterr()
    assert result.out == ""
    assert "no usable sources" in result.err.lower()
    assert len(synthesize.calls) == 0

    db_path = tmp_path / "agenthub" / "checkpoints" / CHECKPOINT_DB_NAME
    if db_path.exists():
        with sqlite3.connect(str(db_path)) as conn:
            count = conn.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0]
        assert count == 0


def test_normal_run_writes_no_checkpoint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, _reversed_fetch, synthesize)

    assert cli.main(["research", QUESTION, "--source", FIRST]) == 0
    result = capsys.readouterr()
    assert "## Answer" in result.out
    assert not (tmp_path / "agenthub" / "checkpoints" / CHECKPOINT_DB_NAME).exists()


@pytest.mark.parametrize(
    "args",
    [
        ["research", "--resume", "../escape"],
        ["research", "--resume", "run-UPPERCASE123"],
        ["research", "--resume", "run-short"],
        ["research", "--resume", "run-0123456789ab", QUESTION],
        ["research", "--resume", "run-0123456789ab", "--source", FIRST],
        ["research", "--resume", "run-0123456789ab", "--pause"],
        ["research", QUESTION],
        ["research", "--source", FIRST],
    ],
)
def test_invalid_cli_combinations_and_run_ids_exit_2(
    args: list[str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, _fetch_trap, synthesize)
    with pytest.raises(SystemExit) as error:
        cli.main(args)
    assert error.value.code == 2
    assert capsys.readouterr().out == ""
    assert len(synthesize.calls) == 0


def test_missing_and_corrupt_checkpoints_fail_safely(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, _fetch_trap, synthesize)

    # Missing database file.
    assert cli.main(["research", "--resume", "run-0123456789ab"]) == 1
    missing = capsys.readouterr()
    assert missing.out == ""
    assert "not found" in missing.err.lower()
    assert not (tmp_path / "agenthub" / "checkpoints" / CHECKPOINT_DB_NAME).exists()

    # Corrupt database bytes.
    checkpoint_dir = tmp_path / "agenthub" / "checkpoints"
    checkpoint_dir.mkdir(parents=True, mode=0o700)
    db_path = checkpoint_dir / CHECKPOINT_DB_NAME
    db_path.write_bytes(b"not a sqlite database")
    assert cli.main(["research", "--resume", "run-0123456789ab"]) == 1
    corrupt = capsys.readouterr()
    assert corrupt.out == ""
    assert "corrupted" in corrupt.err.lower()

    # Missing required state fields inside a valid SQLite checkpoint DB.
    db_path.unlink()
    with sqlite3.connect(str(db_path)) as conn:
        saver = SqliteSaver(conn, serde=JsonPlusSerializer(pickle_fallback=False))
        saver.setup()
        saver.put(
            {"configurable": {"thread_id": "run-deadbeef0123", "checkpoint_ns": ""}},
            {
                "v": 1,
                "id": "ckpt-1",
                "ts": "2026-12-27T00:00:00+00:00",
                "channel_values": {"run_id": "run-deadbeef0123", "status": "bogus"},
                "channel_versions": {"run_id": 1, "status": 1},
                "versions_seen": {},
                "updated_channels": ["run_id", "status"],
            },
            {"source": "loop", "step": 0, "parents": {}},
            {"run_id": 1, "status": 1},
        )
    assert cli.main(["research", "--resume", "run-deadbeef0123"]) == 1
    incomplete = capsys.readouterr()
    assert incomplete.out == ""
    assert "corrupted" in incomplete.err.lower()
    assert len(synthesize.calls) == 0


def test_resume_requires_groq_api_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synthesize = _Synthesis()
    _configure_cli(monkeypatch, tmp_path, _reversed_fetch, synthesize, api_key=None)
    assert cli.main(["research", "--resume", "run-0123456789ab"]) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert "GROQ_API_KEY" in result.err
    assert len(synthesize.calls) == 0
