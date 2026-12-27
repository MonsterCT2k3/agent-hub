# Implementation Plan — Single-Agent CLI

**Git branch** — `main`  
**Feature directory** — `specs/001-single-agent-cli`  
**Date** — 2026-12-26  
**Specification** — [Approved requirements](spec.md)  
**Status** — Groq and GPT-OSS 20B approved.

## Summary

Add `agenthub run "<request>"` to the existing CLI. The run loop calls one
model, validates any proposed lookup, and sends the result back before requesting
the next turn. Each run has four model requests and up to three tool executions.
Turn four may return an answer or an inability to answer. A tool request on
that turn ends the run before dispatch.

## Technical Context

- **Language and platform** — Python 3.12 on Linux with uv and the existing
  `argparse` interface.
- **Dependency** — OpenAI Python SDK (`openai`) against Groq’s
  Chat Completions API with `openai/gpt-oss-20b`. See [research](research.md).
- **Storage** — Per-run history in memory and a fixed, bundled topic catalog.
- **Testing** — Pytest with scripted model turns for loop and CLI coverage.
  Exercise the concrete adapter with synthetic responses and a controlled
  transport. The hosted-model smoke check is opt-in.
- **Execution constraints** — Four model requests, one tool dispatch per eligible
  turn, a 20-second SDK transport timeout setting, one transport attempt per
  model request, and a 1024-token response limit.

## Constitution Check

| Principle | Design review |
| --- | --- |
| Use-case-driven scope | One local command and one fixed lookup demonstrate the SDK tool loop. |
| Modular design | CLI translates input and output. The loop manages turns and policy. An adapter owns provider request and response formats. |
| Testable contracts | Existing CLI options remain compatible. Scripted responses verify exits, diagnostics, feedback, and call counts. |
| Security and reliability | Validate the complete call list before dispatch. Bind the only tool to the bundled catalog. Disable automatic execution and retries. Use a finite transport timeout. |
| Observable evolution | Emit fixed diagnostic categories and turn numbers. Keep SDK payloads, private model reasoning, and credential values out of diagnostics. |

The design passes these checks before and after design review. The owner
approved the provider and model under [ADR 0005](../../docs/adr/0005-multi-provider-strategy.md).
A live request requires a configured Groq key and available quota.

## Project Structure

### Documentation

- [Plan](plan.md), [research](research.md), and [data model](data-model.md)
- [CLI contract](contracts/cli.md) and [quickstart](quickstart.md)

### Proposed source layout

```text
src/agenthub/
├── cli.py
├── single_agent.py
└── groq.py
tests/
├── unit/
│   ├── test_cli.py
│   └── test_single_agent.py
└── integration/
    └── test_groq.py
```

Keep a narrow model-turn boundary for tests and provider mapping. The loop owns
outcomes and a deterministic catalog lookup. The Groq adapter keeps
ordered chat messages within the run and correlates each tool result by
`tool_call_id`. It disables SDK retries. The
application rejects parallel calls before any dispatch. No database, registry,
or second provider is needed for this slice.

## Verification

Trace [CLI contract](contracts/cli.md) and [run transitions](data-model.md)
against FR-001 through FR-009 and all nine acceptance scenarios. Verify the SDK
leg with synthetic payloads, including a rejected batch, a transport timeout,
and a final response. Use one live lookup after account setup when authorized.
Then provide a walkthrough of the turn counter, the dispatch gate, and tool
feedback handling.

## Complexity Tracking

No constitution exceptions.
