# Data Model — SDK and LangChain Comparison

| Entity | Fields and constraints |
| --- | --- |
| Scenario | Stable name, public prompt, scripted provider responses, optional scripted lookup failure, expected terminal status and counts. Each implementation gets a fresh fixture cursor. |
| Run | Scenario, implementation label, offline or live mode, model request count (0–4), actual lookup count (0–3), ordered safe events, terminal status, and final answer if successful. No state is shared between runs. |
| Event | Model turn number, event category, and safe detail. Categories cover model request, tool rejected, tool success, tool failure or miss, and termination. |
| Terminal status | `answered`, `unable_to_answer`, `turn_limit`, or `model_error`. An earlier rejected call or failed lookup can appear in the trace of a later successful run. |
| Comparison report | Two run results for a scenario and an explanation of where the application and framework handle policy and control flow. Expected outcomes and actual events are separate. |

## State transitions

1. Create fresh counters and conversation history for one implementation and
   one scenario.
2. Verify the model request budget, then increment the model counter immediately
   before issuing the call. Report a provider failure even if the first model
   request fails.
3. Inspect the entire tool-call batch. Before turn four, reject a bad batch with
   correlated feedback, or invoke the allowed lookup. Increment the tool count
   only when entering the actual catalog callable. On turn four, end with
   `turn_limit` before tool dispatch.
4. Record and pass the lookup result to the model for the next turn while
   budget remains. On a terminal answer or inability to answer, finalize the
   result and discard the conversation.
