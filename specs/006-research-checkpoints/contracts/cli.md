# Research CLI contract (checkpointing and interrupt/resume)

Extends [005 CLI contract](../005-parallel-research/contracts/cli.md).

```text
# 1. Normal run (unchanged, no checkpoint written)
agenthub research QUESTION --source URL [--source URL] [--source URL]

# 2. Pause after parallel reads and save checkpoint
agenthub research QUESTION --source URL [--source URL] [--source URL] --pause

# 3. Resume saved checkpoint without re-fetching URLs
agenthub research --resume RUN_ID
```

## Argument validation (exit `2`, empty `stdout`)

- `--resume` cannot be combined with `QUESTION`, `--source`, or `--pause`.
- `--resume` requires a `RUN_ID` matching `^run-[0-9a-f]{12}$`.
- Without `--resume`, `QUESTION` (1–2,000 nonblank chars) and 1–3 valid public
  HTTP(S) `--source` URLs are required.

## Exit codes and streams

| Mode | Exit | `stdout` | `stderr` |
| --- | --- | --- | --- |
| Normal (no flags) | `0` | Markdown report | Start/finish per source + synthesis line |
| Normal (failure) | `1` | Empty | Source lines + error diagnostic |
| `--pause` (saved) | `0` | Source review summary + `Run ID` + resume command | Start/finish per source + paused line |
| `--pause` (all sources failed) | `1` | Empty | Skipped lines + no usable sources (no checkpoint saved) |
| `--resume` (verified report) | `0` | Markdown report | Resumed run ID + synthesis line (0 fetch lines) |
| `--resume` (retryable error) | `1` | Empty | Resumed run ID + synthesis failure/citation error (state saved as `synthesis_failed`) |
| `--resume` (missing/corrupt/`completed`) | `1` | Empty | Safe diagnostic (0 model calls) |

## `--pause` summary format on `stdout`

```text
Run ID: run-<12 hex chars>
Status: awaiting_approval
Question: <trimmed question>
Sources:
- [S1] read (4120 chars) <final validated URL>
- [S2] skipped (<authority>): <reason>
Resume: agenthub research --resume run-<12 hex chars>
```

Note: `stdout` never dumps full source text, cookies, query strings of failed
URLs, or `GROQ_API_KEY`.
