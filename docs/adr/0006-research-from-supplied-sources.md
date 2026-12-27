# ADR 0006 — Deliver research from supplied URLs before orchestration

## Status

Accepted by the project owner.

## Decision

Ship `agenthub research` as a sequential CLI workflow ahead of the Phase 2
orchestration milestone. Accept one to three public URLs from the user. Read
sources in input order, call the existing Groq model once, verify the cited
source IDs and exact quotations, and write one Markdown report.

The application owns all page requests. It connects only to vetted public
addresses, rechecks every redirect, and verifies HTTPS using the URL hostname.
The model receives the question, local source IDs, and extracted text. See the
[implementation plan](../../specs/004-research-from-sources/plan.md) for limits.

## Rationale and trade-offs

This slice gives the project a usable research workflow and concrete evidence
contracts before introducing orchestration. A sequential workflow keeps error
handling visible. The selected HTML and text reader depends on public pages that
serve readable content directly. Citation checks establish the origin and
wording of quotations. Reviewing whether the findings follow from them is a
separate task.

The Phase 2 and Phase 3 milestones still cover graph execution, search, and a
quality review. A future integration can reuse these workflow boundaries.
