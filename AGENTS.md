# AgentHub repository instructions

AgentHub is a CLI-first platform for extensible agent orchestration and automation.
Use the [roadmap](docs/roadmap.md) for project status and phase boundaries. Deep
Research is the first complete application.

- Use GitHub Spec Kit for significant features. Follow the
  [development workflow](docs/development/workflow.md) and the
  [constitution](.specify/memory/constitution.md). Keep each change within the
  approved phase and feature scope.
- Start with a modular monolith and explicit contracts. Introduce abstractions
  and dependencies for concrete use cases. See the
  [architecture overview](docs/architecture/overview.md),
  [design principles](docs/architecture/design-principles.md), and
  [approved stack](docs/technology-stack.md).
- Carry out implementation, tests, debugging, and focused refactoring autonomously.
  Obtain owner approval for significant changes to architecture, dependencies,
  infrastructure, public contracts, data schemas, security boundaries, or scope.
  The [workflow](docs/development/workflow.md) lists sensitive external and
  destructive actions that also require approval.
- Use Python 3.12, uv, and the `src/` layout. Follow the
  [coding standards](docs/development/coding-standards.md) and
  [testing strategy](docs/development/testing-strategy.md). Keep default tests offline.
  Run the [quality checks](README.md#quality-checks) and report actual outcomes.
- Use English for repository artifacts and Vietnamese for owner-facing
  explanations, updates, trade-offs, and learning discussions. For core
  features, follow the [learning protocol](docs/learning/learning-protocol.md)
  and relate explanations to actual behavior.
- Apply explicit owner instructions first, then the constitution, applicable
  repository instructions, approved ADRs, approved specs and plans, documented
  conventions, and current implementation. Surface conflicts before making
  incompatible changes.

See the [project vision](docs/project-vision.md) for goals and non-goals.
