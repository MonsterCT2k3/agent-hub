# Data model: Parallel source reading

Extends [004 data model](../004-research-from-sources/data-model.md) with
explicit concurrency and ordering invariants. Existing entities (`ResearchRequest`,
`ResearchSource`, `Citation`, `Finding`, `Report`) keep their current shapes.

| Entity | Data and invariants |
| --- | --- |
| Research request | Nonblank trimmed question (1–2,000 chars) and 1–3 valid public HTTP(S) URLs. Fragments are removed during deduplication; original first-seen order is preserved. |
| Source slot | Pre-assigned before fetching: `index` (`1..N`), `source_id` (`S1..SN`), and `SourceURL`. Immutable across the entire run regardless of fetch completion order. |
| Source read outcome | Produced per source slot once its future finishes. Either a `ResearchSource(source_id, final_url, text)` on success, or a `SourceError` reason on failure. Each `source_id` corresponds to at most one successful read. |
| Research run | Owns submission of all slots (max 3 concurrent), collection until every slot reaches a terminal outcome, at most one `synthesize` call with successful sources in ascending slot order, and local citation verification prior to rendering. |

## State transitions

```text
Request validated
  └─ For each deduplicated slot (S1..SN, N <= 3):
       Pending ──(submit)──► Reading ──(fetch succeeds)──► Read (ResearchSource)
                               └──────(SourceError)─────► Skipped (reason)
  └─ Barrier: all N slots are terminal (Read or Skipped)
       ├─ 0 Read slots ───────────────────────────────► Error (no model call, empty stdout)
       └─ >= 1 Read slots ──► Synthesizing (1 call, sorted by slot index)
                               ├─ invalid / insufficient / bad citation ► Error (empty stdout)
                               └─ valid & verified ─────────────────────► Rendered Markdown (exit 0)
```

## Invariants

- **Concurrency bound**: At most `min(3, N)` reads execute simultaneously.
- **No early synthesis**: `synthesize` is never invoked while any slot is in
  `Pending` or `Reading`.
- **Stable provenance**: A slot's `source_id` is fixed by its deduplicated input
  position, never by completion order.
- **Canonical synthesis order**: Sources passed to `synthesize` are ordered by
  slot index (`S1` before `S2` before `S3`), omitting `Skipped` slots.
- **Safe diagnostics**: Progress and skip messages contain only slot index,
  `source_id`, URL authority (no query string), and sanitized `SourceError` text.
