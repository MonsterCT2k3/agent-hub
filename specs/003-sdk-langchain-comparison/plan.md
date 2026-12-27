# Implementation Plan — SDK and LangChain Comparison

**Git branch** — `main`  
**Feature directory** — `specs/003-sdk-langchain-comparison`  
**Date** — 2026-12-27  
**Specification** — [Approved requirements](spec.md)  
**Status** — Approved for implementation.

## Summary

Add a standalone learning experiment that exercises the current direct SDK
loop and a LangChain-managed agent with the same read-only catalog. Produce a
side-by-side report for five offline scenarios and support an explicit live
success example. Keep the existing `agenthub run` command and its structured
output mode available as before.

## Technical Context

- **Runtime** — Python 3.12 and uv on Linux.
- **Dependency proposal** — One non-default `comparison` group with
  `langchain==1.7.1`, `langchain-groq==1.2.1`, and the scoped tracing utility.
  See [research](research.md) for the compatibility probe and rationale.
- **Existing boundary** — Use the current OpenAI SDK client and
  `GroqTurn` for the baseline. Use `create_agent` and `ChatGroq` for the
  comparison branch of the experiment.
- **State and testing** — In-memory run-local counters and events. Offline
  HTTP fixtures drive both SDKs and verify actual client request counts.
- **Constraints** — Four model attempts maximum. Up to one catalog execution
  on each eligible turn. One attempt per request, existing provider timeout,
  and no calls for auxiliary model tasks.

## Constitution Check

| Principle | Design check |
| --- | --- |
| Use-case-driven scope | One catalog task, one framework experiment, and a concrete comparison of responsibilities. |
| Modular design | Keep comparison and reporting in experiments and use the existing catalog and direct execution loop. |
| Testable contracts | Replay identical provider responses with fresh clients and fixtures. Check counts at the HTTP boundary. |
| Security and reliability | Validate before dispatch, cap requests and tool execution, and omit credentials and raw provider data from traces. |
| Observable evolution | Report safe event categories and counts, keep framework dependencies optional, and disable external tracing. |

The design passes these gates. The optional LangChain dependencies are part
of the plan approval. No constitution exceptions.

## Execution Design

- **Direct SDK path** — Invoke the existing `run_agent` and `GroqTurn`.
  Wrap model invocation and the catalog callable only to record comparison
  events and counts. Capture rejection and failure data from actual typed
  tool feedback, using the originating turn number. Preserve existing CLI
  exceptions and output.
- **LangChain path** — Let `create_agent` coordinate model and tool nodes.
  Count at `wrap_model_call` immediately before the single handler call.
  An `after_model` gate inspects the whole batch before dispatch. It blocks
  a fourth-turn tool request or appends safe error messages and resumes the
  graph for an earlier invalid batch. A valid batch reaches the registered
  read-only tool through normal LangChain routing.
- **Shared behavior** — Use the same catalog callable, prompt, validation
  rules, and stop policy. Extract only pure validation logic if needed to
  give both paths the same checks. Count actual catalog invocations, including
  failed attempts, at the callable boundary. Keep traces local.
- **Reporting** — Derive outcomes and events from execution, not the fixture's
  expected values. Compare the report with those expected values only during
  verification. Display requests, lookups, final status, and the event order
  for both paths.

## Project Structure

### Documentation

[Research](research.md), [data model](data-model.md),
[experiment contract](contracts/experiment.md), and [validation guide](quickstart.md).

### Proposed source layout

| Path | Planned responsibility |
| --- | --- |
| `experiments/sdk_langchain_comparison.py` | Experiment entry point, two comparison paths, reporting, and optional live example. |
| `experiments/sdk_langchain_fixtures.py` | Scripted provider responses and expected outcomes, kept separate from observed results. |
| `experiments/test_sdk_langchain_comparison.py` | Acceptance tests with actual SDK clients and offline transport. |
| `pyproject.toml`, `uv.lock` | Non-default experiment group and locked resolution. |
| `docs/learning/` | Walkthrough, responsibility map, and learning exercises tied to observed results. |

## Verification

Run the five primary comparisons and edge cases from the spec. Verify
recorded model attempts against captured HTTP requests, including the first
request returning an error. Test mixed and invalid tool batches, callback
counts, separate run state, fourth-turn tool suppression and success, and
text and JSON CLI regressions. Verify the base environment and the optional
group separately. If credentials are available, run the opt-in live success
case for both paths and report quota or provider failures if observed.
