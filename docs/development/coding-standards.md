# Coding standards

- Use modern Python 3.12 with descriptive names and type annotations at
  boundaries. Keep functions cohesive and use composition over inheritance.
- Use explicit error handling and preserve useful failure context. Prefer
  context managers for resource lifetime and use AsyncIO where work benefits
  from concurrency. Bound loops, retries, and timeouts.
- Use Pydantic when an approved feature needs runtime validation and TypedDict
  or another suitable type for graph state. Keep mutable state scoped to its
  owner or execution.
- Add structured logs as execution becomes observable. Include relevant
  execution identifiers, timing, and error categories. Exclude credentials and
  unnecessary private data.
- Use environment-based configuration when needed. Document supported settings
  in `.env.example` and keep actual credentials out of version control.
- Manage dependencies and tooling in [pyproject.toml](../../pyproject.toml).
  Verify compatibility, update `uv.lock`, and use locked installs. Check
  formatting and linting with Ruff and source and test types with Pyright.
- Write feature specifications and their requirements checklists in Vietnamese.
  Use English for source, comments, other repository documentation, and commit messages.
