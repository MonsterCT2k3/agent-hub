# Data model: Research checkpoints

Extends [005 data model](../005-parallel-research/data-model.md) with persistent
checkpoint state for pause, resume, and retry.

| Entity | Fields and invariants |
| --- | --- |
| Run ID | String matching `^run-[0-9a-f]{12}$`. Validated before any store lookup or write. Used as the graph `thread_id`. |
| Checkpoint | `run_id`, `question` (1–2,000 chars), `status` (`awaiting_approval`, `synthesis_failed`, `completed`), `slots` (tuple of `SourceRecord` in input order `S1`–`S3`), `last_error` (`str | None`, sanitized), `created_at`, `updated_at` (ISO-8601 UTC). Contains no secrets, cookies, or raw HTML. |
| Source record | `index` (`1..3`), `source_id` (`S1`–`S3`), `outcome` (`read` or `skipped`), `authority` (hostname/port without query string), `final_url` (present iff `read`), `char_count` (`int`, `0` when skipped, `len(text)` when read), `text` (present iff `read`, capped at 8,000 chars), `skip_reason` (present iff `skipped`). |
| Resume request | Contains only a validated `run_id`. Must not carry replacement `question` or `--source` arguments. |

## Lifecycle transitions

```text
agenthub research ... --pause
  ├─ All sources fail ────────────────────► Error (exit 1, no checkpoint saved, 0 model calls)
  └─ >= 1 source read ──► awaiting_approval (checkpoint saved, 0 model calls, summary printed)

agenthub research --resume RUN_ID
  ├─ Malformed RUN_ID ────────────────────► Usage error (exit 2, 0 model calls)
  ├─ Missing / corrupt checkpoint ────────► Error (exit 1, 0 model calls)
  ├─ status == completed ─────────────────► Error (exit 1, 0 model calls)
  └─ status in {awaiting_approval, synthesis_failed}
       ├─ 0 URL fetches performed
       ├─ Synthesize (1 call) + verify_report
       ├─ ResearchError / bad citation / insufficient_evidence
       │    └──► synthesis_failed (checkpoint updated with sanitized last_error, exit 1, empty stdout)
       └─ Verified Report
            └──► completed (checkpoint updated, exit 0, Markdown on stdout)
```

## Invariants

- **No fetch on resume**: Transitioning from `awaiting_approval` or
  `synthesis_failed` never invokes `fetch_source`.
- **Single synthesis per resume**: Each `--resume` invocation calls
  `synthesize_research` at most once with `read` sources ordered by slot index
  (`S1` before `S2` before `S3`).
- **No replay of completed runs**: A `completed` checkpoint cannot transition
  back or trigger another model call.
- **No empty pending checkpoint**: If every source fails during `--pause`, no
  checkpoint record is created.
- **Untrusted reload**: Restored `text` values go through the same exact-quote
  verification and Markdown escaping as an in-memory run.
