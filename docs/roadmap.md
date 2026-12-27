# Roadmap

For the owner-facing status, upcoming product milestone, and exercises in
Vietnamese, see [product progress and learning](project-progress.md).

Phase 0 and the Phase 1 CLI features are implemented. The
[single-agent CLI](../specs/001-single-agent-cli/spec.md) demonstrates a bounded
tool loop with optional [structured answers](../specs/002-structured-answer/spec.md).
A separate [LangChain experiment](../docs/learning/sdk-langchain-comparison.md)
compares the agent loops offline.

The [supplied-source research slice](../specs/004-research-from-sources/spec.md)
establishes a usable question-to-report path and citation checking with public
URLs the user chooses. Phase 2 extends it with
[parallel source reading](../specs/005-parallel-research/spec.md)
(`ThreadPoolExecutor`, stable `S1`–`S3` IDs, main-thread progress reporting) and
[checkpointing with interrupt/resume](../specs/006-research-checkpoints/spec.md)
(`LangGraph` + `SqliteSaver` across `--pause` and `--resume RUN_ID`). Further
multi-agent routing and Phase 3 Deep Research search require their own approved
specifications.

| Phase | Objective and main dependency | Milestone and acceptance condition |
| --- | --- | --- |
| 0. Project Foundation | Spec Kit, repository guidance, Python packaging, CLI, and quality tooling | Codex skills and constitution are available. The CLI installs and the local quality checks pass offline after setup. |
| 1. Single Agent Engine | Foundation plus one approved provider and its SDK | CLI runs a bounded tool-assisted task with validated arguments, structured output, and observable termination and failures. Compare the direct SDK loop with LangChain. |
| 2. Multi-Agent Orchestration | Single-agent execution plus LangGraph | An observable graph routes work, runs workers in parallel, aggregates results, and demonstrates checkpointing and interrupt/resume. |
| 3. Deep Research | Orchestration plus an approved search integration | A user can request research and receive a Markdown report with traceable citations and a quality review. Add PDF when appropriate. |
| 4. Knowledge and Context Engine | Research use case plus document ingestion and approved persistence | A workflow retrieves relevant private knowledge and manages scoped context with persistent checkpoints. |
| 5. Extensible Agent Platform | Validated use cases and concrete reuse needs | Register agents, tools, and workflows with validated configuration and minimal changes to unrelated modules. |
| 6. MCP Integration | Explicit tool contracts and permission enforcement | Discover and invoke approved MCP capabilities and handle an unavailable server. |
| 7. Multi-Purpose Applications | Shared platform contracts | Data analysis, document intelligence, and software engineering demonstrate reuse through approved workflows. |
| 8. Distributed Agents and A2A | A demonstrated remote execution need | Delegate to one remote A2A-compatible agent and verify cancellation, idempotency, and failure handling. |
| 9. Web Workspace and Workflow Studio | Stable backend workflow contracts | Users can configure, run, and inspect validated workflows through the web workspace. |
| 10. Autonomous Automation | Approved workflow contracts and durable execution | A schedule or event triggers a workflow with limits, recovery, cancellation, and applicable approval policies. |
| 11. Production and Enterprise Readiness | Representative workloads and operational requirements | Verify reliability, security, scale, recovery, and operational visibility against approved targets. |

The first Phase 1 slice uses one provider and a local read-only catalog.
Streaming, general structured outputs, and multi-agent orchestration are
planned separately.
