# ADR 0005 — Keep model provider choice open

## Status

Accepted in the project brief. Groq with GPT-OSS 20B is the approved provider and model for
the first Phase 1 feature.

## Context

Different providers offer different models, credentials, costs, and integration
constraints.

## Decision

Integrate one approved provider first and keep provider-specific behavior at
the integration boundary. Use official SDK or framework contracts where
sufficient. Select the initial provider after reviewing credentials availability,
capabilities, compatibility, and cost with the owner.

After an OpenRouter free-route rate limit blocked the live smoke check, the
owner approved Groq. The integration uses Groq's Chat Completions API through the OpenAI
Python SDK with the fixed model ID `openai/gpt-oss-20b`. It reads
`GROQ_API_KEY` from the shell environment. See the
[provider evaluation](../../specs/001-single-agent-cli/research.md).

## Alternatives considered

Supporting several providers initially increases integration and testing effort.
Embedding provider details in workflows makes later changes more expensive.

## Consequences and trade-offs

The first implementation remains small. Additional providers may expose contract
differences that require a deliberate abstraction.

## Revisit conditions

An approved second provider demonstrates requirements the initial contract
cannot express.
