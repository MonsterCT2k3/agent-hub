# Implementation plan: Research checkpointing and interrupt/resume

**Status** — Approved and implemented (Option B: LangGraph + `SqliteSaver`)  
**Specification** — [Research checkpointing and interrupt/resume](spec.md)

## Summary

Extend `agenthub research` with `--pause` and `--resume RUN_ID`. When `--pause`
is supplied, the workflow reads up to three URLs in parallel (reusing the
existing `ThreadPoolExecutor` fan-out), saves a local checkpoint with a
validated `run_id`, prints a source review summary to `stdout`, and stops with
zero model calls. When `--resume RUN_ID` is supplied, the workflow reloads the
saved sources without re-fetching any URL, runs synthesis at most once,
verifies exact quotations, and outputs the Markdown report. A failed synthesis
leaves the checkpoint retryable in `synthesis_failed`. Normal runs without
`--pause` or `--resume` keep their exact current behavior.

**Recommended orchestration & persistence choice (requires owner approval)** —
Adopt **LangGraph** with **`langgraph-checkpoint-sqlite` (`SqliteSaver`)** to
implement the Phase 2 orchestration milestone from
[roadmap.md](../../docs/roadmap.md) and [ADR 0004](../../docs/adr/0004-progressive-framework-adoption.md).
This models the workflow as an explicit graph (`fetch_sources` →
`review_sources` using `interrupt()` → `synthesize_and_verify`), demonstrating
real checkpointing and `Command(resume=...)` across process restarts. The
zero-dependency alternative (stdlib atomic JSON files) is documented in
[research.md](research.md) if the owner prefers to defer LangGraph further.

## Technical context

- **Language / Runtime**: Python 3.12 (`src/` layout, `uv`).
- **Proposed new dependencies (if Option B approved)**:
  - `langgraph` (core `StateGraph`, `interrupt`, `Command`)
  - `langgraph-checkpoint-sqlite` (`SqliteSaver`)
  - Exact compatible versions verified and locked in `pyproject.toml` and `uv.lock`
    during setup (prior to implementation).
- **Existing modules reused unchanged**:
  - `src/agenthub/research_sources.py` (SSRF policy, redirect pinning, TLS, limits)
  - `src/agenthub/groq_research.py` (strict JSON schema synthesis, single call)
  - `verify_report` and `render_report` in `src/agenthub/research.py`
- **New/updated modules**:
  - `src/agenthub/research_checkpoints.py` (new): checkpoint store path
    resolution (`$XDG_STATE_HOME/agenthub/checkpoints` with `0700` dir / `0600`
    file permissions), strict `run_id` validation (`^run-[0-9a-f]{12}$`),
    lifecycle status checks, and LangGraph `StateGraph` + `SqliteSaver` wrapper
    (or stdlib JSON store if Option A is chosen).
  - `src/agenthub/research.py`: extract reusable parallel fetch helper
    (`fetch_sources_parallel`) so both normal runs and graph nodes share one
    implementation.
  - `src/agenthub/cli.py`: add `--pause` and `--resume RUN_ID` flags to
    `agenthub research`, enforcing mutual exclusivity and clean exit codes.
- **State lifecycle**:
  - `awaiting_approval` → created only when `--pause` finishes reading with
    `>= 1` usable source; zero model calls performed.
  - `synthesis_failed` → synthesis error, insufficient evidence, or citation
    failure; retryable via `--resume RUN_ID` without re-fetching.
  - `completed` → verified report produced; subsequent `--resume RUN_ID` fails
    with exit `1`, empty `stdout`, and zero model calls.
- **Security boundary**:
  - Checkpoints live outside the repository by default
    (`$XDG_STATE_HOME/agenthub/checkpoints`, fallback
    `~/.local/state/agenthub/checkpoints`).
  - No `GROQ_API_KEY`, cookies, request headers, or raw HTML bodies are stored.
  - `run_id` is strictly validated against `^run-[0-9a-f]{12}$` before any
    filesystem lookup or SQLite query (prevents path traversal).
  - Resumed source text remains untrusted data and passes through the same
    `verify_report` exact-quote check and Markdown escaping.

## Constitution check

| Principle | Design check |
| --- | --- |
| Use-case-driven scope | Solves real source inspection before spending a model call and retry after synthesis failure without re-fetching URLs. |
| Modular design | Storage and graph orchestration live in `src/agenthub/research_checkpoints.py`. `research_sources.py` and `groq_research.py` remain independent and unchanged. |
| Testable contracts | All scenarios (pause, resume with fetch trap, retry after failure, completed rejection, corrupt/missing/traversal IDs, normal run regression) run offline with `tmp_path` and fake fetch/synthesis functions. |
| Security and reliability | Strict `run_id` validation, local-only `0600`/`0700` permissions, no secrets persisted, untrusted source text re-verified at resume time, and no empty checkpoint saved when all sources fail. |
| Observable evolution | Reuses approved Phase 2 technology (`LangGraph`) from the stack doc; pins exact versions in `uv.lock`; prints clear lifecycle status and next resume command. |

**Owner decisions required before implementation:**
1. **Persistence & orchestration choice:** Approve **Option B — LangGraph + `SqliteSaver`** (adds two Phase 2 dependencies, fulfills roadmap milestone) or select **Option A — stdlib atomic JSON files** (zero new dependencies).
2. **CLI shape:** Approve `agenthub research --pause` and `agenthub research --resume RUN_ID` (keeping all research flags under one subcommand; mutually exclusive).
3. **Storage location:** Approve default `$XDG_STATE_HOME/agenthub/checkpoints` (fallback `~/.local/state/agenthub/checkpoints`, outside the repo).

## Phase 0 & Phase 1 artifacts

- [research.md](research.md) — LangGraph + `SqliteSaver` vs stdlib JSON trade-offs, `interrupt()` re-execution trap mitigation, and security design.
- [data-model.md](data-model.md) — Checkpoint schema, source records, lifecycle transitions, and invariants.
- [contracts/cli.md](contracts/cli.md) — `--pause` / `--resume` syntax, mutually exclusive rules, exit codes, and `stdout`/`stderr` formats.
- [quickstart.md](quickstart.md) — Offline and optional live validation matrix.

## Post-design constitution re-check

No violations. Every security invariant from 004 and 005 is preserved across
pause and resume boundaries. Dependencies are strictly gated on owner approval.
