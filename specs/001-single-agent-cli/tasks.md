---
description: Implementation checklist for the bounded single-agent CLI
---

# Tasks — Single-Agent CLI

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md),
[research](research.md), [CLI contract](contracts/cli.md), and [quickstart](quickstart.md)

## Setup

- [x] T001 Add the approved SDK to `pyproject.toml` and resolve `uv.lock`.

## Foundation

- [x] T002 Define the typed model-turn boundary and result records in `src/agenthub/single_agent.py` using Run.request, Run.terminal category, Run.final answer text, and Model turn.ordered tool requests in `data-model.md`.

## US1 — Tool-assisted and direct answers (P1)

Verify each success path using a scripted response sequence.

- [x] T003 [P] [US1] Verify success, independent CLI invocations, and missing credentials in `tests/unit/test_cli.py`, and request/reply correlation in `tests/integration/test_groq.py`.
- [x] T004 [US1] Wire CLI input and output in `src/agenthub/cli.py` and implement the lookup and model loop in `src/agenthub/single_agent.py` following Catalog entry.topic key and Catalog entry.description in `data-model.md`.
- [x] T005 [US1] Implement the Groq adapter and Provider context.ordered SDK items from `data-model.md` in `src/agenthub/groq.py`.

## US4 — Bounded execution (P1)

Verify the fourth-turn deadline with scripted tool requests and a scripted final answer.

- [x] T006 [US4] Cover a tool request and a final answer on turn four in `tests/unit/test_cli.py`.
- [x] T007 [US4] Enforce dispatch and termination according to Run.count of issued model requests in `data-model.md` in `src/agenthub/single_agent.py`.

## US2 — Invalid arguments (P2)

Verify that an invalid request cannot dispatch a lookup and can be corrected.

- [x] T008 [US2] Cover invalid arguments, wrong tool, and multi-call rejection in `tests/unit/test_cli.py`.
- [x] T009 [US2] Validate Tool request.provider correlation, Tool request.tool name, and Tool request.untrusted arguments from `data-model.md` in `src/agenthub/groq.py` and `src/agenthub/single_agent.py`.

## US3 — Visible tool and model failures (P2)

Verify sanitized failures, recovery with budget remaining, and nonzero terminal exits.

- [x] T010 [P] [US3] Exercise lookup miss, tool recovery, terminal inability, timeout, and unusable responses in `tests/unit/test_cli.py` and `tests/integration/test_groq.py`.
- [x] T011 [US3] Implement Tool outcome.stable categories and Tool outcome.safe messages from `data-model.md` in `src/agenthub/single_agent.py` and map SDK response and transport failures in `src/agenthub/groq.py`.

## Documentation and validation

- [x] T012 Document configuration and the current milestone in `README.md`, `.env.example`, `docs/adr/0005-multi-provider-strategy.md`, and the affected project documentation.
- [x] T013 Run the offline checks and installed CLI smoke checks in `specs/001-single-agent-cli/quickstart.md`.

## Dependencies and delivery

Setup and the typed model boundary precede implementation. US1 supplies the
working CLI and model adapter. US4 adds the bounded stop rule, followed by US2
validation and US3 failure handling. Transport tests and CLI acceptance tests
can be written independently in their separate files once the boundary is known.
The release slice includes all four stories.

## Verification record

After the switch to Groq, all 30 offline tests passed. Ruff formatting and
linting and Pyright passed. The installed CLI displayed help and version and
returned exit status 1 with the key missing.

The owner's live run showed a successful catalog lookup on turn 1 and a final
answer on turn 2 that included the catalog's AgentHub description. The model
also added capabilities beyond the catalog entry. The run confirms the
tool-assisted round trip. The additional claims remain unverified.
