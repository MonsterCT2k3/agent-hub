# Research CLI contract (parallel source reading)

Extends [004 CLI contract](../004-research-from-sources/contracts/cli.md).
The command syntax, arguments, URL policy, Markdown structure, and exit codes
are unchanged.

```text
agenthub research QUESTION --source URL [--source URL] [--source URL]
```

## Exit codes and streams

| Exit code | stdout | stderr |
| --- | --- | --- |
| 0 | One Markdown report (`Answer`, `Findings`, `Sources`) | Start and completion line per source, plus synthesis start line |
| 1 | Empty | Source progress/skip lines as applicable, plus final failure diagnostic |
| 2 | Empty | Usage or input syntax error (no fetches started) |

## `stderr` progress format

All lines are written on the main thread. Query strings, credentials, and
response bodies are never logged.

| Event | Format | Order |
| --- | --- | --- |
| Source read started | `Reading source {i}/{n} ({source_id}, {authority}).` | Input order (`1..n`), emitted before waiting on completion |
| Source read succeeded | `Read source {i}/{n} ({source_id}, {authority}).` | Completion order (as each future finishes) |
| Source read failed | `Skipped source {i}/{n} ({source_id}, {authority}): {reason}` | Completion order (as each future finishes) |
| Synthesis started | `Synthesizing from {k} source(s).` | Emitted once, only after all `n` sources finish and `k >= 1` |

`{source_id}` is `S1`, `S2`, or `S3` based strictly on the deduplicated input
order, matching the `[S1]`/`[S2]`/`[S3]` labels rendered in the Markdown report.

## Preserved guarantees

- Duplicate URLs (after fragment removal) are read once under a single slot.
- Up to three unique URLs may be fetched concurrently.
- Zero usable sources exits `1`, leaves `stdout` empty, and makes zero model calls.
- Invalid citations, unknown source IDs, insufficient evidence, or provider errors
  exit `1`, leave `stdout` empty, and emit no report.
