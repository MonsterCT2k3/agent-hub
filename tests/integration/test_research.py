import json
import threading
from collections.abc import Callable, Sequence

import httpx
import pytest
from openai import OpenAI

from agenthub import cli
from agenthub.groq import BASE_URL, MODEL
from agenthub.groq_research import synthesize_research
from agenthub.research import (
    ResearchError,
    ResearchSource,
    render_report,
    research_request,
    run_research,
)
from agenthub.research_sources import SourceError, SourcePage, SourceURL

FIRST = "https://docs.example/parse"
SECOND = "https://docs.example/request?secret=hidden"
QUESTION = "How do parsing and requests differ?"


class _Synthesis:
    def __init__(
        self, payload: dict[str, object] | None = None, error: bool = False
    ) -> None:
        self.payload = payload
        self.error = error
        self.calls: list[tuple[str, tuple[ResearchSource, ...]]] = []

    def __call__(self, question: str, sources: Sequence[ResearchSource]) -> str:
        self.calls.append((question, tuple(sources)))
        if self.error:
            raise ResearchError("Groq request failed.")
        if self.payload is not None:
            return json.dumps(self.payload)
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


class _Pages:
    def __init__(self, *failed: str) -> None:
        self.failed = failed
        self.urls: list[str] = []
        self._lock = threading.Lock()

    def __call__(self, source: SourceURL) -> SourcePage:
        with self._lock:
            self.urls.append(source.url)
        if source.url in self.failed:
            raise SourceError("HTTP 404")
        if source.url == FIRST:
            return SourcePage(FIRST + "/guide", "Parsing separates URL components.")
        return SourcePage(source.url, "Requests retrieve resources.")


def _configure(
    monkeypatch: pytest.MonkeyPatch,
    pages: Callable[[SourceURL], SourcePage],
    synthesize: _Synthesis,
) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(cli, "fetch_source", pages)

    def respond(
        client: OpenAI, question: str, sources: Sequence[ResearchSource]
    ) -> str:
        return synthesize(question, sources)

    monkeypatch.setattr(cli, "synthesize_research", respond)


def _run(*urls: str, question: str = QUESTION) -> int:
    arguments = ["research", question]
    for url in urls:
        arguments.extend(("--source", url))
    return cli.main(arguments)


def test_report_uses_quotes_and_final_urls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    pages, synthesize = _Pages(), _Synthesis()
    _configure(monkeypatch, pages, synthesize)

    assert _run(FIRST, SECOND, FIRST + "#section") == 0
    result = capsys.readouterr()
    assert set(pages.urls) == {FIRST, SECOND}
    assert len(pages.urls) == 2
    assert len(synthesize.calls) == 1
    assert "Reading source 1/2 (S1, docs.example)." in result.err
    assert "Reading source 2/2 (S2, docs.example)." in result.err
    assert "Read source 1/2 (S1, docs.example)." in result.err
    assert "Read source 2/2 (S2, docs.example)." in result.err
    assert "Synthesizing from 2 source(s)." in result.err
    assert result.out.count("## Answer") == 1
    assert "## Findings" in result.out and "## Sources" in result.out
    assert "Parsing separates URL components." in result.out
    assert "Requests retrieve resources." in result.out
    assert FIRST + "/guide" in result.out


def test_partial_failure_reports_only_usable_source(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _configure(monkeypatch, _Pages(SECOND), _Synthesis())

    assert _run(FIRST, SECOND) == 0
    result = capsys.readouterr()
    assert FIRST + "/guide" in result.out
    assert "docs.example/request" not in result.out
    assert "docs.example" in result.err and "HTTP 404" in result.err
    assert "secret" not in result.err


@pytest.mark.parametrize(
    ("source_id", "quote"),
    [
        ("S999", "Parsing separates URL components."),
        ("S1", "Unsupported quote"),
        ("S1", " "),
    ],
)
def test_unverified_citations_produce_no_report(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    source_id: str,
    quote: str,
) -> None:
    synthesis = _Synthesis(
        {
            "status": "answered",
            "answer": "An answer",
            "findings": [
                {
                    "claim": "A finding",
                    "citations": [{"source_id": source_id, "quote": quote}],
                }
            ],
        }
    )
    _configure(monkeypatch, _Pages(), synthesis)

    assert _run(FIRST) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert "citation" in result.err.lower()


@pytest.mark.parametrize(
    ("failed", "model_error", "expected", "call_count"),
    [
        (True, False, "no usable sources", 0),
        (False, True, "Groq request failed", 1),
        (False, False, "insufficient evidence", 1),
    ],
)
def test_operational_failure(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    failed: bool,
    model_error: bool,
    expected: str,
    call_count: int,
) -> None:
    synthesize = _Synthesis(
        {"status": "insufficient_evidence", "answer": "", "findings": []},
        error=model_error,
    )
    _configure(monkeypatch, _Pages(*([FIRST] if failed else [])), synthesize)

    assert _run(FIRST) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert expected.lower() in result.err.lower()
    assert len(synthesize.calls) == call_count


@pytest.mark.parametrize(
    ("question", "urls"),
    [(" ", (FIRST,)), (QUESTION, (FIRST, "not a URL")), (QUESTION, (FIRST,) * 4)],
)
def test_preflight_errors_are_usage_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    question: str,
    urls: tuple[str, ...],
) -> None:
    pages = _Pages()
    _configure(monkeypatch, pages, _Synthesis())

    with pytest.raises(SystemExit) as error:
        _run(*urls, question=question)
    assert error.value.code == 2
    assert capsys.readouterr().out == ""
    assert pages.urls == []


def test_one_strict_groq_request_uses_only_source_ids_and_text() -> None:
    source = ResearchSource("S1", SECOND, "Requests retrieve resources.")
    calls: list[dict[str, object]] = []
    expected = json.dumps(
        {"status": "insufficient_evidence", "answer": "", "findings": []}
    )

    def handle(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == BASE_URL + "/chat/completions"
        payload = json.loads(request.content)
        assert payload["model"] == MODEL
        assert "tools" not in payload
        assert payload["response_format"]["type"] == "json_schema"
        assert payload["response_format"]["json_schema"]["strict"] is True
        assert json.loads(payload["messages"][1]["content"]) == {
            "question": QUESTION,
            "sources": [{"source_id": "S1", "text": source.text}],
        }
        assert "secret=hidden" not in request.content.decode()
        calls.append(payload)
        return httpx.Response(
            200,
            json={
                "id": "offline",
                "object": "chat.completion",
                "model": MODEL,
                "created": 0,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": expected},
                    }
                ],
            },
        )

    with OpenAI(
        api_key="offline-key",
        base_url=BASE_URL,
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handle)),
    ) as client:
        assert synthesize_research(client, QUESTION, [source]) == expected
    assert len(calls) == 1


def test_markdown_escapes_model_markup_and_uses_application_links(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _configure(
        monkeypatch,
        _Pages(),
        _Synthesis(
            {
                "status": "answered",
                "answer": "# <img src=x onerror=alert(1)>",
                "findings": [
                    {
                        "claim": "[fake](https://example.invalid/)\n## Forged heading",
                        "citations": [
                            {
                                "source_id": "S1",
                                "quote": "Parsing separates URL components.",
                            }
                        ],
                    }
                ],
            }
        ),
    )

    assert _run(FIRST) == 0
    result = capsys.readouterr()
    assert "<img" not in result.out
    assert "[fake](https://" not in result.out
    assert "\n## Forged heading" not in result.out
    assert FIRST + "/guide" in result.out


def test_slow_and_fast_sources_run_concurrently() -> None:
    s1_started = threading.Event()
    release_s1 = threading.Event()
    s1_finished = threading.Event()
    events: list[str] = []
    callback_threads: list[int] = []
    main_thread = threading.get_ident()
    synthesize = _Synthesis()

    def fetch(source: SourceURL) -> SourcePage:
        if source.url == FIRST:
            s1_started.set()
            assert release_s1.wait(timeout=5.0), "S1 was never released"
            s1_finished.set()
            return SourcePage(FIRST + "/guide", "Parsing separates URL components.")
        assert s1_started.wait(timeout=5.0), "S1 did not start before S2"
        return SourcePage(source.url, "Requests retrieve resources.")

    def report(message: str) -> None:
        callback_threads.append(threading.get_ident())
        events.append(message)
        if message.startswith("Read source 2/2 (S2,"):
            assert not s1_finished.is_set()
            assert len(synthesize.calls) == 0
            release_s1.set()

    report_result = run_research(
        research_request(QUESTION, [FIRST, SECOND]), fetch, synthesize, report
    )
    assert callback_threads
    assert all(thread_id == main_thread for thread_id in callback_threads)
    assert events[0] == "Reading source 1/2 (S1, docs.example)."
    assert events[1] == "Reading source 2/2 (S2, docs.example)."
    assert events[2] == "Read source 2/2 (S2, docs.example)."
    assert events[3] == "Read source 1/2 (S1, docs.example)."
    assert events[4] == "Synthesizing from 2 source(s)."
    assert len(synthesize.calls) == 1
    assert [source.source_id for source in synthesize.calls[0][1]] == ["S1", "S2"]
    markdown = render_report(report_result)
    assert "[S1]" in markdown and "[S2]" in markdown
    assert FIRST + "/guide" in markdown and SECOND in markdown


def test_reversed_completion_preserves_source_ids_and_order(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    s2_done = threading.Event()
    synthesize = _Synthesis()

    def fetch(source: SourceURL) -> SourcePage:
        if source.url == FIRST:
            assert s2_done.wait(timeout=5.0), "S2 did not finish before S1"
            return SourcePage(FIRST + "/guide", "Parsing separates URL components.")
        page = SourcePage(source.url, "Requests retrieve resources.")
        s2_done.set()
        return page

    _configure(monkeypatch, fetch, synthesize)

    assert _run(FIRST, SECOND) == 0
    result = capsys.readouterr()
    assert len(synthesize.calls) == 1
    sent_sources = synthesize.calls[0][1]
    assert [source.source_id for source in sent_sources] == ["S1", "S2"]
    assert sent_sources[0].url == FIRST + "/guide"
    assert sent_sources[1].url == SECOND
    lines = result.err.splitlines()
    assert lines.index("Read source 2/2 (S2, docs.example).") < lines.index(
        "Read source 1/2 (S1, docs.example)."
    )
    assert "[S1] “Parsing separates URL components.”" in result.out
    assert "[S2] “Requests retrieve resources.”" in result.out


def test_partial_failure_with_first_source_failing_keeps_s2_id(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    s2_done = threading.Event()
    synthesize = _Synthesis()

    def fetch(source: SourceURL) -> SourcePage:
        if source.url == FIRST:
            assert s2_done.wait(timeout=5.0), "S2 did not finish before S1"
            raise SourceError("source request timed out.")
        page = SourcePage(source.url, "Requests retrieve resources.")
        s2_done.set()
        return page

    _configure(monkeypatch, fetch, synthesize)

    assert _run(FIRST, SECOND) == 0
    result = capsys.readouterr()
    assert len(synthesize.calls) == 1
    assert [source.source_id for source in synthesize.calls[0][1]] == ["S2"]
    assert "[S1]" not in result.out
    assert "[S2] “Requests retrieve resources.”" in result.out
    assert (
        "Skipped source 1/2 (S1, docs.example): source request timed out." in result.err
    )
    assert "Read source 2/2 (S2, docs.example)." in result.err
    assert "secret" not in result.err


def test_all_sources_fail_concurrently_makes_no_model_call(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    synthesize = _Synthesis()
    _configure(monkeypatch, _Pages(FIRST, SECOND), synthesize)

    assert _run(FIRST, SECOND) == 1
    result = capsys.readouterr()
    assert result.out == ""
    assert len(synthesize.calls) == 0
    assert "Skipped source 1/2 (S1, docs.example): HTTP 404" in result.err
    assert "Skipped source 2/2 (S2, docs.example): HTTP 404" in result.err
    assert "no usable sources" in result.err.lower()


def test_single_url_and_duplicate_url_use_same_path() -> None:
    events: list[str] = []
    pages = _Pages()
    synthesize = _Synthesis()

    run_research(
        research_request(QUESTION, [FIRST, FIRST + "#anchor"]),
        pages,
        synthesize,
        events.append,
    )
    assert pages.urls == [FIRST]
    assert events == [
        "Reading source 1/1 (S1, docs.example).",
        "Read source 1/1 (S1, docs.example).",
        "Synthesizing from 1 source(s).",
    ]
    assert [source.source_id for source in synthesize.calls[0][1]] == ["S1"]


def test_unexpected_fetch_exception_propagates_without_synthesis() -> None:
    other_done = threading.Event()
    synthesize = _Synthesis()

    def fetch(source: SourceURL) -> SourcePage:
        if source.url == FIRST:
            raise RuntimeError("unexpected failure")
        page = SourcePage(source.url, "Requests retrieve resources.")
        other_done.set()
        return page

    with pytest.raises(RuntimeError, match="unexpected failure"):
        run_research(
            research_request(QUESTION, [FIRST, SECOND]),
            fetch,
            synthesize,
            lambda message: None,
        )
    assert other_done.is_set()
    assert len(synthesize.calls) == 0
