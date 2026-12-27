# SDK and LangChain Comparison

Run the [offline comparison](../../specs/003-sdk-langchain-comparison/quickstart.md#offline-exercise)
to see both agents handle the same scripted model responses. Both clients
serialize real Groq Chat Completions requests to an in-process HTTP transport.
The transport returns fixture responses and records the requests. The exercise
can measure orchestration and protocol behavior reproducibly. Model quality
and live latency require separate measurements.

## Follow the invalid-argument case

The first response requests `lookup_topic` with `topic=7`. Both agents report
`1:tool_rejected` and send correlated rejection feedback to the next model
request. The second response replaces the number with `"AgentHub"`. Both
agents run the catalog lookup and send its result to the model on turn three.
The report shows `model=3 lookup=1` for each implementation.

| Responsibility | Direct SDK | LangChain |
| --- | --- | --- |
| Next action | [AgentHub loop](../../src/agenthub/single_agent.py) calls the model, then dispatches or returns an answer. | LangChain's agent graph routes between model and tool nodes. |
| Validate tool requests | AgentHub's dispatcher invokes the shared validator before catalog access. | AgentHub's `after_model` hook uses the same validator before graph dispatch. |
| Return tool feedback | The [Groq adapter](../../src/agenthub/groq.py) replays the assistant proposal and adds a tool-role response. | The graph handles normal tool responses. AgentHub's hook adds a tool-role rejection for each blocked request. |
| Bound execution | AgentHub's loop allows four model requests and blocks tool dispatch on the fourth response. | AgentHub's middleware counts attempts and ends the graph before a fourth-turn tool request is dispatched. |

The [experiment source](../../experiments/sdk_langchain_comparison.py) contains
the two instrumented paths. The default CLI uses the direct SDK path. The
comparison group is opt-in and experiment tracing stays local.

## Experiments

1. Run the full offline report and compare the two traces for
   `invalid argument then correction`.
2. Compare `tool request on turn four` with `answer on turn four`. Both issue
   four requests and run three lookups. Only the second returns an answer.
3. Run the tests filtered with `-k 'rejected or provider_error'` using the
   [test command](../../specs/003-sdk-langchain-comparison/quickstart.md#offline-exercise)
   to check batch rejection and the first-request failure count.

## Knowledge check

1. Who selects the model or tool node in each version?
2. Who rejects `topic=7`, and where does the model see the rejection?
3. Why does a number rejected before dispatch leave the lookup count at zero?
4. Why is a tool request blocked on turn four while a terminal answer is accepted?
5. What can the scripted responses establish about behavior, and what would
   require running the live demonstration?
