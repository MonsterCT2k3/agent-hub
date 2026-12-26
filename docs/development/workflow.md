# Development workflow

## Spec Kit in Codex

The repository uses Specify CLI 1.5.1 and its bundled Codex skills in
`.agents/skills/`. Open a Codex session at the repository root and invoke skills
in chat. For CLI provisioning, see the official [installation guide](https://github.github.com/spec-kit/installation.html)
and [Codex integration](https://github.github.com/spec-kit/integrations/codex.html).

1. Apply the [constitution](../../.specify/memory/constitution.md). Use
   `$speckit-constitution` for approved amendments.
2. Use `$speckit-specify` to define user scenarios, functional and quality
   requirements, scope, non-goals, failure cases, security constraints, and
   measurable acceptance criteria in `specs/<feature>/spec.md`.
3. Use `$speckit-clarify` when requirements are ambiguous.
4. Use `$speckit-plan` to describe components, contracts, data and execution
   flow, state changes, alternatives, trade-offs, and verification. Review the
   constitution check and get approvals where applicable.
5. Use `$speckit-tasks` to generate actionable tasks. Use `$speckit-analyze` if
   artifacts need a consistency review.
6. Use `$speckit-implement` once scope and significant decisions are approved.
   Verify acceptance criteria, run checks, update documentation, and record
   learning outcomes. Use `$speckit-converge` when assessment finds gaps.

Spec Kit tracks the active feature through `.specify/feature.json` or the
`SPECIFY_FEATURE_DIRECTORY` override. Select it explicitly when switching
between features. Feature directories begin with the first feature spec.

## Working modes and approvals

- **Learning mode** covers core mechanisms, decisions, observable behavior, and
  failure modes. Follow the [learning protocol](../learning/learning-protocol.md).
- **Development mode** covers approved implementation, tests, debugging, and
  focused refactoring. Use autonomous judgment for reversible routine details.
- **Review mode** checks correctness, spec compliance, architecture, security,
  reliability, performance, and maintainability. Mark optional improvements
  separately from defects.

Ask the owner before material architecture or stack changes, significant
framework dependencies, new infrastructure, incompatible public contracts,
major schema changes, scope or roadmap changes, and security boundary changes.
Destructive operations, sending private data to new services, material costs,
external publishing or deployments, pushes, and creating external resources also
require approval. Explain trade-offs and record approved significant decisions
in [ADRs](../adr/).

## Definition of done

The approved requirements and acceptance scenarios have been verified. Relevant
tests, linting, formatting, and type checks pass or applicable exceptions are
documented. Failure and security handling have been reviewed. Documentation
reflects the actual behavior and limitations. Core features have a walkthrough.
Report check failures and deferred work openly and stop at the approved scope.
