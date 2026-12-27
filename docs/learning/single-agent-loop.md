# Bounded single-agent loop

## What to understand

1. [CLI entry point](../../src/agenthub/cli.py) reads one prompt and opens an SDK
   client for the run. It prints progress and errors to stderr and the answer
   to stdout.
2. [Run loop](../../src/agenthub/single_agent.py) counts model requests. Turns one
   through three can dispatch a valid lookup. If turn four requests a tool,
   the agent stops before dispatch. A final answer on turn four still succeeds.
3. [Dispatch gate](../../src/agenthub/single_agent.py) checks the number of calls,
   function name, and argument shape before calling the catalog.
4. [SDK adapter](../../src/agenthub/groq.py) carries assistant tool calls
   forward and sends each outcome as a tool-role message with its
   original `tool_call_id`. Invalid calls and tool failures become feedback for
   another model turn if there is budget.

The in-memory transcript grows with each continuation. Keeping it short bounds
requests and cost but can interrupt an unfinished lookup. A finite SDK transport
timeout limits an individual transport operation. The model route is subject
to the provider's free-tier quota and availability.

## Experiments

- Run the [live example](../../specs/001-single-agent-cli/quickstart.md#optional-live-smoke-check)
  with a public catalog topic and observe the request, lookup, and answer.
- Run `uv run --locked --offline pytest -q -k invalid_arguments` to observe
  how the scripted model corrects its call after validation fails.
- Run `uv run --locked --offline pytest -q -k fourth_turn` to compare an answer
  on the final turn with a final-turn tool request.

## Knowledge check

1. Which component decides whether a requested tool call can execute?
2. Why does a fourth-turn answer succeed while a fourth-turn tool request stops?
3. How does the model associate a tool outcome with the request that produced it?
4. What remains observable if a lookup fails and a later lookup succeeds?
5. What does the offline transport test establish about the live provider?

## Structured answer mode

The [CLI flag](../../src/agenthub/cli.py) selects structured mode. The same
bounded turn loop records successful lookups for this invocation. The
[Groq adapter](../../src/agenthub/groq.py) exposes each successful tool call ID
to the model as an evidence reference.

The model's final message can be as short as
`{"status":"answered","evidence_ref":"call-1"}`. The
[decision validator](../../src/agenthub/structured_answer.py) verifies that
the decision contains exactly the declared fields and that `call-1` points to
a successful lookup in the current run. It copies the original catalog text
into the public answer. The app verifies where the text came from. The model
still judges whether that catalog entry answers the user's question.

An explicit `insufficient_evidence` decision yields a JSON result with an empty
evidence list. Malformed or ungrounded decisions produce an error diagnostic.
Both end the run with exit status 1. Only the former writes a result to stdout.

### Observe structured mode

- Run the [structured answer example](../../specs/002-structured-answer/quickstart.md#optional-live-smoke-test).
  Compare `answer` with `evidence[0].text`.
- Run `uv run --locked --offline pytest -q -k earlier_lookup` to see a model
  select the first successful lookup after a later one has occurred.
- Run `uv run --locked --offline pytest -q -k 'insufficiency or invalid_final_decisions'`
  to compare a valid insufficient-evidence outcome with an invalid decision.

### Structured answer knowledge check

1. Why does the model send a reference instead of final prose?
2. What happens to a reference produced in a previous invocation?
3. How can a caller distinguish insufficient evidence from an invalid decision?
4. Does a verified reference establish that the catalog entry answers the question?
5. How many model requests can the agent make when the final decision is invalid?
