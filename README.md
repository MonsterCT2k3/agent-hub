# AgentHub

AgentHub is an extensible platform for multi-agent orchestration and automation.
The CLI can run a bounded single-agent conversation with one read-only tool.
The first complete application on the roadmap is a Deep Research Assistant.

## Local setup

Use a Linux-compatible environment with Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --locked
uv run --locked agenthub --help
uv run --locked agenthub --version
```

An empty invocation displays help. An unknown argument exits with status 2 and
writes a usage error to stderr.

## Run the single agent

Copy `.env.example` to `.env` if it does not already exist. Set `GROQ_API_KEY`
in `.env` using your [Groq API key](https://console.groq.com/keys). Git ignores
the local file. Pass it to uv when running either command.

```bash
uv run --locked --env-file .env agenthub run "Use lookup_topic with topic AgentHub and summarize the result."
```

The command uses `openai/gpt-oss-20b` and has a four-turn limit.
Progress appears on stderr and the final answer appears on stdout. Help,
version, and offline tests run without an API key. See the
[validation guide](specs/001-single-agent-cli/quickstart.md).

Use `--json` when the answer needs to be traceable to one catalog entry:

```bash
uv run --locked --env-file .env agenthub run --json "Use lookup_topic with topic AgentHub and answer using that entry."
```

The agent validates the model's choice against successful lookups from that
run. A grounded result quotes the selected entry in `answer` and `evidence`.
A valid insufficient-evidence decision produces JSON with exit status 1.
An invalid decision produces a diagnostic on stderr and exit status 1.
See the [structured answer guide](specs/002-structured-answer/quickstart.md).

## Research a question from public URLs

With `GROQ_API_KEY` set, pass a question and one to three public HTML or text URLs:

```bash
uv run --locked --env-file .env agenthub research "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html
```

The CLI reads up to three supplied pages concurrently, reports per-source
start and completion status (`S1`–`S3`) on stderr, asks Groq once to synthesize
a report after all reads finish, and verifies that each quoted passage appears
in the submitted source text. Markdown appears on stdout. A partial report can
succeed when the remaining sources are sufficient.

See the [validation guide](specs/004-research-from-sources/quickstart.md), the
[parallel reading validation guide](specs/005-parallel-research/quickstart.md),
the [checkpointing guide](specs/006-research-checkpoints/quickstart.md), and the
[research walkthrough](docs/learning/research-from-sources.md).

Use `--pause` to inspect fetched sources before calling Groq (no API key
required for the pause step), then continue without re-fetching URLs:

```bash
uv run --locked agenthub research "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html \
  --pause
uv run --locked --env-file .env agenthub research --resume run-XXXXXXXXXXXX
```

Checkpoints are stored locally under `$XDG_STATE_HOME/agenthub/checkpoints`
(`~/.local/state/agenthub/checkpoints` by default) with `0700`/`0600`
permissions. Normal runs without `--pause` or `--resume` do not write
checkpoints.

## Compare the SDK and LangChain agent loops

The optional comparison experiment replays the same tool-calling scenarios
through both agent loops:

```bash
uv sync --locked --group comparison
uv run --locked --offline --group comparison python -m experiments.sdk_langchain_comparison
```

See the [comparison walkthrough](docs/learning/sdk-langchain-comparison.md)
for the trace and ownership of model calls, tool validation, and termination.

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

- [Product progress and learning path (Vietnamese)](docs/project-progress.md)
- [Agent instructions](AGENTS.md)
- [Project constitution](.specify/memory/constitution.md)
- [Product vision](docs/project-vision.md) and [roadmap](docs/roadmap.md)
- [Architecture overview](docs/architecture/overview.md) and [design principles](docs/architecture/design-principles.md)
- [Technology stack](docs/technology-stack.md)
- [Development workflow](docs/development/workflow.md)
- [Learning protocol](docs/learning/learning-protocol.md)
