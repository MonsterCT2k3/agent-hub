# AgentHub

AgentHub is an extensible platform for multi-agent orchestration and automation.
Phase 0 provides a Python package, a CLI for help and version information, and the
development workflow. The first complete application on the roadmap is a Deep
Research Assistant.

## Local setup

Use a Linux-compatible environment with Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked
uv run --locked agenthub --help
uv run --locked agenthub --version
```

An empty invocation displays help. An unknown argument exits with status 2 and
writes a usage error to stderr. The CLI requires no credentials or services.

## Quality checks

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pyright
uv run --locked pytest
```

Run `uv run --locked ruff format .` to apply formatting. GitHub Actions uses
the same checks.

## Project documentation

- [Agent instructions](AGENTS.md)
- [Project constitution](.specify/memory/constitution.md)
- [Product vision](docs/project-vision.md) and [roadmap](docs/roadmap.md)
- [Architecture overview](docs/architecture/overview.md) and [design principles](docs/architecture/design-principles.md)
- [Technology stack](docs/technology-stack.md)
- [Development workflow](docs/development/workflow.md)
- [Learning protocol](docs/learning/learning-protocol.md)
