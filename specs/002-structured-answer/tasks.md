---
description: Acceptance and implementation tasks for structured answers
---

# Tasks — Structured Answer

**Input** — [Specification](spec.md), [plan](plan.md), [data model](data-model.md),
[CLI contract](contracts/cli.md), and [model contract](contracts/model-decision.md).

## Phase 1 — Setup

- [x] T001 Verify the baseline CLI tests and the approved design in `specs/002-structured-answer/plan.md`.

## Phase 2 — Foundation

- [x] T002 Reuse the bounded turn loop and retain Successful lookup.reference, Successful lookup.topic, Successful lookup.text, and Run evidence from `data-model.md` in `src/agenthub/single_agent.py`.

## Phase 3 — US1: Answer from a recorded lookup

- [x] T003 [US1] Verify exact source text, selecting a prior lookup, rejecting extra claims, and per-run source isolation in `tests/unit/test_cli.py` and the tool round trip in `tests/integration/test_groq.py`.
- [x] T004 [US1] Add structured-mode Groq instructions and expose the Successful lookup.reference from `data-model.md` in `src/agenthub/groq.py`.
- [x] T005 [US1] Validate Model decision.status and Model decision.evidence_ref and construct Public evidence.topic, Public evidence.text, and Public result from `data-model.md` in `src/agenthub/structured_answer.py`. Wire the CLI flag and stdout in `src/agenthub/cli.py`.

## Phase 4 — US2: Report insufficient evidence

- [x] T006 [US2] Verify valid insufficiency with and without earlier evidence in `tests/unit/test_cli.py`.
- [x] T007 [US2] Emit the insufficient-evidence Public result from `data-model.md` in `src/agenthub/structured_answer.py` and its diagnostic and exit code in `src/agenthub/cli.py`.

## Phase 5 — US3: Reject invalid decisions and preserve text mode

- [x] T008 [US3] Exercise malformed decisions, exhausted turns, provider failures, and text compatibility in `tests/unit/test_cli.py` and `tests/integration/test_groq.py`.
- [x] T009 [US3] Enforce the exact Model decision fields from `data-model.md` and safe failure in `src/agenthub/structured_answer.py` and `src/agenthub/cli.py`.

## Phase 6 — Validation and learning

- [x] T010 Document the CLI example in `README.md` and point readers to the structured decision walkthrough in `docs/learning/single-agent-loop.md`.
- [x] T011 Verify offline checks and installed command behavior in `specs/002-structured-answer/quickstart.md`. Record live smoke-test availability here.

## Dependencies and independent validation

Setup precedes the shared loop and evidence boundary. US1 establishes the
successful path through the adapter and CLI. US2 and US3 add the terminal
alternatives. CLI scenario tests and transport assertions in distinct files
can be prepared independently against the two contracts. The MVP is one
verified lookup with an exact quote. Ship the three outcome paths together.


## Verification record

All 52 offline tests passed, including controlled Groq request and response
fixtures. Ruff formatting and lint checks and Pyright passed. The installed
CLI displayed the JSON flag and returned exit status 1 with a safe diagnostic
when the key was absent.

The owner's live Groq run confirmed the successful path. The lookup succeeded
on turn 1. Turn 2 returned one JSON object with status `answered`, one
evidence entry for `agenthub`, and an answer identical to the evidence text.
