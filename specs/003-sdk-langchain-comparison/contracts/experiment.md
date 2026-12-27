# Experiment Contract — SDK and LangChain Comparison

## Invocation

```text
python -m experiments.sdk_langchain_comparison
python -m experiments.sdk_langchain_comparison --live
```

The default command runs the five offline comparison cases and prints paired
results. It uses scripted HTTP responses and requires no provider credential.
`--live` explicitly requests one public success example for each implementation
using `GROQ_API_KEY` and the same Groq model. It identifies the results as live.

| Offline scenario | Terminal status | Model requests | Catalog executions |
| --- | --- | ---: | ---: |
| Successful lookup | `answered` | 2 | 1 |
| Invalid argument then correction | `answered` | 3 | 1 |
| Lookup execution failure | `unable_to_answer` | 2 | 1 |
| Tool request on turn four | `turn_limit` | 4 | 3 |
| Answer on turn four | `answered` | 4 | 3 |

The table describes expected observations for each implementation. The
report prints observed status, model requests, actual catalog executions,
and ordered event categories with turn numbers. A failed lookup counts as an
execution. A rejected proposal does not. The offline command succeeds when
actual outcomes match the scripted scenarios, including expected failure cases.
An unexpected mismatch or a failed live attempt produces a nonzero command
exit and a safe diagnostic.

The existing `agenthub run` CLI is outside this experiment interface.
