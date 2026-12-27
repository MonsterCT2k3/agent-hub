# Tasks: Parallel source reading for research

**Input**: Design documents from `specs/005-parallel-research/`
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `quickstart.md`

## Phase 1: Setup

- [X] T001 Confirm approved plan, existing module boundaries, and ignore rules (`pyproject.toml`, `.gitignore`, `src/agenthub/research_sources.py` statelessness).

## Phase 2: User Story 1 — Slow and fast source run concurrently (Priority: P1) 🎯 MVP

**Goal**: Fetch up to three unique valid URLs concurrently, emit start and completion lines on `stderr`, and defer synthesis until every source reaches a terminal outcome.

**Independent Test**: Block `S1` on a `threading.Event` while `S2` finishes immediately; verify `S2` logs completion and `synthesize` has `0` calls before `S1` is released, then both verified sources appear in the final report.

- [X] T002 [US1] Add deterministic `threading.Event` concurrency test and single/duplicate URL coverage in `tests/integration/test_research.py` (update existing fetch-order assertion in `test_report_uses_quotes_and_final_urls` to compare sets).
- [X] T003 [US1] Implement parallel fan-out using `concurrent.futures.ThreadPoolExecutor` and main-thread `as_completed` reporting in `src/agenthub/research.py`. Apply [data-model.md](data-model.md) for `Research request`, `Source slot`, `Source read outcome`, and `Research run`, and emit `stderr` lines matching [contracts/cli.md](contracts/cli.md).

## Phase 3: User Story 2 — Partial failure and stable IDs under reversed completion (Priority: P2)

**Goal**: Preserve deterministic `S1`–`S3` IDs and canonical input ordering to `synthesize` even when sources finish out of order or one fails, and guarantee safe failure exits when all fail or unexpected exceptions occur.

**Independent Test**: Complete `S2` before `S1` (both succeeding, and with `S1` raising `SourceError`); verify IDs stay bound to input positions, `synthesize` receives successful sources in input order, and unexpected non-`SourceError` raises without calling `synthesize`.

- [X] T004 [US2] Add reversed-completion ordering, partial-failure with `S1` failing, all-failed, and unexpected exception tests in `tests/integration/test_research.py`.
- [X] T005 [US2] Verify all-failed, invalid-citation, and non-`SourceError` propagation behavior in `src/agenthub/research.py` and `tests/integration/test_research.py`.

## Phase 4: Verification and Documentation

- [X] T006 [P] Update `docs/architecture/overview.md`, `docs/roadmap.md`, `docs/project-progress.md`, and `docs/learning/research-from-sources.md` to reflect parallel source reading and `stderr` progress lines.
- [X] T007 [P] Update `README.md` research section and `docs/learning/knowledge-map.md` if needed for consistency with the implemented slice.
- [X] T008 Run `ruff format --check .`, `ruff check .`, `pyright`, and `pytest` from `README.md`, then record actual verification results in this file and mark `spec.md`/`plan.md` statuses complete.

## Dependencies & Execution Order

- T001 precedes T002–T003.
- T002 precedes T003 (confirm new concurrency test fails before implementing `run_research`).
- T004–T005 build on T003 in the same files and run sequentially.
- T006 and T007 can run in parallel once T005 passes.
- T008 runs last.

## Suggested MVP scope

Complete Phase 1 and Phase 2 (T001–T003) for the core concurrent reading and main-thread progress contract, then complete US2 (T004–T005) and polish/verification (T006–T008).

## Verification record

- TDD red step confirmed 7 new/updated tests failed against sequential `run_research` (12 passed, 7 failed in `tests/integration/test_research.py`).
- After implementing parallel fan-out in `src/agenthub/research.py` and fixing strict typing on test helper `_configure`:
  - `uv run --locked ruff format --check .` — 80 files already formatted.
  - `uv run --locked ruff check .` — All checks passed.
  - `uv run --locked pyright` — 0 errors, 0 warnings, 0 informations.
  - `uv run --locked pytest -q` — 93 passed in 1.03s (6 new tests covering SC-001 through SC-004, single/duplicate URL, all-failed, and unexpected exception propagation).
- The owner confirmed a successful live run of the updated `agenthub research` command.
