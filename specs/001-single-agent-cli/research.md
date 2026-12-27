# Research — Single-Agent CLI

## Provider and model

**Decision** — Use Groq with `openai/gpt-oss-20b`, through the OpenAI Python
SDK. The owner approved the switch after the OpenRouter free route returned a
rate-limit error on the first live request. Groq documents local tool calling
for this model and publishes Free Plan limits. Account quota and live tool
behavior require an authenticated smoke check.
[Tool support](https://console.groq.com/docs/tool-use/overview),
[rate limits](https://console.groq.com/docs/rate-limits),
[OpenAI SDK configuration](https://console.groq.com/docs/openai).

## Tool round-trip

**Decision** — Use Groq's documented Chat Completions flow for local tools.
Send one function declaration per request. If the model proposes a tool call,
keep its assistant message and send the matching tool-role result using
`tool_call_id`. Reject a batch of several calls before dispatch, and return one
rejection message per call if another turn remains. The application keeps the
turn counter and lookup behavior. Groq can reject a generated call before it
returns a usable turn. That error produces a sanitized terminal diagnostic.
[Local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).

## Terminal outcomes and limits

A typed refusal, a content filter, or the exact reserved marker
`AGENTHUB_UNABLE_TO_ANSWER` represents an inability to answer. A stopped
response with nonblank text represents success. Truncated or unusable responses
end the run with a model error.

Use four application turns, a single SDK attempt per request, a 20-second SDK
transport timeout, and a 1024-token completion limit. Request low reasoning
effort and exclude reasoning from the response. The transport timeout bounds
transport operations. The CLI does not impose a separate run deadline.
[Groq reasoning options](https://console.groq.com/docs/reasoning),
[SDK settings](https://github.com/openai/openai-python#retries).
