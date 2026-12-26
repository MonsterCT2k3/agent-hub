# Architecture overview

## Implemented in Phase 0

AgentHub is an installable Python package with one CLI entry point. The
`[project.scripts]` declaration in [pyproject.toml](../../pyproject.toml) links
the installed `agenthub` command to `agenthub.cli:main`. The function reads
arguments with `argparse` and uses installed distribution metadata as the
version source. Help and version go to stdout. Argument errors go to stderr.
The CLI has no execution state or external service dependencies.

Tests exercise the CLI contract in process, while a local smoke test through
`uv run agenthub` verifies the installed entry point.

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
