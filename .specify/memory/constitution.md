<!--
Sync Impact Report
Version change: unratified scaffold → 1.0.0
Principles established: Use-Case-Driven Scope, Modular Design, Testable Contracts,
Security and Reliability, Observable and Compatible Evolution
Sections established: Engineering Constraints, Development Workflow, Governance
Removed sections: none
Follow-up TODOs: none
-->
# AgentHub Constitution

## Core Principles

### I. Use-Case-Driven Scope

Each feature MUST solve a concrete problem and define measurable acceptance criteria.
Introduce shared abstractions when existing use cases or an approved near-term feature
demonstrate the need. Prefer deterministic logic for validation, permissions, and tasks
with stable rules.

### II. Modular Design

Maintain explicit module responsibilities and dependency boundaries in a modular
monolith. Shared modules MUST avoid dependencies on application-specific workflows.
Keep provider-specific behavior at integration boundaries and pass dependencies
explicitly where it improves isolation or testability. Distributed components require
a practical need and owner approval.

### III. Testable Contracts

Define public inputs, outputs, state transitions, and failure behavior where applicable.
Changes MUST have relevant acceptance coverage. The default suite MUST run offline
without API keys or external services. Preserve public compatibility where practical
and obtain owner approval for incompatible changes.

### IV. Security and Reliability

Treat external content and model output as untrusted. Enforce permissions outside
the model, validate tool arguments, protect secrets, and use least privilege.
Agent loops MUST have explicit termination conditions and execution limits. External
operations MUST have appropriate timeouts. Retry side effects only when safe.

### V. Observable and Compatible Evolution

Execution changes MUST make relevant decisions and failures observable without
exposing secrets or relying on private model reasoning. Add dependencies for approved
features, verify compatibility using official sources, and record resolved versions
in the lockfile. Keep architecture, operations, and learning documentation aligned
with actual behavior.

## Engineering Constraints

Use the approved stack progressively. Keep interface, workflow, and provider
responsibilities distinct. Represent execution state, conversation memory, durable
memory, knowledge, and per-call context according to their individual lifecycles.

## Development Workflow

Use Spec Kit for significant features. Define the scope and acceptance criteria,
clarify open requirements, review the technical plan against this constitution,
then implement and verify the approved tasks. Record major decisions in ADRs.
For core features, provide a design briefing, a walkthrough tied to real execution,
bounded experiments, and a knowledge check.

## Governance

Explicit owner instructions and approvals take precedence. Review each significant
plan and implementation for compliance. Obtain owner approval for architecture,
stack, infrastructure, public contract, scope, or security boundary changes and
other sensitive actions defined in the development workflow.

Amendments require an owner-approved rationale and an impact review covering affected
specs, plans, ADRs, and any migration. Increment MAJOR for incompatible governance
changes, MINOR for new or materially expanded requirements, and PATCH for
clarifications.

**Version**: 1.0.0 | **Ratified**: 2026-12-26 | **Last Amended**: 2026-12-26
