# Quickstart — Validate the Structured Answer

Run these commands after implementation.

```bash
uv sync --locked
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked --offline pytest
```

Use scripted model turns to verify the three result classes. A grounded
answer must quote exactly one successful lookup with exit 0. An explicitly
insufficient result must contain null answer and an empty evidence list with
exit 1. An invalid decision must leave stdout empty and report an error on
stderr. Include a second invocation that attempts to reuse a prior reference,
a free-text claim beside a valid reference, and a fourth-turn tool request.

## Optional live smoke test

Use your local `GROQ_API_KEY` and a public catalog question:

```bash
uv run --locked agenthub run --json "Use lookup_topic with topic AgentHub and answer using that entry."
```

Expect a successful lookup event on stderr and one JSON result on stdout.
Compare `answer` with `evidence[0].text`. Run the same request without
`--json` to confirm the existing text-mode interface. The live test consumes
provider quota. See the [CLI contract](contracts/cli.md) and
[offline acceptance cases](spec.md).
