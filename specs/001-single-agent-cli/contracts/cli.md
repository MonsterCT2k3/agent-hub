# CLI Contract — Single-Agent CLI

## Invocation

```text
agenthub run "<request>"
```

The request is one nonblank positional argument. Existing `agenthub --help`,
`agenthub --version`, and empty invocation retain their behavior. The
Groq integration reads `GROQ_API_KEY` from the environment. No credential is
required for help, version, or offline tests.

| Outcome | stdout | stderr | Exit status |
| --- | --- | --- | --- |
| Final answer | Answer text | Turn progress and tool events, if any | 0 |
| Malformed invocation or blank request | Empty | Usage or input diagnostic | 2 |
| Setup failure, model error, timeout, inability to answer, or turn exhaustion | Empty | Progress to that point and a clear terminal diagnostic | 1 |

Nonterminal tool events identify the turn and distinguish lookup success,
not-found, argument validation rejection, and execution failure. Use fixed
categories and sanitized messages. A previous tool failure remains visible
if the run later succeeds. Credentials, raw provider payloads, local exception
details, and private model reasoning stay out of CLI diagnostics.

## Tool contract

The only declared tool is `lookup_topic`. The argument object has exactly
one required, nonblank string field, `topic`. Values refer to the bundled
catalog. An unknown but well-formed topic returns not-found. Rejected
arguments and failed execution produce distinct error results for the model.
A batch containing more than one call is rejected before any tool dispatch.
