# Tasks: Research from supplied sources

## Setup

- [X] T001 Verify the approved design, Python environment, and ignore rules in `pyproject.toml` and `.gitignore`.

## Foundation

- [X] T002 Cover the destination policy, redirect checks, transport limits, and text extraction offline in `tests/unit/test_research_sources.py`.
- [X] T003 Implement the application-owned source reader in `src/agenthub/research_sources.py`. Apply [the data model](data-model.md) for Source outcome.requested URL, Source outcome.failure reason, Source outcome.final validated URL, and Source outcome.extracted text.

## US1: Receive a report with verifiable citations

- [X] T004 [US1] Write offline CLI acceptance and provider contract tests in `tests/integration/test_research.py`.
- [X] T005 [US1] Implement the research workflow in `src/agenthub/research.py`. Apply [the data model](data-model.md) for Research request.question, Research request.URL arguments, Source outcome.run-local ID, Synthesis result.status, Synthesis result.answer, Synthesis result.findings, Citation.source ID, Citation.quotation, and Report.answer, Report.findings and Report.cited sources.
- [X] T006 [US1] Implement one strict Groq synthesis request in `src/agenthub/groq_research.py` and connect it to `src/agenthub/cli.py`.
- [X] T007 [US1] Verify the command and failure semantics in `tests/integration/test_research.py`.

## Delivery

- [X] T008 Update `README.md`, `docs/roadmap.md`, `docs/project-progress.md`, the approved decision in `docs/adr/`, and the walkthrough in `docs/learning/`.
- [X] T009 Run the quality checks from `README.md` and check the live or offline example in `specs/004-research-from-sources/quickstart.md`.

## Order

T002 precedes T003. T004 precedes T005–T007. The source tests and CLI acceptance
tests can be drafted independently. Verify one complete source-to-report path
before checking partial failure and citation rejection, then deliver the docs.

## Verification record

- Default offline suite: 87 passed. Ruff format and lint passed. Pyright
  reported zero errors.
- The installed CLI displayed research help and returned exit 2 for a
  non-HTTP input.
- A run through the CLI fetched both Python documentation pages in the live
  example. With a deterministic synthesis response, it verified both
  quotations and emitted one Markdown report with both source URLs.
- The Groq transport contract passed using a mock HTTP endpoint. A live Groq
  synthesis was unavailable because `GROQ_API_KEY` was absent from the running
  environment.
