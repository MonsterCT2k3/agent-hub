# Tasks: Research checkpointing and interrupt/resume

**Input**: Design documents from `specs/006-research-checkpoints/`
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/cli.md`, `quickstart.md`

## Phase 1: Setup

- [X] T001 Add `langgraph` and `langgraph-checkpoint-sqlite` to `pyproject.toml` and lock versions in `uv.lock`; inspect `SqliteSaver`, `JsonPlusSerializer`, `interrupt`, and `Command` compatibility on Python 3.12.
- [X] T002 Record the approved framework and persistence decision in `docs/adr/0007-research-checkpoints-langgraph-sqlite.md`.

## Phase 2: Foundational

- [X] T003 Extract `SourceSlotResult` and `fetch_sources_parallel` in `src/agenthub/research.py` so both stateless `run_research` and the checkpointed LangGraph workflow reuse one parallel fetch implementation without behavior drift.

## Phase 3: User Story 1 — Pause after parallel reads (Priority: P1) 🎯 MVP

**Goal**: Read 1–3 URLs in parallel, save a checkpoint keyed by validated `run_id`, emit the source review summary on `stdout`, and stop with zero model calls (and without requiring `GROQ_API_KEY`).

**Independent Test**: Run `pause_research` / `agenthub research ... --pause` with 2 fake sources (1 read, 1 skipped); verify `stdout` contains `Run ID`, `Status: awaiting_approval`, both source summaries, and `Resume:` command, while synthesis calls stay `0`. Verify all-failed saves no checkpoint.

- [X] T004 [US1] Implement `validate_run_id`, `default_checkpoint_dir`, `CheckpointSummary`, `format_pause_summary`, secure `0700`/`0600` SQLite opening, LangGraph `StateGraph` (`fetch_sources` → `review_sources` with `interrupt()` → `synthesize`), and `pause_research` in `src/agenthub/research_checkpoints.py`. Apply [data-model.md](data-model.md) for `Run ID`, `Checkpoint`, and `Source record`.
- [X] T005 [US1] Add offline tests for `--pause` (mixed read/skipped, all-failed leaves no checkpoint, no `GROQ_API_KEY` required, no secrets persisted, file/dir permissions) in `tests/integration/test_research_checkpoints.py`.

## Phase 4: User Story 2 — Resume without re-fetching & retry on error (Priority: P2)

**Goal**: Resume from `awaiting_approval` or `synthesis_failed` using `RUN_ID`, perform zero URL fetches, keep `S1`–`S3` ordering, synthesize at most once, verify citations, transition to `completed` on success or `synthesis_failed` on `ResearchError`.

**Independent Test**: Pause a run with 1 read and 1 skipped source, then resume with a fetch trap raising `AssertionError`; test both direct success and failure-then-retry.

- [X] T006 [US2] Implement `resume_research` in `src/agenthub/research_checkpoints.py` handling `awaiting_approval` (`Command(resume="approve")`) and `synthesis_failed` (`update_state(..., as_node="review_sources")` + `invoke(None, config)`), preserving `Resume request` invariants from [data-model.md](data-model.md).
- [X] T007 [US2] Add offline tests for resume with fetch trap, reversed-completion ID preservation across pause/resume, failure-then-retry without re-fetching, citation failure keeping `synthesis_failed`, and untrusted Markdown escaping in `tests/integration/test_research_checkpoints.py`.

## Phase 5: User Story 3 — Reject invalid/corrupt/completed runs & CLI wiring (Priority: P3)

**Goal**: Wire `--pause` and `--resume RUN_ID` into `src/agenthub/cli.py` matching [contracts/cli.md](contracts/cli.md), rejecting invalid combinations (exit `2`), malformed `RUN_ID` (exit `2`), and missing/corrupt/`completed` checkpoints (exit `1`) with empty `stdout` and `0` model calls.

**Independent Test**: Exercise CLI flags, mutual exclusivity, malformed/traversal IDs, missing ID, corrupt DB bytes, missing schema fields, and resuming a `completed` run.

- [X] T008 [US3] Update `research` subparser and handlers in `src/agenthub/cli.py` for `--pause` and `--resume RUN_ID`, preserving normal stateless runs.
- [X] T009 [US3] Add CLI contract tests and rejection tests (malformed/traversal IDs, missing ID, corrupt SQLite, incomplete checkpoint state, completed replay, mutual exclusivity) in `tests/integration/test_research_checkpoints.py` and `tests/unit/test_cli.py`.

## Phase 6: Documentation and Verification

- [X] T010 [P] Update `README.md`, `docs/architecture/overview.md`, `docs/roadmap.md`, `docs/technology-stack.md`, `docs/project-progress.md`, and `docs/learning/research-from-sources.md` (and `docs/learning/knowledge-map.md` if appropriate).
- [X] T011 Run `ruff format --check .`, `ruff check .`, `pyright`, and `pytest` from `README.md`, record actual outcomes in this file, and update `spec.md`/`plan.md` statuses.

## Verification record

- Installed locked dependencies: `langgraph 1.3.6`, `langgraph-checkpoint 4.4.2`,
  `langgraph-checkpoint-sqlite 3.2.0`, `langchain-core 1.9.6`. Verified the
  optional `comparison` dependency group imports cleanly offline.
- `uv run --locked ruff format --check .` — 91 files already formatted.
- `uv run --locked ruff check .` — All checks passed.
- `uv run --locked pyright` — 0 errors, 0 warnings, 0 informations (narrow
  `# pyright: ignore` comments isolated to `langgraph.graph` untyped stubs in
  `src/agenthub/research_checkpoints.py`).
- `uv run --locked pytest -q` — 108 passed in 1.40s (15 new tests covering
  pause, resume with fetch trap, reversed completion IDs, retry after rate
  limit and bad citation, all-failed leaves no checkpoint, normal stateless
  regression, invalid CLI flags/run IDs, missing/corrupt/incomplete SQLite DB,
  completed replay rejection, and missing API key on resume).
- Installed CLI smoke check (`agenthub research --help`) displayed `--pause`
  and `--resume RUN_ID`. The owner confirmed a live `--pause` run producing
  `run-90c3e8288bbe` (two 8,000-char sources read concurrently without
  calling Groq) and rejection of the placeholder `run-XXXXXXXXXXXX`. Live
  `--resume run-90c3e8288bbe` with Groq remains pending owner execution.

## Dependencies & Execution Order

- T001–T002 completed before code changes.
- T003 precedes T004.
- T004–T007 build sequentially on `src/agenthub/research_checkpoints.py` and `tests/integration/test_research_checkpoints.py`.
- T008–T009 follow T006.
- T010 and T011 run after T009 passes.
