# Research — SDK and LangChain Comparison

## Framework and dependency boundary

Use LangChain's `create_agent` with `ChatGroq` in an optional experiment.
The framework runs the model–tool–model routing in its agent graph. The
exercise compares that graph against the existing `run_agent` and `GroqTurn`.
Using only `ChatGroq` inside the SDK loop would compare transports instead
of orchestration. Building a separate graph manually would make it harder to
identify the behavior supplied by the LangChain agent abstraction.
[LangChain agents](https://docs.langchain.com/oss/python/langchain/agents),
[ChatGroq integration](https://docs.langchain.com/oss/python/integrations/chat/groq).

Use `langchain==1.7.1` and `langchain-groq==1.2.1` as the proposed
reproducible versions. Both declare Python 3.12 compatibility. Use a
non-default uv dependency group called `comparison`. Declare the experiment's
direct use of LangSmith's scoped tracing opt-out in the same group and lock
it with the adapter dependencies. Keep tracing disabled in the experiment
even when the shell has tracing enabled. Validate the full project lock
during implementation because uv resolves dependency groups together.
[LangChain 1.7.1](https://pypi.org/project/langchain/1.7.1/),
[LangChain Groq 1.2.1](https://pypi.org/project/langchain-groq/1.2.1/),
[uv dependency groups](https://docs.astral.sh/uv/concepts/projects/dependencies/#dependency-groups),
[Scoped tracing opt-out](https://docs.langchain.com/langsmith/conditional-tracing#disable-tracing-for-specific-invocations).

## Boundaries and feedback

Count a request immediately before the model handler fires, and call that
handler at most once per turn. Disable SDK retries and avoid extra model
calls for validation, formatting, or recovery. A model-only call cap cannot
prevent the final reply from entering tool dispatch.

Inspect the complete current assistant tool-call batch in `after_model`
before any tool node can dispatch. On turn four, stop if the response still
requests a tool. For an earlier invalid batch with valid correlation IDs,
append one sanitized `ToolMessage` per rejected call and jump back to the
model. Validate exact fields and types before coercion. Inspect both parsed
and invalid calls. End with a model error when a malformed response lacks a
usable correlation ID or contains duplicate IDs. A valid call proceeds
through LangChain's ordinary tool node and invokes the existing catalog.
[Custom middleware and agent jumps](https://docs.langchain.com/oss/python/langchain/middleware/custom#agent-jumps),
[Groq local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).

## Comparable transport

Feed separate clients and fresh fixture cursors from the same scripted Groq
Chat Completions response sequence using `httpx.MockTransport`. This shows
what each real SDK sends and how each converts replies, while keeping every
offline invocation local. A synthetic LangChain message-only model can unit
test a middleware in isolation, but it bypasses provider-format conversion.

In live mode use the existing Groq endpoint and `openai/gpt-oss-20b` on both
sides with the same system instructions and request, 20-second timeout, one
attempt, low reasoning effort, hidden reasoning, and a 1024-token completion
cap. Verify serialized request settings against the fixture. Keep live runs
explicit and compare observed behavior without assuming identical generated
text. [ChatGroq reference](https://reference.langchain.com/python/langchain-groq/chat_models/ChatGroq),
[Groq reasoning controls](https://console.groq.com/docs/reasoning#including-reasoning-in-the-response).

## Offline feasibility check

An isolated Python 3.12 probe installed the proposed LangChain and ChatGroq
versions alongside the OpenAI SDK dependency range. A real `ChatGroq`
client used a mocked HTTP transport. The probe verified that:

- A numeric topic was rejected before dispatch, its matching tool-message
  error reached the next request, and a subsequent valid lookup completed in
  three requests with one lookup.
- A fourth-turn tool request halted the graph at four HTTP requests and
  three catalog executions.
- A fourth-turn text answer completed at four HTTP requests and three
  catalog executions.

The probe did not modify the project lockfile or call a live provider. The
full comparison suite and transport parity checks belong to implementation.
