# Implementation plan: Research from supplied sources

**Status** — Approved and implemented  
**Specification** — [Research from supplied sources](spec.md)

## Summary

Add `agenthub research`. It turns a question and one to three user-selected
public URLs into a short Markdown report. The CLI fetches pages in input order,
extracts bounded text, sends one synthesis request to the configured Groq model,
and checks each proposed quotation before printing the report.

**Scope decision** — Deliver this product slice before the orchestration
milestone in the [roadmap](../../docs/roadmap.md). It demonstrates the
question-to-report path using sources supplied by the user. Search, orchestration,
PDF support, and a separate quality review belong to later features.

## Technical context

Use Python 3.12, the standard library for fetching and extracting text, and the
existing OpenAI SDK configuration for Groq `openai/gpt-oss-20b`. Keep the run
state in memory. Limit input to three source options and 2,000 characters for
the question, with up to three redirects, 1 MiB of response body, and 8,000
characters of extracted text per source. Use a 20-second network I/O budget per
source across redirects, and document system DNS resolution separately. Make
one model call with the existing provider timeout and retries disabled.

## Constitution check

| Principle | Design check |
| --- | --- |
| Use-case-driven scope | The new command produces one useful report from sources the user chooses. |
| Modular design | The CLI owns exit codes and streams. The workflow owns sequencing and validation. Fetching and Groq integration each handle their own external boundary. |
| Testable contracts | Stub fetching and model synthesis in CLI acceptance tests. Stub DNS and transport in source-policy tests. Exercise existing `run` modes offline. |
| Security and reliability | The application controls outbound page requests and verifies citations. Apply the destination policy at every hop, bound I/O, and pass extracted text to the model as data without tools. |
| Observable evolution | Report skipped sources on stderr. Keep stdout empty on failure. Reuse the current provider and dependencies. |

The owner approved the CLI contract, outbound fetch boundary, and delivery order
before implementation.

## Implementation and verification

1. Add command parsing and preflight validation in `src/agenthub/cli.py`.
2. Introduce a source reader with independent URL policy, bounded HTTP
   transport and HTML/plain-text extraction. The request and redirect policy
   must pass offline tests before live validation.
3. Implement the research workflow and Groq synthesis adapter. Give the model
   source IDs and bounded text. Verify status, citations and literal quotations
   locally, then render the Markdown in one write.
4. Verify [the command contract](contracts/cli.md) and [acceptance examples](quickstart.md).
   Run the README quality checks. Add a walkthrough using one real report and
   one source failure after implementation.

Design details are in [research decisions](research.md) and the
[data model](data-model.md).
