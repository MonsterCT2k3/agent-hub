# Research decisions: Parallel source reading

## Concurrency mechanism

**Decision.** Use `concurrent.futures.ThreadPoolExecutor` from the Python 3.12
standard library with `max_workers=len(request.urls)` (1–3 workers, matching
`MAX_SOURCES = 3`). Submit every deduplicated source before waiting, and collect
results on the main thread using `concurrent.futures.as_completed`.

**Rationale.**
- `fetch_source` performs blocking DNS resolution and socket/TLS I/O with per-call
  local state. Threads overlap network wait time directly without rewriting the
  existing HTTP/HTML reader or changing its `Callable[[SourceURL], SourcePage]`
  contract.
- `ThreadPoolExecutor` requires zero new dependencies and aligns with
  [ADR 0004](../../docs/adr/0004-progressive-framework-adoption.md).
- A single `with ThreadPoolExecutor(...)` block guarantees all worker threads
  complete before `run_research` calls `synthesize` or returns/raises.

**Alternatives considered.**
- *`asyncio` + async HTTP client*: Would require replacing the verified socket
  and redirect-pinning reader in `src/agenthub/research_sources.py` (or wrapping
  it in threads anyway) and changing the synchronous `fetch` test seam, adding
  risk and complexity with no benefit for at most three reads.
- *LangGraph fan-out now*: Adds a significant framework dependency solely for a
  three-way blocking read with no checkpointing, routing, or interrupt/resume
  requirements in this spec. Deferring LangGraph to the next Phase 2 slice
  preserves clean progressive adoption.

## Thread safety and progress reporting

**Decision.** Audit confirms `src/agenthub/research_sources.py` uses only local
variables per call (socket, SSL context, HTTP response, deadline, HTML parser)
and immutable module constants (`_REDIRECTS`, regexes, IP networks). Emit all
`report_progress` messages strictly on the main thread:
- Start messages emitted in input order right after/at submission (before
  waiting on `as_completed`).
- Completion messages emitted immediately as each future resolves via
  `as_completed`.
- Synthesis message emitted once all futures finish and at least one source
  succeeded.

**Rationale.** Callers (including `sys.stderr` writes and test collectors like
`list.append`) do not need to supply their own locks. Reporting start and finish
separately from worker threads prevents interleaved messages and guarantees
deterministic ordering of mutation to the `sources` dictionary.

## Stable source IDs and synthesis ordering

**Decision.** Bind each deduplicated URL to `(index, f"S{index}", source_url)`
before submitting work. Store successful `ResearchSource` values under their
pre-assigned `source_id`, and build the tuple passed to `synthesize` by iterating
the original `1..len(request.urls)` indices, skipping failed reads.

**Rationale.** Even if `S2` completes before `S1`, `S1` keeps ID `S1` and `S2`
keeps ID `S2`, and the model receives sources in canonical input order
`[S1, S2]`. Citations remain reproducible and stable across timing variations.

## Failure semantics

**Decision.**
- Catch `SourceError` per future (either inside the worker wrapper or when
  calling `future.result()`) and emit the skipped diagnostic on the main thread.
- If a worker raises an unexpected non-`SourceError` exception, let it propagate
  after the executor exits without invoking `synthesize` (no partial synthesis
  on programming/runtime faults).
- If all futures end in `SourceError`, raise `ResearchError("No usable sources. A report could not be produced.")` with zero model calls.
- Keep `verify_report` and `render_report` unchanged.

## Deterministic offline testing

**Decision.** Use `threading.Event` barriers (with a bounded `wait(timeout=5.0)`)
in fake `fetch` implementations to prove:
1. Source 2 starts and reports finished while Source 1 is still blocked.
2. `synthesize` call count is still 0 while Source 1 is blocked.
3. Reversing completion order (`S2` finishes before `S1`) leaves `S1`/`S2`
   mappings and citations bound to the original input order.

**Rationale.** Event-driven synchronization verifies true concurrency without
`time.sleep` flakiness or sensitivity to CI machine speed (FR-005, SC-001–SC-004).
