# Implementation Plan — Structured Answer

**Git branch** — `main`  
**Feature directory** — `specs/002-structured-answer`  
**Date** — 2026-12-27  
**Specification** — [Approved requirements](spec.md)  
**Status** — Approved for implementation on 2026-12-27.

## Summary

Add the opt-in `agenthub run --json "<request>"` mode. Let the existing agent
loop collect successful lookups. The model's final decision selects one
recorded lookup or reports insufficient evidence. AgentHub validates the
decision and renders the public JSON from the actual tool result.

## Technical Context

- **Runtime** — Python 3.12 on Linux with uv and the current `argparse` CLI.
- **Provider** — Existing OpenAI Python SDK against Groq Chat Completions and
  `openai/gpt-oss-20b`. Structured mode adds a prompt and validates the final
  decision locally. See [compatibility research](research.md).
- **State** — Successful lookups retained in memory for one invocation.
- **Checks** — Pytest with scripted turns and simulated Groq transport. Test
  exit codes and both output streams through the CLI without credentials.
- **Limits** — Four model requests per invocation, at most one lookup per
  eligible turn, and no extra formatting or repair request.

## Constitution Check

| Principle | Design decision |
| --- | --- |
| Use-case-driven scope | Produce one verifiable catalog answer or identify missing evidence. |
| Modular design | The CLI owns flags and rendering. The agent owns validation and evidence. The Groq adapter owns provider message shapes. |
| Testable contracts | Opt-in CLI behavior, explicit model decision, deterministic defaults, and offline acceptance tests. |
| Security and reliability | Verify every selected reference against actual successful lookups. Keep the read-only tool and turn budget. |
| Observable evolution | Preserve progress on stderr, emit safe errors, and use existing locked dependencies. |

The initial and post-design checks pass. The approved spec adds an optional
flag and preserves the public text-mode contract. No constitution exceptions.

## Execution Design

1. The CLI selects structured mode only when `--json` is present.
2. Groq receives the mode-specific decision instruction and the existing
   `lookup_topic` definition. An eligible tool request runs through the same
   dispatch checks and turn limits as before.
3. A successful lookup carries its canonical topic and exact returned text.
   Structured-mode execution keeps the result in a local collection keyed by
   the call ID. The Groq tool message exposes that reference to the model.
4. The model returns a final decision in the existing response. The
   application parses and validates it, then resolves any selected reference
   from the collection. A valid insufficient-evidence outcome may discard
   all collected entries.
5. The CLI writes the result described in the [public CLI contract](contracts/cli.md).
   An invalid response, provider failure, refusal, or exhausted budget produces
   a safe terminal diagnostic and no result on stdout.

Use one internal loop and keep `run_agent` as the text-mode entry point with
its current return type. Supply a narrow structured-mode entry point that
uses the same loop and retains successful lookup results across turns. Keep
ordinary tool messages and text-mode instructions compatible. Gateway
validation in `groq.py` handles the provider response. Final decision
validation does not depend on provider-specific objects.

## Project Structure

The feature documents are [research](research.md), [data model](data-model.md),
the [CLI contract](contracts/cli.md), the [model decision contract](contracts/model-decision.md),
and the [validation guide](quickstart.md).

| Path | Planned responsibility |
| --- | --- |
| `src/agenthub/cli.py` | Parse the flag, preserve text-mode behavior, and render one JSON result. |
| `src/agenthub/single_agent.py` | Reuse the turn loop and attach the normalized topic to successful lookups. |
| `src/agenthub/groq.py` | Send the structured-mode prompt and expose successful evidence references in tool messages. |
| `src/agenthub/structured_answer.py` | Validate the terminal JSON and resolve evidence into a typed result. |
| `tests/unit/test_cli.py`, `tests/unit/test_single_agent.py`, `tests/integration/test_groq.py` | Exercise both CLI paths, evidence isolation, turn limits, and transport shape. |

## Verification

Trace FR-001 through FR-007 against the seven acceptance scenarios plus the
described edge cases. Test duplicate keys, stray prose, selection of an
earlier successful lookup after a later lookup, source reuse across
invocations, and the fourth-turn boundary. Verify the exact wire request and
tool result payload offline. Run one optional Groq smoke check after coding
when a local key is available. The walkthrough will show both the model
decision payload and the application-rendered public result.

## Complexity Tracking

No additional dependency, provider, dispatch tool, or persistent state.
