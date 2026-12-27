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
- Write feature specifications (`specs/**/spec.md`) and their requirements
  checklists in Vietnamese. Keep requirement identifiers such as `FR-001` and
  `SC-001`. Use English for other repository artifacts and Vietnamese for
  owner-facing explanations, updates, trade-offs, and learning discussions. For core
  features, follow the [learning protocol](docs/learning/learning-protocol.md)
  and relate explanations to actual behavior.
- At the end of each feature milestone or handoff, proactively tell the owner
  what to read, what to try, and what to do or decide next. Link to the specific
  sections or code and keep routine handoffs brief. Use the format in the
  [learning protocol](docs/learning/learning-protocol.md#owner-handoff).
- Lead product handoffs with one concrete example in Vietnamese showing what
  the user enters, what AgentHub does, and what the user receives. Mark
  proposed and verified behavior clearly. Explain code or framework details
  through that example. Continue routine steps within approved scope.
- Update the owner-facing [product progress and learning page](docs/project-progress.md)
  at feature milestones. Record what works, how it was verified, and one way
  for the owner to learn the next concept from observable behavior.
- Apply explicit owner instructions first, then the constitution, applicable
  repository instructions, approved ADRs, approved specs and plans, documented
  conventions, and current implementation. Surface conflicts before making
  incompatible changes.

See the [project vision](docs/project-vision.md) for goals and non-goals.
