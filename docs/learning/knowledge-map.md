# Knowledge map

Status records learning activity. Project implementation and personal mastery
can progress independently.

| Phase | Topic | Expected understanding | Status |
| --- | --- | --- | --- |
| 0 | Spec Kit, package and CLI entry point, quality gates | Explain how specs guide implementation and how installed commands and checks run. | Foundation available for review |
| 1 | LLM SDK, messages, tools, structured outputs, streaming and budgets | Trace bounded execution and distinguish model decisions from verified tool evidence. | [Bounded loop](single-agent-loop.md), [structured answers](single-agent-loop.md#structured-answer-mode), and [LangChain comparison](sdk-langchain-comparison.md) available for review |
| 2 | LangGraph, routing, reducers, supervisor and workers, checkpoints | Predict parallel updates, recovery, and interrupt/resume behavior. | [Parallel source reading](../../specs/005-parallel-research/plan.md) and [LangGraph checkpoints](../../specs/006-research-checkpoints/plan.md) implemented; ready for review |
| 3 | Research, provenance, citations and evaluation | Assess evidence quality and explain synthesis and evaluation trade-offs. | Planned |
| 4–5 | Context engineering, RAG, memory and extensible contracts | Explain retrieval and state lifecycles, isolation, and reuse boundaries. | Planned |
| 6 | MCP lifecycle, capabilities, transport and permissions | Explain discovery, authorization, and validation of tool I/O. | Planned |
| 7 | Sandboxed analysis, multimodal extraction and repository workflows | Identify trust boundaries, validation, and artifact contracts. | Planned |
| 8 | A2A discovery and task lifecycle | Explain remote failures, cancellation, idempotency, and artifacts. | Planned |
| 9–11 | Web execution, automation, observability and hardening | Reason about operation, regression evaluation, scale, and recovery. | Planned |
