# Quickstart validation: Parallel source reading

## Prerequisites

- Linux-compatible environment with Python 3.12 and `uv`.
- Locked dependencies installed: `uv sync --locked`.
- No API key is required for the offline suite.

## Offline validation scenarios

Run the default quality checks after implementation:

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked pytest
```

Expected offline coverage in `tests/integration/test_research.py` (mapped to
[spec.md](spec.md) and [contracts/cli.md](contracts/cli.md)):

| Scenario | Spec requirement | Expected outcome |
| --- | --- | --- |
| Source 1 blocked on `threading.Event`, Source 2 finishes fast | FR-001, FR-002, SC-001 | `stderr` logs start of `S1` and `S2`, then `Read source ... (S2, ...)` while `S1` is still blocked; `synthesize` call count stays `0` until `S1` is released; final report includes both verified sources. |
| Source 1 fails (`SourceError`), Source 2 succeeds; reversed completion order | FR-002, FR-003, SC-002, SC-003 | `stderr` logs skip for `S1` and read for `S2`; `synthesize` runs once with only `S2`; report cites `S2` (never `S1`). |
| Source 2 finishes before Source 1 (both succeed) | FR-002, SC-003 | `S1` still maps to the first input URL and `S2` to the second; `synthesize` receives `(S1, S2)` in input order. |
| Single valid URL | Edge case, FR-001 | Goes through the same path and produces one verified report. |
| Duplicate URL (differing only by `#fragment`) | Edge case, FR-001 | Deduplicated before submission; fetched once under `S1`. |
| All sources fail | FR-003, SC-003 | Exit `1`, `stdout` empty, `stderr` reports skipped sources and no usable sources, `synthesize` called `0` times. |
| Unknown `source_id` or unverified quote | FR-004, SC-003 | Exit `1`, `stdout` empty, citation error on `stderr`, no report. |

## Optional live smoke check

With `GROQ_API_KEY` set in `.env`:

```bash
uv run --locked --env-file .env agenthub research \
  "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html
```

Verify that both `Reading source ...` lines appear on `stderr` before either
`Read source ...` line, `Synthesizing from 2 source(s).` appears only after both
sources finish, and `stdout` contains only the Markdown report.
