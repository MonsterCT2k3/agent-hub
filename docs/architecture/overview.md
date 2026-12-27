# Architecture overview

## Implemented in Phase 0

AgentHub is an installable Python package with one CLI entry point. The
`[project.scripts]` declaration in [pyproject.toml](../../pyproject.toml) links
the installed `agenthub` command to `agenthub.cli:main`. The function reads
arguments with `argparse` and uses installed distribution metadata as the
version source. Help and version go to stdout. Argument errors go to stderr.
Help and version work without provider credentials.

Tests exercise the CLI contract in process, while a local smoke test through
`uv run agenthub` verifies the installed entry point.

## Implemented in the first Phase 1 slice

`agenthub run` starts one in-memory run with a four-request budget. The
[agent loop](../../src/agenthub/single_agent.py) validates proposed tool calls
and can execute one read-only catalog lookup per eligible turn. The
[Groq adapter](../../src/agenthub/groq.py) sends Chat Completions API requests
through the OpenAI SDK and associates tool outcomes with their tool-call IDs.
Provider-format history stays scoped to the invocation. See the
[execution walkthrough](../learning/single-agent-loop.md).

## Implemented for research from supplied sources

`agenthub research` runs an application workflow that reads up to three
supplied URLs concurrently using `concurrent.futures.ThreadPoolExecutor`. The
[source reader](../../src/agenthub/research_sources.py) checks each public
destination and redirect independently per worker, bounds response reads, and
extracts text. The [workflow](../../src/agenthub/research.py) assigns stable
run-local IDs (`S1`–`S3`) from deduplicated input order, emits start and
completion progress on the main thread via `as_completed`, sends one synthesis
request in input order after all reads finish, and verifies source IDs and
quotations before the CLI renders Markdown.
[The Groq synthesis adapter](../../src/agenthub/groq_research.py) handles the
structured synthesis call. See
[ADR 0006](../adr/0006-research-from-supplied-sources.md) and
[parallel source reading](../../specs/005-parallel-research/plan.md).

With `--pause` or `--resume RUN_ID`, `agenthub research` runs through
[research checkpoints](../../src/agenthub/research_checkpoints.py), a three-node
LangGraph `StateGraph` (`fetch_sources` → `review_sources` using `interrupt()`
→ `synthesize`) backed by `SqliteSaver` in
`$XDG_STATE_HOME/agenthub/checkpoints/checkpoints.sqlite`. Resumed and retried
runs reuse persisted source text without re-fetching URLs. See
[ADR 0007](../adr/0007-research-checkpoints-langgraph-sqlite.md).

## Target logical boundaries

| Boundary | Responsibility |
| --- | --- |
| Interface | CLI, API, web UI, and external triggers. |
| Application | Use-case-specific workflows for research, analysis, documents, software engineering, and automation. |
| Orchestration | Planning, graph execution, routing, worker delegation, aggregation, and approval interrupts. |
| Agent core | Agent definitions, lifecycle, model selection, and bounded execution. |
| Capability | Tool execution, approved code sandboxes, MCP, A2A, and external service integrations. |
| Knowledge and context | Retrieval, memory, context assembly, isolation, and token budgeting. |
| Infrastructure | Provider clients, configuration, persistence, queues, and storage. |
| Cross-cutting | Observability, permissions, evaluation, reliability, errors, and cost. |

The modular monolith grows from a direct SDK single-agent loop to a LangGraph
application. Extract shared contracts once use cases expose common requirements.
Externalize individual components only when an approved remote-execution need
justifies the operational cost. See [ADR 0001](../adr/0001-modular-monolith.md)
and [ADR 0004](../adr/0004-progressive-framework-adoption.md).
