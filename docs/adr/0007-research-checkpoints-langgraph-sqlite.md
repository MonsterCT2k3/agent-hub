# ADR 0007 — Use LangGraph and SqliteSaver for research checkpoints

## Status

Approved and implemented for `006-research-checkpoints`.

## Context

The parallel research workflow (`005-parallel-research`) collects up to three
public URLs concurrently and synthesizes one verified report in memory. The
next Phase 2 milestone in the [roadmap](../roadmap.md) requires observable
checkpointing and interrupt/resume across CLI invocations so users can review
fetched sources before spending a model call and retry synthesis failures
without re-fetching URLs.

## Decision

Adopt `langgraph` (`StateGraph`, `interrupt`, `Command`) and
`langgraph-checkpoint-sqlite` (`SqliteSaver`) for local checkpointed research
runs, while keeping normal (non-paused) `agenthub research` invocations on the
existing stateless in-memory path.

Model the checkpointed workflow as three separated nodes:

1. `fetch_sources` — performs bounded parallel fetches via the shared helper in
   `src/agenthub/research.py`. If zero sources are usable, delete the thread
   state so no empty pending checkpoint remains.
2. `review_sources` — side-effect-free node calling `interrupt(summary)` so
   LangGraph's resume re-execution rule never repeats external reads.
3. `synthesize` — runs one synthesis request and exact-quote verification,
   recording `synthesis_failed` on `ResearchError` (retryable without
   re-fetching) or `completed` on success.

Store checkpoints in `$XDG_STATE_HOME/agenthub/checkpoints/checkpoints.sqlite`
(fallback `~/.local/state/agenthub/checkpoints/checkpoints.sqlite`) with
`0700` directory and `0600` file permissions, strict `run_id` validation
(`^run-[0-9a-f]{12}$`), primitive state values only (`pickle_fallback=False`),
and no API keys, cookies, or raw HTML bodies.

## Alternatives considered

- **Stdlib atomic JSON checkpoint files**: Zero new dependencies and simple
  strict typing, but defers LangGraph adoption again and does not exercise the
  Phase 2 framework primitives (`StateGraph`, `interrupt`, `Command(resume=...)`,
  `SqliteSaver`).

## Consequences and trade-offs

- Adds `langgraph`, `langgraph-checkpoint-sqlite`, and their transitive
  dependencies to `pyproject.toml` and `uv.lock`.
- Satisfies the Phase 2 orchestration milestone cleanly while reusing existing
  source-reading, synthesis, citation verification, and Markdown rendering code
  without duplicating logic.
- Introduces a concrete framework boundary isolated in
  `src/agenthub/research_checkpoints.py`; normal runs stay zero-persistence.

## Revisit conditions

Revisit storage backend when multi-user access, remote execution, or concurrent
multi-process writers require PostgreSQL or another approved server database
(Phases 4–5).
