"""Command-line entry point for AgentHub."""

import argparse
from importlib.metadata import version


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and show help on an empty invocation."""
    parser = argparse.ArgumentParser(
        prog="agenthub",
        description="Extensible Multi-Agent Orchestration & Automation Platform",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {version('agenthub')}",
    )
    parser.parse_args(argv)
    parser.print_help()
    return 0
