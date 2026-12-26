# Learning protocol

Focus on system behavior, contracts, failure modes, and production trade-offs.
Use the implementation as the reference and explain in Vietnamese.

| Level | Expected focus |
| --- | --- |
| MUST UNDERSTAND | Execution loops, tool calls, structured outputs, state and routing, orchestration, context and memory, recovery, human approval, MCP, A2A, evaluation, and security boundaries. |
| SHOULD KNOW | Service and infrastructure responsibilities, integration and configuration, observability, CI, deployment, storage, and queues. |
| CAN DELEGATE | Routine implementation, boilerplate, styling, serialization, fixtures, and repetitive configuration. Sensitive behavior still merits review. |

For a core feature, brief the problem, mechanism, and likely failures. Review
component responsibilities, inputs, outputs, data and execution flow, state,
and design trade-offs. Obtain approval for significant decisions, capture
acceptance criteria through Spec Kit, then implement and verify.

After implementation, walk through the entry point, contracts, data changes,
state, errors, and production limitations. Highlight approximately three to
five critical snippets with file references when available. Include a way to
observe real execution, three to five bounded experiments, and about five
questions on behavior and trade-offs. During an interactive knowledge check,
let the owner answer before giving corrections.

Understanding means being able to predict normal and failure behavior, read
traces, explain architectural decisions, and propose changes. Keep routine work
brief and reserve detailed walkthroughs for core features. Track topics in
the [knowledge map](knowledge-map.md). Add reproducible experiments under
`experiments/` when a learning feature needs them.
