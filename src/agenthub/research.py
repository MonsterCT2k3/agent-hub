"""Run one research request and render only verified evidence."""

import html
import json
import re
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import cast

from agenthub.research_sources import (
    SourceError,
    SourcePage,
    SourceURL,
    parse_source_url,
)

MAX_QUESTION_CHARS = 2000
MAX_SOURCES = 3


class ResearchError(Exception):
    """A research request could not produce a verified report."""


@dataclass(frozen=True)
class ResearchRequest:
    question: str
    urls: tuple[SourceURL, ...]


@dataclass(frozen=True)
class ResearchSource:
    source_id: str
    url: str
    text: str


@dataclass(frozen=True)
class SourceSlotResult:
    index: int
    source_id: str
    authority: str
    page: SourcePage | None = None
    skip_reason: str | None = None


@dataclass(frozen=True)
class Citation:
    source: ResearchSource
    quote: str


@dataclass(frozen=True)
class Finding:
    claim: str
    citations: tuple[Citation, ...]


@dataclass(frozen=True)
class Report:
    answer: str
    findings: tuple[Finding, ...]


def research_request(question: str, urls: Sequence[str]) -> ResearchRequest:
    question = question.strip()
    if not question or len(question) > MAX_QUESTION_CHARS:
        raise SourceError(f"question must contain 1–{MAX_QUESTION_CHARS:,} characters.")
    if not 1 <= len(urls) <= MAX_SOURCES:
        raise SourceError(f"provide between one and {MAX_SOURCES} --source options.")

    unique: dict[str, SourceURL] = {}
    for index, url in enumerate(urls, 1):
        try:
            source = parse_source_url(url)
        except SourceError as error:
            raise SourceError(f"invalid source {index}: {error}") from None
        unique.setdefault(source.url, source)
    return ResearchRequest(question, tuple(unique.values()))


def fetch_sources_parallel(
    request: ResearchRequest,
    fetch: Callable[[SourceURL], SourcePage],
    report_progress: Callable[[str], None],
) -> tuple[SourceSlotResult, ...]:
    """Fetch up to three unique sources concurrently and return outcomes in input order."""
    total = len(request.urls)
    slots = [(index, f"S{index}", url) for index, url in enumerate(request.urls, 1)]
    results: dict[str, SourceSlotResult] = {}
    with ThreadPoolExecutor(max_workers=total) as executor:
        futures: dict[Future[SourcePage], tuple[int, str, SourceURL]] = {}
        for index, source_id, url in slots:
            report_progress(
                f"Reading source {index}/{total} ({source_id}, {url.authority})."
            )
            futures[executor.submit(fetch, url)] = (index, source_id, url)

        for future in as_completed(futures):
            index, source_id, url = futures[future]
            try:
                page = future.result()
            except SourceError as error:
                reason = str(error)
                report_progress(
                    f"Skipped source {index}/{total} ({source_id}, {url.authority}): "
                    f"{reason}"
                )
                results[source_id] = SourceSlotResult(
                    index, source_id, url.authority, skip_reason=reason
                )
                continue
            results[source_id] = SourceSlotResult(
                index, source_id, url.authority, page=page
            )
            report_progress(
                f"Read source {index}/{total} ({source_id}, {url.authority})."
            )

    return tuple(results[source_id] for _, source_id, _ in slots)


def run_research(
    request: ResearchRequest,
    fetch: Callable[[SourceURL], SourcePage],
    synthesize: Callable[[str, Sequence[ResearchSource]], str],
    report_progress: Callable[[str], None],
) -> Report:
    """Collect sources concurrently, synthesize once, and verify the result."""
    slot_results = fetch_sources_parallel(request, fetch, report_progress)
    ordered = {
        slot.source_id: ResearchSource(slot.source_id, slot.page.url, slot.page.text)
        for slot in slot_results
        if slot.page is not None
    }
    if not ordered:
        raise ResearchError("No usable sources. A report could not be produced.")

    report_progress(f"Synthesizing from {len(ordered)} source(s).")
    return verify_report(synthesize(request.question, tuple(ordered.values())), ordered)


def _object(value: object, expected_keys: set[str], message: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != expected_keys:
        raise ResearchError(message)
    return cast(dict[str, object], value)


def _nonblank_list(value: object, message: str) -> list[object]:
    if not isinstance(value, list) or not value:
        raise ResearchError(message)
    return cast(list[object], value)


def _visible_string(value: object) -> bool:
    return isinstance(value, str) and any(
        char.isprintable() and not char.isspace() for char in value
    )


def verify_report(payload: str, sources: dict[str, ResearchSource]) -> Report:
    """Require every citation to match exact text sent for a source in this run."""
    invalid_report = "Groq returned an invalid research report."
    invalid_citation = "Research citation verification failed."
    try:
        decoded: object = json.loads(payload)
    except (ValueError, RecursionError):
        raise ResearchError(invalid_report) from None

    result = _object(decoded, {"status", "answer", "findings"}, invalid_report)
    if result["status"] == "insufficient_evidence":
        if result["answer"] != "" or result["findings"] != []:
            raise ResearchError(invalid_report)
        raise ResearchError("Insufficient evidence in the usable sources.")
    answer = result["answer"]
    if (
        result["status"] != "answered"
        or not isinstance(answer, str)
        or not _visible_string(answer)
    ):
        raise ResearchError(invalid_report)

    findings: list[Finding] = []
    for item in _nonblank_list(result["findings"], invalid_report):
        finding = _object(item, {"claim", "citations"}, invalid_report)
        claim = finding["claim"]
        if not isinstance(claim, str) or not _visible_string(claim):
            raise ResearchError(invalid_report)
        citations: list[Citation] = []
        for raw_citation in _nonblank_list(finding["citations"], invalid_citation):
            citation = _object(raw_citation, {"source_id", "quote"}, invalid_citation)
            source_id, quote = citation["source_id"], citation["quote"]
            source = sources.get(source_id) if isinstance(source_id, str) else None
            if (
                source is None
                or not isinstance(quote, str)
                or not quote.strip()
                or quote not in source.text
            ):
                raise ResearchError(invalid_citation)
            citations.append(Citation(source, quote))
        findings.append(Finding(claim, tuple(citations)))
    return Report(answer, tuple(findings))


_MARKDOWN_SYNTAX = re.compile(r"[\\`*_{}\[\]~!|]")
_BARE_LINK = re.compile(r":(?=//)|(?<=\bwww)\.|@", re.IGNORECASE)


def _render_text(value: str) -> str:
    """Keep model and source text in plain-text positions within Markdown."""
    visible = "".join(char if char.isprintable() else " " for char in value).strip()
    escaped = html.escape(visible, quote=False)
    escaped = _MARKDOWN_SYNTAX.sub(lambda match: "\\" + match[0], escaped)
    escaped = _BARE_LINK.sub(lambda match: f"&#{ord(match[0])};", escaped)
    # A paragraph cannot start a heading, list or code block based on model text.
    return re.sub(
        r"^(?:[#=+\-]|\d+(?=[.)]\s))",
        lambda match: "".join(f"&#{ord(char)};" for char in match[0]),
        escaped,
    )


def render_report(report: Report) -> str:
    lines = ["## Answer", "", _render_text(report.answer), "", "## Findings", ""]
    sources: dict[str, str] = {}
    for finding in report.findings:
        lines.append(f"- {_render_text(finding.claim)}")
        for citation in finding.citations:
            source = citation.source
            sources.setdefault(source.source_id, source.url)
            lines.append(f"  - [{source.source_id}] “{_render_text(citation.quote)}”")
    lines.extend(("", "## Sources", ""))
    for source_id, url in sources.items():
        lines.append(f"- [{source_id}](<{html.escape(url, quote=False)}>)")
    return "\n".join(lines)
