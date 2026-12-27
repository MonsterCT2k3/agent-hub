# Quickstart — Validate the single-agent CLI

Use the CLI contract and the local quality tooling to verify this feature.

## Offline acceptance

```bash
uv sync --locked
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked --offline pytest
```

The deterministic suite must cover these outcomes and the edge cases in the
[spec](spec.md).

| Scenario | What to observe |
| --- | --- |
| Successful lookup | Final answer on stdout, one lookup, known catalog value, exit 0 |
| Direct answer | Final answer on stdout, zero lookups, exit 0 |
| Invalid arguments | Validation diagnostic on stderr and no dispatch for the invalid request |
| Tool failure | Failure event on stderr, with recovery or an explicit terminal inability to answer |
| Exhaustion | Four requests, no dispatch on the last turn, terminal diagnostic, nonzero exit |
| Final answer on turn four | Answer on stdout and exit 0 |

## Optional live smoke check

Set `GROQ_API_KEY` in the local shell using your Groq account.
The CLI uses `openai/gpt-oss-20b`. Use a public sample request.

```bash
uv run --locked agenthub run "Use lookup_topic with topic AgentHub and summarize the result."
```

Expect progress on stderr, a lookup event for a tool-assisted response, and a
final answer on stdout. The live check uses real provider access and may consume
quota. The scripted acceptance suite verifies the failure paths reproducibly.
See the [CLI contract](contracts/cli.md).
