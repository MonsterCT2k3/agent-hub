# Data Model — Single-Agent CLI

| Entity | Fields and constraints |
| --- | --- |
| Run | Nonblank user request, count of issued model requests from 0 to 4, terminal category, and final answer text when successful. Each invocation owns its state. |
| Model turn | Ordered tool requests, or a terminal answer, inability to answer, or model failure. For a valid response with both text and calls, handle the calls before considering text final. |
| Tool request | Provider correlation or ordered position, tool name, and untrusted arguments. Validation accepts exactly one request with tool name `lookup_topic` and a single nonblank string field `topic`. |
| Tool outcome | A matched topic and content, a catalog miss, a validation error, or an execution failure. Failed outcomes carry stable categories and safe messages. |
| Catalog entry | A fixed public topic key and its description. Match keys after trimming and case folding. Application state and catalog entries are read-only through the tool. |
| Provider context | Ordered SDK messages scoped to a run. Preserve assistant tool calls and match each tool-role result by its call ID. Exclude private model reasoning from the transcript and diagnostics. |

## Run transitions

1. Validate input and provider setup before issuing the first request. A
   validation or setup error ends the run without calling the model.
2. Increment the turn counter as each model request is issued. A timeout or
   unusable response ends the run with a model failure.
3. Process a terminal answer or inability to answer immediately even on turn
   four. If turn four contains a tool request, end with turn exhaustion before
   dispatch.
4. On turns one through three, validate the whole proposed batch. If invalid,
   dispatch nothing and return correlated rejection feedback. If valid, run
   the lookup once and return a match, miss, or sanitized execution failure.
5. Send the accumulated context on the next turn. After any terminal outcome,
   close the provider client and release the per-run context.
