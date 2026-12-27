"""Command-line entry point for AgentHub."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from importlib.metadata import version

from openai import OpenAI

from agenthub.groq import BASE_URL, TIMEOUT_SECONDS, GroqTurn
from agenthub.groq_research import synthesize_research
from agenthub.research import (
    ResearchError,
    ResearchRequest,
    render_report,
    research_request,
    run_research,
)
from agenthub.research_checkpoints import (
    InvalidRunIdError,
    format_pause_summary,
    pause_research,
    resume_research,
    validate_run_id,
)
from agenthub.research_sources import SourceError, fetch_source
from agenthub.single_agent import (
    AgentError,
    lookup_topic,
    run_agent,
    run_structured_agent,
)


def main(argv: list[str] | None = None) -> int:
    """Parse command-line arguments and run the requested command."""
    parser = argparse.ArgumentParser(
        prog="agenthub",
        description="Extensible Multi-Agent Orchestration & Automation Platform",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('agenthub')}",
    )
    commands = parser.add_subparsers(dest="command")
    run_parser = commands.add_parser("run", help="Run the single agent on one request")
    run_parser.add_argument(
        "--json", action="store_true", help="Return one catalog-backed JSON result"
    )
    run_parser.add_argument("request", help="A natural-language request")
    research_parser = commands.add_parser(
        "research", help="Research a question using public sources"
    )
    research_parser.add_argument(
        "question", nargs="?", help="A question to answer from the sources"
    )
    research_parser.add_argument(
        "--source",
        action="append",
        default=None,
        metavar="URL",
        help="Public source URL (up to three)",
    )
    research_parser.add_argument(
        "--pause",
        action="store_true",
        help="Fetch sources, save a checkpoint, and pause before synthesis",
    )
    research_parser.add_argument(
        "--resume",
        metavar="RUN_ID",
        default=None,
        help="Resume a paused or failed research run without re-fetching URLs",
    )
    arguments = parser.parse_args(argv)
    if arguments.command is None:
        parser.print_help()
        return 0

    if arguments.command == "research":
        if arguments.resume is not None:
            if (
                arguments.question is not None
                or arguments.source is not None
                or arguments.pause
            ):
                research_parser.error(
                    "--resume cannot be combined with question, --source, or --pause."
                )
            try:
                run_id = validate_run_id(arguments.resume)
            except InvalidRunIdError as error:
                research_parser.error(str(error))
            return _resume_research(run_id)

        if arguments.question is None or arguments.source is None:
            research_parser.error("provide a question and at least one --source URL.")
        try:
            request_for_research = research_request(
                arguments.question, arguments.source
            )
        except SourceError as error:
            research_parser.error(str(error))
        if arguments.pause:
            return _pause_research(request_for_research)
        return _research(request_for_research)

    request: str = arguments.request.strip()
    if not request:
        run_parser.error("request must be nonblank")
    return _run(request, structured=arguments.json)


def _run(request: str, *, structured: bool = False) -> int:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        print("Set GROQ_API_KEY before running the agent.", file=sys.stderr)
        return 1

    def report(message: str) -> None:
        print(message, file=sys.stderr)

    try:
        with OpenAI(
            api_key=key, base_url=BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=0
        ) as client:
            if structured:
                result = run_structured_agent(
                    GroqTurn(client, request, structured=True), lookup_topic, report
                )
                print(json.dumps(asdict(result), ensure_ascii=False))
                if result.status == "insufficient_evidence":
                    report("Insufficient evidence to answer from the catalog.")
                    return 1
                return 0
            answer = run_agent(GroqTurn(client, request), lookup_topic, report)
    except AgentError as error:
        report(str(error))
        return 1

    print(answer)
    return 0


def _research(request: ResearchRequest) -> int:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        print("Set GROQ_API_KEY before running research.", file=sys.stderr)
        return 1

    def report(message: str) -> None:
        print(message, file=sys.stderr)

    try:
        with OpenAI(
            api_key=key, base_url=BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=0
        ) as client:
            result = run_research(
                request,
                fetch_source,
                lambda question, sources: synthesize_research(
                    client, question, sources
                ),
                report,
            )
    except ResearchError as error:
        report(str(error))
        return 1

    print(render_report(result))
    return 0


def _pause_research(request: ResearchRequest) -> int:
    def report(message: str) -> None:
        print(message, file=sys.stderr)

    try:
        summary = pause_research(request, fetch_source, report)
    except ResearchError as error:
        report(str(error))
        return 1

    print(format_pause_summary(summary))
    return 0


def _resume_research(run_id: str) -> int:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        print("Set GROQ_API_KEY before resuming research.", file=sys.stderr)
        return 1

    def report(message: str) -> None:
        print(message, file=sys.stderr)

    try:
        with OpenAI(
            api_key=key, base_url=BASE_URL, timeout=TIMEOUT_SECONDS, max_retries=0
        ) as client:
            result = resume_research(
                run_id,
                lambda question, sources: synthesize_research(
                    client, question, sources
                ),
                report,
            )
    except ResearchError as error:
        report(str(error))
        return 1

    print(render_report(result))
    return 0
