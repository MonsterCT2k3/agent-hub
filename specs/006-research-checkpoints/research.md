# Research decisions: Checkpointing and interrupt/resume

## Orchestration & checkpoint storage

**Option B — Recommended: LangGraph (`StateGraph`, `interrupt`, `Command(resume=...)`) + `langgraph-checkpoint-sqlite` (`SqliteSaver`).**

- **Rationale**:
  - Directly fulfills the Phase 2 milestone in [roadmap.md](../../docs/roadmap.md)
    and [ADR 0004](../../docs/adr/0004-progressive-framework-adoption.md).
  - Demonstrates authentic cross-process `interrupt()` and `Command(resume=...)`
    keyed by `thread_id` (= `run_id`) backed by a real SQLite checkpointer.
  - Keeps existing pure functions (`fetch_source`, `synthesize_research`,
    `verify_report`, `render_report`) untouched by wrapping them in three small
    graph nodes.
- **Critical LangGraph behavior to handle cleanly**:
  - When `Command(resume=...)` resumes a node containing `interrupt()`, LangGraph
    re-executes that node from its **first line**. Therefore, the graph MUST
    separate side effects into distinct nodes:
    1. `fetch_sources` — performs parallel reads and writes `sources` and
       `skipped` into state. Ends early if zero usable sources (no checkpoint
       left in `awaiting_approval`).
    2. `review_sources` — pure node with zero external side effects. Calls
       `interrupt(summary)` when `pause=True`.
    3. `synthesize` — calls `synthesize_research` once and runs
       `verify_report`. On `ResearchError` (provider error, insufficient
       evidence, invalid citation), records `status="synthesis_failed"` and
       `last_error` in state and stops — without re-entering `fetch_sources`.
  - When retrying from `synthesis_failed`, route directly into `synthesize`
    using the persisted `sources` state rather than re-running `fetch_sources`.
  - Use a dedicated SQLite connection per invocation (closing cleanly after the
    CLI finishes) with `0600` file permissions and `0700` parent directory.
  - Verify Python 3.12 compatibility and strict Pyright behavior (keeping any
    framework typing shims isolated inside `research_checkpoints.py`).

**Option A — Alternative: Stdlib atomic JSON checkpoint files.**

- **Trade-off**: Zero new runtime dependencies, ~80 lines of plain Python
  (`tempfile` + `os.replace`, `json`, `pathlib`), trivially readable and typed
  under Pyright strict mode. However, it defers LangGraph adoption again and
  does not demonstrate the framework's `interrupt()`/`Command(resume=...)`
  semantics planned for Phase 2.

## `run_id` format and path/state safety

**Decision.** Generate `run_id` as `f"run-{secrets.token_hex(6)}"` (12 lowercase
hex chars, matching `^run-[0-9a-f]{12}$`). Validate any user-supplied
`--resume RUN_ID` against this exact regex before touching SQLite or the
filesystem.

**Rationale.** Eliminates path traversal (`../`), shell metacharacters, empty
strings, and accidental wildcard matching (FR-006).

## Default storage location

**Decision.** Store checkpoints under `$XDG_STATE_HOME/agenthub/checkpoints`
(fallback `~/.local/state/agenthub/checkpoints`). Create the directory with mode
`0o700` and ensure the checkpoint DB/file has mode `0o600`. Inject the store
path explicitly in tests using pytest's `tmp_path`.

**Rationale.** Keeps runtime data out of the git working tree, respects Linux
XDG conventions, and prevents other local users from reading saved content.

## Corruption and missing-checkpoint handling

**Decision.**
- Missing `run_id` in the store → safe error message, exit `1`, empty `stdout`,
  zero model calls.
- Corrupt SQLite file, unreadable schema, or missing required state fields
  (`question`, `sources`, `status`) → catch storage/deserialization errors,
  report safe diagnostic, exit `1`, empty `stdout`, zero model calls.
- Unknown or `completed` status → reject resume with exit `1`, empty `stdout`,
  zero model calls.

## No secrets in checkpoints

**Decision.** Persist only `run_id`, `status`, `question`, `sources` (slot
index, `source_id`, final validated URL, extracted text, char count, or skipped
authority + reason), `last_error` (sanitized `ResearchError` text), and UTC
timestamps (`created_at`, `updated_at`). Never persist `GROQ_API_KEY`, request
headers, cookies, or raw HTML bodies.

## Normal run backwards compatibility

**Decision.** When neither `--pause` nor `--resume` is passed, `agenthub research`
continues running directly through `run_research` without writing any local
checkpoint file (FR-004). This keeps routine runs stateless and avoids leaving
unrequested data on disk.
