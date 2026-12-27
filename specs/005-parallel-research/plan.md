# Implementation plan: Parallel source reading for research

**Status** — Approved and implemented  
**Specification** — [Parallel source reading](spec.md)

## Summary

Extend `agenthub research` so it fetches all unique supplied public URLs
concurrently (up to three in flight), emits start and completion status per
source on `stderr` with deterministic run-local IDs (`S1`–`S3`), and calls the
Groq synthesis model at most once after every source finishes. Keep the source
security policy, citation verification, Markdown output format, and CLI exit
codes unchanged from [004-research-from-sources](../004-research-from-sources/plan.md).

**Scope decision** — Implement this slice with the Python standard library
(`concurrent.futures.ThreadPoolExecutor`) rather than introducing LangGraph
now. This follows [ADR 0004](../../docs/adr/0004-progressive-framework-adoption.md):
the bounded fan-out of up to three blocking reads needs no graph state store or
interrupt runtime yet. LangGraph remains planned for the subsequent Phase 2
slice covering checkpointing and interrupt/resume.

## Technical context

- **Language / Runtime**: Python 3.12 (`src/` layout, `uv`, no new dependencies).
- **Primary change surface**: `src/agenthub/research.py` (`run_research`).
  `src/agenthub/cli.py`, `src/agenthub/research_sources.py`, and
  `src/agenthub/groq_research.py` require no contract changes.
- **Concurrency model**: `ThreadPoolExecutor(max_workers=len(request.urls))`
  (bounded to 1–3 workers because `research_request` enforces `1 <= len(urls) <= MAX_SOURCES`).
  Wait for all futures via `concurrent.futures.as_completed`, and close the
  executor via its context manager before synthesis or returning on error.
- **Thread safety**: `fetch_source` creates its own socket, TLS context, HTTP
  response reader, HTML parser, and monotonic deadline per call with no shared
  mutable global state. All `report_progress` calls, result dictionary writes,
  and synthesis calls happen strictly on the main thread.
- **Determinism**: Assign `source_id = f"S{index}"` from the deduplicated input
  order before submitting futures. Build the sequence passed to `synthesize` in
  ascending input-order (`S1`, `S2`, `S3`, skipping failed reads), independent
  of completion order.
- **Existing limits preserved**: 1–3 URLs, 2,000-char question, 3 redirects,
  1 MiB body, 8,000 extracted chars, and 20s network I/O deadline per source.
  Existing Groq timeout and `max_retries=0` remain unchanged.

## Constitution check

| Principle | Design check |
| --- | --- |
| Use-case-driven scope | Directly solves slow-source blocking and per-source progress visibility with no speculative abstractions or extra dependencies. |
| Modular design | Changes are isolated to the research workflow (`src/agenthub/research.py`). CLI, source reader, and Groq adapter keep their existing boundaries and signatures. |
| Testable contracts | Offline tests synchronize parallel fetches with `threading.Event` (no sleep-based timing assertions) and test reversed completion order, partial failure, all-failed, and invalid citations. |
| Security and reliability | Existing SSRF, redirect, TLS, timeout, and size limits run identically per worker. No query strings, bodies, or credentials appear in `stderr`. Main-thread reporting prevents interleaved or unsynchronized callback calls. |
| Observable evolution | `stderr` reports start and completion (success or skip reason) with stable `S1`–`S3` labels. `stdout` stays Markdown-only on success and empty on failure. No new dependencies added. |

**Gate evaluation** — No constitution violations. Owner review is requested on
the two key design choices before implementation: (1) keeping stdlib
`ThreadPoolExecutor` for this slice instead of pulling in LangGraph yet, and
(2) the `stderr` progress format including `S1`–`S3` IDs documented in
[contracts/cli.md](contracts/cli.md).

## Phase 0 & Phase 1 artifacts

- [research.md](research.md) — Decisions, rationale, thread-safety audit, and alternatives considered.
- [data-model.md](data-model.md) — Source read state lifecycle, stable IDs, and ordering invariants.
- [contracts/cli.md](contracts/cli.md) — Updated `stderr` progress contract alongside preserved `stdout`/exit-code behavior.
- [quickstart.md](quickstart.md) — Offline and live validation scenarios.

## Post-design constitution re-check

All artifacts keep the existing module boundaries, offline testability,
security policies, and progressive dependency rule intact. Existing test
`test_report_uses_quotes_and_final_urls` in `tests/integration/test_research.py`
currently asserts `pages.urls == [FIRST, SECOND]`; under parallel execution
that assertion should be updated to check set equality (`set(pages.urls) == {FIRST, SECOND}`)
alongside dedicated barrier-based concurrency tests.

## Implementation outline (for next step: `speckit-tasks`)

1. Update `run_research` in `src/agenthub/research.py` to fan out `fetch` with
   `ThreadPoolExecutor`, emit start messages in input order, emit completion
   messages on the main thread via `as_completed`, and pass successful
   `ResearchSource` records to `synthesize` in input order.
2. Add deterministic offline concurrency tests in
   `tests/integration/test_research.py` covering SC-001 through SC-004 (fast vs.
   blocked slow source, partial failure with reversed completion order, single
   URL, duplicate URL, all-failed, invalid citation, and unexpected non-`SourceError`
   handling).
3. Update `test_report_uses_quotes_and_final_urls` order assumption on fetch
   recording, verify `ruff`, `pyright`, and `pytest` pass offline.
4. Update `docs/architecture/overview.md`, `docs/project-progress.md`,
   `docs/roadmap.md`, and `docs/learning/research-from-sources.md` to match the
   new parallel behavior after acceptance.
