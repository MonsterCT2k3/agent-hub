# Quickstart — Compare the SDK and LangChain Loops

Run the comparison from the repository root.

## Offline exercise

From the repository root:

```bash
uv sync --locked --group comparison
uv run --locked --offline --group comparison python -m experiments.sdk_langchain_comparison
uv run --locked --offline --group comparison python -m pytest experiments/test_sdk_langchain_comparison.py
uv run --locked --offline pytest
```

The first command may download dependencies. The exercise requires no API key.
Read the two rows for the invalid-argument case. Both implementations should
report three model requests, one lookup, and a rejected first request. Locate
the rejection in the SDK dispatch policy and in the LangChain middleware.
Then compare the fourth-turn cases using the [expected results](contracts/experiment.md).

## Optional live demonstration

When `GROQ_API_KEY` is available in the same shell:

```bash
uv run --locked --group comparison python -m experiments.sdk_langchain_comparison --live
```

This consumes provider quota. Compare the event order and observed counts.
Answer text and provider availability can vary between live runs.

## Learning check

Which part moves to LangChain when the model requests a tool? Which part of
AgentHub still rejects `topic=7`? Why can an answer on turn four be accepted
while a tool request on that turn is blocked?
