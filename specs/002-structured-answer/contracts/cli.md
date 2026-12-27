# CLI Contract — Structured Answer

```text
agenthub run --json "<request>"
```

The existing `agenthub run "<request>"` continues to emit text. Top-level help,
run help, version, and usage-error behavior remain available.

| Outcome with `--json` | stdout | stderr | Exit status |
| --- | --- | --- | --- |
| Answer backed by one lookup | One JSON object with `status: "answered"`, an exact source quote in `answer`, and one `evidence` entry with `topic` and `text` | Progress and tool outcomes | 0 |
| Insufficient evidence | One JSON object with `status: "insufficient_evidence"`, `answer: null`, and `evidence: []` | Progress, tool outcomes, and an insufficient-evidence diagnostic | 1 |
| Invalid terminal decision or evidence reference | Empty | Safe decision-validation diagnostic, with distinct wording for an unknown or unsuccessful reference | 1 |
| Setup, provider failure, timeout, refusal, or turn exhaustion | Empty | Existing failure category | 1 for runtime errors |
| Invalid invocation or blank request | Empty | Usage diagnostic | 2 |

The response object uses only the three public fields. Its content is
independent of stdout formatting and ends with a newline. The raw model
decision, provider payload, and internal evidence reference stay out of the
public JSON and diagnostics.
