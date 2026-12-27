import json
from collections.abc import Sequence

import httpx
import pytest
from openai import OpenAI

from agenthub import cli
from agenthub.groq import BASE_URL, MODEL
from agenthub.groq_research import synthesize_research
from agenthub.research import ResearchError, ResearchSource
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

    def __call__(self, source: SourceURL) -> SourcePage:
        self.urls.append(source.url)
        if source.url in self.failed:
            raise SourceError("HTTP 404")
        if source.url == FIRST:
            return SourcePage(FIRST + "/guide", "Parsing separates URL components.")
        return SourcePage(source.url, "Requests retrieve resources.")


def _configure(
    monkeypatch: pytest.MonkeyPatch, pages: _Pages, synthesize: _Synthesis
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
    assert pages.urls == [FIRST, SECOND]
    assert len(synthesize.calls) == 1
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
