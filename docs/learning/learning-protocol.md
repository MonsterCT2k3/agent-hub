# Learning protocol

Focus on system behavior, contracts, failure modes, and production trade-offs.
Use the implementation as the reference and explain in Vietnamese.
Use the [owner learning guide](ai-assisted-engineering.md) for short sessions
that move from a concrete run to prediction, verification, and transfer.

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

## Owner handoff

For product features, start with the user-visible journey in plain Vietnamese.
Show one real input and observed output when the feature can run. Before
implementation, label the same example as proposed. Explain the one decision
or concept that matters for the example, then link to the relevant detail.

End a feature milestone or handoff with three items in Vietnamese:

1. **Đọc gì** — Point to the one to three sections or code locations the
   owner should review and name the question each one helps answer.
2. **Thử gì** — Give one concrete review action or runnable example and
   its expected outcome. State any prerequisite or unverified result.
3. **Tiếp theo** — State the next action and who owns it. If the owner needs
   to approve or decide something, name the decision and provide a short
   example reply. Carry out the next authorized in-scope action directly.

| Milestone | Owner's focus |
| --- | --- |
| Specification ready | Review assumptions and acceptance scenarios. Flag any behavior to change before planning. |
| Plan ready | Review the execution flow and material trade-offs. Decide any open architecture, provider, or scope question. |
| Implementation ready | Run one representative scenario, trace the result through the linked code, and review any outstanding verification. |
| Acceptance complete | Review the outcome and the next proposed feature. A new phase starts with owner approval. |

Use a short handoff for routine changes. For core features, link the full
walkthrough and use one representative experiment as the starting point.
Knowledge checks support learning and are optional unless the owner asks
to make them a gate. Existing approval and acceptance rules apply.

Understanding means being able to predict normal and failure behavior, read
traces, explain architectural decisions, and propose changes. Keep routine work
brief and reserve detailed walkthroughs for core features. Track topics in
the [knowledge map](knowledge-map.md). Add reproducible experiments under
`experiments/` when a learning feature needs them.
