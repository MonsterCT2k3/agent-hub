# Technology stack

| Adoption | Technology | Rationale |
| --- | --- | --- |
| Phase 0 | Python 3.12, uv, `pyproject.toml`, `uv.lock`, Hatchling | Ship an installable package and a reproducible development environment. The package metadata targets Python 3.12.x. |
| Phase 0 | Standard-library `argparse` | Help, version, and argument parsing with zero runtime dependencies. |
| Phase 0 | Pytest, Ruff, Pyright, GitHub Actions | Offline tests, formatting, linting, strict application type checking, and automated checks. |
| Phase 0 | GitHub Spec Kit and Codex | Maintain specifications, plans, and execution tasks using the bundled integration skills. |
| Phase 1, first slice | OpenAI Python SDK, Groq, GPT-OSS 20B | Observe a bounded single-agent loop with the approved provider and a fixed model. |
| Phase 1 comparison | LangChain, ChatGroq, scoped LangSmith tracing control, HTTPX | Run both agent loops against identical offline responses. The experiment uses the non-default `comparison` group. |
| Phase 2 (implemented) | LangGraph (`langgraph>=1.3.6`), `langgraph-checkpoint-sqlite>=3.2.0` (`SqliteSaver`) | Orchestrate `--pause` and `--resume RUN_ID` checkpoints with `interrupt()` and `Command(resume=...)`. |
| Phase 2 and later work | Pydantic at validation boundaries | Introduce framework capabilities as approved features require them. |
| Phases 3–5 | Local filesystem artifacts, PostgreSQL, SQLAlchemy, Alembic, pgvector | Support research outputs, durable data, and retrieval when required by approved features. |
| Phases 6 and 8 | Official MCP and A2A SDKs | Standardize external capabilities and remote delegation as their use cases arrive. |
| Phase 9 | FastAPI, SSE where appropriate, Next.js, TypeScript, Tailwind CSS, shadcn/ui, React Flow | Add APIs, progress streaming, and a workflow workspace on top of tested application contracts. |
| As needed | Redis, S3-compatible storage, Docker Compose, LangSmith, OpenTelemetry | Adopt queues, caching, object storage, deployment, and telemetry when measurements or approved requirements justify them. |

Check official APIs and supported versions before adding a dependency. Update
`uv.lock` with project dependency changes and use `uv sync --locked` for repeatable
installation. Pyright uses Node.js, which its Python wrapper can bootstrap if a
compatible Node.js is unavailable. Dependency setup may require network access.
