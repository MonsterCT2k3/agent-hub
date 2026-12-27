# Model Decision Contract — Structured Answer

This contract applies when the CLI selects structured mode. Tool calls remain
normal Groq function calls. On a successful lookup, the corresponding
tool-role message includes `status`, `detail`, and `evidence_ref`.
The reference is the original `tool_call_id`. Failed outcomes carry their
status and diagnostic with no selectable reference.

The terminal assistant content must be exactly one JSON object with the
two required keys below. IDs are illustrative.

```json
{"status":"answered","evidence_ref":"call-example"}
```

```json
{"status":"insufficient_evidence","evidence_ref":null}
```

For `answered`, require a string that exactly matches a successful lookup
reference in the current invocation. For `insufficient_evidence`, require a
JSON null reference regardless of what lookups succeeded. Reject prose,
Markdown fences, duplicate keys, missing or extra keys, wrong types, free-text
answer fields, and unrecognized statuses or references. Ignore terminal
content while processing valid tool calls according to the existing run-loop
precedence and limit. Render the accepted public result in the
[CLI contract](cli.md) from application-owned data.
