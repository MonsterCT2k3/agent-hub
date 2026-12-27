# Validation quickstart

## Offline acceptance

Run `uv run --locked --offline pytest`. The acceptance
suite uses predetermined page responses and model results without a Groq key.

| Scenario | Expected result |
| --- | --- |
| Two usable sources | Exit 0. Exactly one Markdown report. The cited URLs and literal quotations match the fetched text. |
| One source fails | Exit 0 when the remaining text supports a report. A diagnostic identifies the skipped source. |
| All sources fail | Exit 1. No report and no provider request. |
| Usable pages contain insufficient evidence or the model fails | Exit 1 and empty stdout. |
| Model returns an unknown source or changes the quotation | Exit 1 and empty stdout. |
| Destination fails the public-address policy, including after a redirect | No connection to that destination. |
| Blank question, malformed URL or four source options | Exit 2 before fetching. |

Run the [quality checks](../../README.md#quality-checks) as part of verification.

## Live smoke test

With the existing `GROQ_API_KEY` configured, run:

```bash
uv run --locked agenthub research "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html
```

Open a cited URL and find the quoted passage. To exercise partial failure,
replace one URL with a missing page and ask a question the remaining page can
answer. Check that its citation appears in the report and the skipped source
appears on stderr.
