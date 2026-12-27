# Data Model — Structured Answer

| Entity | Fields and constraints |
| --- | --- |
| Successful lookup | `reference` is the call ID from this invocation. `topic` is the normalized catalog key used by the tool. `text` is the exact nonblank text returned by a successful catalog lookup. |
| Run evidence | An invocation-local mapping of references to successful lookups. Only successful outcomes are added. Multiple lookups for the same topic keep distinct call IDs. Discard this collection at the end of the invocation. |
| Model decision | `status` is `answered` or `insufficient_evidence`. `evidence_ref` is exactly one existing reference for `answered` or `null` for `insufficient_evidence`. There are no additional fields. See the [model contract](contracts/model-decision.md). |
| Public evidence | `topic` and `text` are copied from the selected successful lookup. |
| Public result | `status` mirrors a valid model decision. For `answered`, `answer` copies the evidence text and `evidence` contains one item. For `insufficient_evidence`, `answer` is `null` and `evidence` is empty. |

## Run transitions

1. Initialize an empty evidence collection for structured mode.
2. When dispatch returns a successful lookup, add the result before making
   the next model request. Failed or rejected lookups contribute no evidence.
3. On a terminal model decision, check the JSON shape and resolve any
   reference. Validation failure ends the run with a terminal error.
4. A valid decision produces exactly one public result. Provider errors,
   refusal outside the decision format, and exhaustion follow the terminal
   error path. A fourth-turn tool request is never dispatched.
