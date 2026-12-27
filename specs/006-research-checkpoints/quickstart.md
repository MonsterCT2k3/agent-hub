# Quickstart validation: Research checkpointing and interrupt/resume

## Prerequisites

- Python 3.12 and `uv`.
- After owner approves dependencies and `uv.lock` is updated: `uv sync --locked`.
- No API key is needed for the offline test suite.

## Offline validation scenarios

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked pytest
```

Expected offline coverage (mapped to [spec.md](spec.md) and [contracts/cli.md](contracts/cli.md)):

| Scenario | Spec requirement | Expected outcome |
| --- | --- | --- |
| `--pause` with 2 sources (1 read, 1 skipped) | FR-001, SC-001 | Exit `0`, checkpoint saved with `awaiting_approval`, summary printed with `Run ID` and both sources, `0` model calls. |
| `--resume` on saved run with fetch trap raising `AssertionError` | FR-002, SC-002 | Exit `0`, `0` fetches, `1` model call with only read source keeping its original ID (`S1`/`S2`), verified Markdown report on `stdout`, status updated to `completed`. |
| `--resume` fails on model error first, then succeeds on second `--resume` | FR-003, SC-003 | First resume exits `1`, empty `stdout`, status saved as `synthesis_failed`. Second resume exits `0`, `0` fetches, verified Markdown report, status updated to `completed`. |
| `--resume` on `completed` run | FR-003, SC-004 | Exit `1`, empty `stdout`, `0` model calls. |
| `--resume` on missing ID, malformed/traversal ID, corrupt DB/file | FR-006, SC-004 | Malformed ID exits `2`; missing/corrupt exits `1`; all have empty `stdout` and `0` model calls. |
| `--pause` when all sources fail | FR-005 | Exit `1`, empty `stdout`, `0` model calls, no checkpoint persisted. |
| Normal `agenthub research` without `--pause`/`--resume` | FR-004 | Exact existing behavior, zero checkpoint files created. |
| Checkpoint content inspection | FR-007 | Saved file contains no `GROQ_API_KEY` or raw HTML cookies/headers. |

## Optional live smoke check (after implementation, with `.env`)

```bash
# Step 1: Fetch sources and pause (no Groq call yet)
uv run --locked --env-file .env agenthub research \
  "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html \
  --pause

# Step 2: Copy the printed Run ID and resume without re-fetching
uv run --locked --env-file .env agenthub research --resume run-XXXXXXXXXXXX
```

Verify Step 1 pauses before calling Groq (even without needing `GROQ_API_KEY`
if we allow `--pause` without a key!) and Step 2 outputs the Markdown report
with zero `Reading source ...` lines.
