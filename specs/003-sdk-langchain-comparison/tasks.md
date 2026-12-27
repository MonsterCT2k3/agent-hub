# Tasks — SDK and LangChain Comparison

**Input** — [Approved specification](spec.md), [plan](plan.md), [research](research.md),
[data model](data-model.md), [experiment contract](contracts/experiment.md), and [quickstart](quickstart.md).

## Phase 1 — Setup

- [x] T001 Add the optional comparison dependency group in `pyproject.toml` and resolve `uv.lock`.

## Phase 2 — Foundation

- [x] T002 Define Scenario, Run, Event, Terminal status, and Comparison report from `data-model.md` in `experiments/sdk_langchain_fixtures.py` and `experiments/sdk_langchain_comparison.py`.
- [x] T003 Reuse catalog validation in `src/agenthub/single_agent.py` and preserve the existing direct SDK path.

## Phase 3 — US1: Compare a successful lookup

- [x] T004 [US1] Specify successful lookup counts and wire-level tool correlation in `experiments/test_sdk_langchain_comparison.py`.
- [x] T005 [US1] Exercise the existing SDK loop and LangChain tool routing with independent transports in `experiments/sdk_langchain_comparison.py`.

## Phase 4 — US2: Compare validation and tool failures

- [x] T006 [US2] Verify invalid argument recovery, disallowed tools, multiple proposals, and lookup or provider failures in `experiments/test_sdk_langchain_comparison.py`.
- [x] T007 [US2] Guard the tool batch, preserve correlation and record actual tool execution in `experiments/sdk_langchain_comparison.py`.

## Phase 5 — US3: Compare the final-turn boundary

- [x] T008 [US3] Cover an answer and a tool request at the fourth turn in `experiments/test_sdk_langchain_comparison.py`.
- [x] T009 [US3] Enforce the count and dispatch boundaries and emit paired observations in `experiments/sdk_langchain_comparison.py`.

## Phase 6 — Documentation and validation

- [x] T010 Document observed behavior and the optional live exercise in `README.md`, the project roadmap, and the learning walkthrough.
- [x] T011 Verify the base suite, optional suite, and offline report using `specs/003-sdk-langchain-comparison/quickstart.md`.

## Dependencies and delivery

The optional dependency group and common fixture format precede the two
drivers. The success case establishes the full loop. Failure and turn-limit
scenarios reuse the same drivers. Fixture setup and documentation can be
prepared independently of the middleware. Deliver both paths and all five
primary cases together.


## Verification record

All five offline comparisons matched the expected statuses and counts across
both implementations. The optional suite passed 13 tests, and the default
suite passed 52 tests. Ruff and strict Pyright passed with the comparison
included. A locked default sync removed LangChain from the local environment.
The live missing-key path returned status 1. The live comparison remains
unverified because `GROQ_API_KEY` was unavailable in this shell.
