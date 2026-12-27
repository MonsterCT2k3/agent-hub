"""LangGraph + SQLite checkpointing for pausing and resuming research runs."""

import os
import re
import secrets
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph  # pyright: ignore[reportMissingTypeStubs]
from langgraph.types import Command, interrupt

from agenthub.research import (
    MAX_QUESTION_CHARS,
    MAX_SOURCES,
    Report,
    ResearchError,
    ResearchRequest,
    ResearchSource,
    SourceSlotResult,
    fetch_sources_parallel,
    verify_report,
)
from agenthub.research_sources import MAX_TEXT_CHARS, SourcePage, SourceURL

CHECKPOINT_DB_NAME = "checkpoints.sqlite"
RUN_ID_PATTERN = re.compile(r"^run-[0-9a-f]{12}\Z")
_VALID_STATUSES = {"awaiting_approval", "synthesis_failed", "completed"}
_CHECKPOINT_KEYS = {
    "run_id",
    "question",
    "status",
    "slots",
    "last_error",
    "created_at",
    "updated_at",
}

CheckpointStatus = Literal[
    "awaiting_approval", "synthesis_failed", "completed", "no_usable_sources"
]


class InvalidRunIdError(ValueError):
    """A run ID did not match the required format."""


class _ResearchGraphState(TypedDict):
    run_id: str
    question: str
    status: str
    slots: list[dict[str, object]]
    last_error: str | None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SourceSummary:
    index: int
    source_id: str
    outcome: Literal["read", "skipped"]
    authority: str
    char_count: int
    final_url: str | None = None
    skip_reason: str | None = None


@dataclass(frozen=True)
class CheckpointSummary:
    run_id: str
    status: Literal["awaiting_approval"]
    question: str
    sources: tuple[SourceSummary, ...]


def validate_run_id(value: str) -> str:
    """Ensure a user-supplied run ID cannot traverse paths or inject syntax."""
    if not RUN_ID_PATTERN.fullmatch(value):
        raise InvalidRunIdError(
            "invalid run ID: expected format run-<12 lowercase hex characters>."
        )
    return value


def default_checkpoint_dir() -> Path:
    """Return the per-user XDG state directory for research checkpoints."""
    xdg = os.environ.get("XDG_STATE_HOME", "")
    base = (
        Path(xdg)
        if xdg and Path(xdg).is_absolute()
        else Path.home() / ".local" / "state"
    )
    return base / "agenthub" / "checkpoints"


def format_pause_summary(summary: CheckpointSummary) -> str:
    """Render the source-review summary displayed when a run pauses."""
    lines = [
        f"Run ID: {summary.run_id}",
        f"Status: {summary.status}",
        f"Question: {summary.question}",
        "Sources:",
    ]
    for source in summary.sources:
        if source.outcome == "read" and source.final_url is not None:
            lines.append(
                f"- [{source.source_id}] read ({source.char_count} chars) "
                f"{source.final_url}"
            )
        else:
            lines.append(
                f"- [{source.source_id}] skipped ({source.authority}): "
                f"{source.skip_reason or 'unusable source'}"
            )
    lines.append(f"Resume: agenthub research --resume {summary.run_id}")
    return "\n".join(lines)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _slot_to_record(slot: SourceSlotResult) -> dict[str, object]:
    if slot.page is not None:
        return {
            "index": slot.index,
            "source_id": slot.source_id,
            "outcome": "read",
            "authority": slot.authority,
            "final_url": slot.page.url,
            "char_count": len(slot.page.text),
            "text": slot.page.text,
            "skip_reason": None,
        }
    return {
        "index": slot.index,
        "source_id": slot.source_id,
        "outcome": "skipped",
        "authority": slot.authority,
        "final_url": None,
        "char_count": 0,
        "text": None,
        "skip_reason": slot.skip_reason or "unusable source",
    }


def _record_to_summary(record: Mapping[str, object]) -> SourceSummary:
    outcome = record["outcome"]
    if outcome == "read":
        return SourceSummary(
            index=cast(int, record["index"]),
            source_id=cast(str, record["source_id"]),
            outcome="read",
            authority=cast(str, record["authority"]),
            char_count=cast(int, record["char_count"]),
            final_url=cast(str, record["final_url"]),
        )
    return SourceSummary(
        index=cast(int, record["index"]),
        source_id=cast(str, record["source_id"]),
        outcome="skipped",
        authority=cast(str, record["authority"]),
        char_count=0,
        skip_reason=cast(str, record["skip_reason"]),
    )


def _ensure_secure_db_path(store_dir: Path) -> Path:
    if store_dir.is_symlink():
        raise ResearchError("Checkpoint directory must not be a symlink.")
    try:
        store_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(store_dir, 0o700)
        db_path = store_dir / CHECKPOINT_DB_NAME
        if db_path.is_symlink() or db_path.is_dir():
            raise ResearchError("Checkpoint storage path is invalid.")
        fd = os.open(db_path, os.O_RDWR | os.O_CREAT, 0o600)
        os.close(fd)
        os.chmod(db_path, 0o600)
    except OSError:
        raise ResearchError("Checkpoint storage could not be initialized.") from None
    return db_path


@contextmanager
def _open_checkpointer(store_dir: Path, *, create: bool):
    if create:
        db_path = _ensure_secure_db_path(store_dir)
    else:
        db_path = store_dir / CHECKPOINT_DB_NAME
        if store_dir.is_symlink() or db_path.is_symlink() or not db_path.is_file():
            raise ResearchError("Checkpoint not found.")

    try:
        connection = sqlite3.connect(str(db_path), check_same_thread=False)
    except sqlite3.Error:
        raise ResearchError("Checkpoint storage is unreadable or corrupted.") from None

    try:
        saver = SqliteSaver(connection, serde=JsonPlusSerializer(pickle_fallback=False))
        saver.setup()
        yield saver
    except sqlite3.Error:
        raise ResearchError("Checkpoint storage is unreadable or corrupted.") from None
    finally:
        connection.close()


def _parse_slot_record(raw: object) -> dict[str, object]:
    invalid = "Checkpoint is corrupted or incomplete."
    expected_keys = {
        "index",
        "source_id",
        "outcome",
        "authority",
        "final_url",
        "char_count",
        "text",
        "skip_reason",
    }
    if not isinstance(raw, dict) or raw.keys() != expected_keys:
        raise ResearchError(invalid)
    record = cast(dict[str, object], raw)
    index = record["index"]
    source_id = record["source_id"]
    outcome = record["outcome"]
    authority = record["authority"]
    if (
        not isinstance(index, int)
        or isinstance(index, bool)
        or not 1 <= index <= MAX_SOURCES
        or not isinstance(source_id, str)
        or source_id != f"S{index}"
        or not isinstance(authority, str)
        or not authority.strip()
    ):
        raise ResearchError(invalid)

    if outcome == "read":
        final_url = record["final_url"]
        text = record["text"]
        char_count = record["char_count"]
        if (
            not isinstance(final_url, str)
            or not final_url.strip()
            or not isinstance(text, str)
            or not text.strip()
            or len(text) > MAX_TEXT_CHARS
            or not isinstance(char_count, int)
            or isinstance(char_count, bool)
            or char_count != len(text)
            or record["skip_reason"] is not None
        ):
            raise ResearchError(invalid)
    elif outcome == "skipped":
        skip_reason = record["skip_reason"]
        if (
            record["final_url"] is not None
            or record["text"] is not None
            or record["char_count"] != 0
            or isinstance(record["char_count"], bool)
            or not isinstance(skip_reason, str)
            or not skip_reason.strip()
        ):
            raise ResearchError(invalid)
    else:
        raise ResearchError(invalid)
    return record


def _validate_checkpoint_values(
    run_id: str, raw_values: object
) -> tuple[str, list[dict[str, object]], str]:
    invalid = "Checkpoint is corrupted or incomplete."
    if not isinstance(raw_values, dict):
        raise ResearchError(invalid)
    raw_map = cast(dict[object, object], raw_values)
    if not _CHECKPOINT_KEYS.issubset(raw_map.keys()):
        raise ResearchError(invalid)
    values = cast(dict[str, object], raw_map)
    question = values["question"]
    status = values["status"]
    raw_slots = values["slots"]
    last_error = values["last_error"]
    created_at = values["created_at"]
    updated_at = values["updated_at"]

    if (
        values["run_id"] != run_id
        or not isinstance(question, str)
        or not 1 <= len(question.strip()) <= MAX_QUESTION_CHARS
        or not isinstance(status, str)
        or status not in _VALID_STATUSES
        or not isinstance(raw_slots, list)
        or not 1 <= len(cast(list[object], raw_slots)) <= MAX_SOURCES
        or (last_error is not None and not isinstance(last_error, str))
        or not isinstance(created_at, str)
        or not created_at.strip()
        or not isinstance(updated_at, str)
        or not updated_at.strip()
    ):
        raise ResearchError(invalid)

    parsed_slots = [_parse_slot_record(item) for item in cast(list[object], raw_slots)]
    indices = [cast(int, slot["index"]) for slot in parsed_slots]
    if indices != list(range(1, len(parsed_slots) + 1)):
        raise ResearchError(invalid)
    if not any(slot["outcome"] == "read" for slot in parsed_slots):
        raise ResearchError(invalid)
    return status, parsed_slots, question


def _build_graph(
    checkpointer: SqliteSaver,
    fetch: Callable[[SourceURL], SourcePage],
    synthesize: Callable[[str, Sequence[ResearchSource]], str],
    report_progress: Callable[[str], None],
    request: ResearchRequest | None,
    verified_report: list[Report],
) -> Any:
    def fetch_sources_node(state: _ResearchGraphState) -> dict[str, object]:
        if request is None:
            raise ResearchError("Fetch step cannot run without a research request.")
        slot_results = fetch_sources_parallel(request, fetch, report_progress)
        records = [_slot_to_record(slot) for slot in slot_results]
        has_usable = any(slot.page is not None for slot in slot_results)
        return {
            "slots": records,
            "status": "awaiting_approval" if has_usable else "no_usable_sources",
            "last_error": None,
            "updated_at": _utc_now(),
        }

    def route_after_fetch(state: _ResearchGraphState) -> str:
        if state["status"] == "no_usable_sources":
            return END
        return "review_sources"

    def review_sources_node(state: _ResearchGraphState) -> dict[str, object]:
        # Side-effect-free node: LangGraph re-runs this node from the top on resume.
        interrupt(
            {
                "run_id": state["run_id"],
                "question": state["question"],
                "sources": [
                    {
                        "source_id": record["source_id"],
                        "outcome": record["outcome"],
                        "authority": record["authority"],
                        "char_count": record["char_count"],
                        "final_url": record["final_url"],
                        "skip_reason": record["skip_reason"],
                    }
                    for record in state["slots"]
                ],
            }
        )
        return {}

    def synthesize_node(state: _ResearchGraphState) -> dict[str, object]:
        ordered: dict[str, ResearchSource] = {}
        for record in sorted(state["slots"], key=lambda item: cast(int, item["index"])):
            if record["outcome"] == "read":
                source_id = cast(str, record["source_id"])
                ordered[source_id] = ResearchSource(
                    source_id,
                    cast(str, record["final_url"]),
                    cast(str, record["text"]),
                )
        if not ordered:
            return {
                "status": "synthesis_failed",
                "last_error": "No usable sources. A report could not be produced.",
                "updated_at": _utc_now(),
            }
        report_progress(f"Synthesizing from {len(ordered)} source(s).")
        try:
            payload = synthesize(state["question"], tuple(ordered.values()))
            verified_report.append(verify_report(payload, ordered))
        except ResearchError as error:
            return {
                "status": "synthesis_failed",
                "last_error": str(error),
                "updated_at": _utc_now(),
            }
        return {
            "status": "completed",
            "last_error": None,
            "updated_at": _utc_now(),
        }

    builder = StateGraph(_ResearchGraphState)
    builder.add_node("fetch_sources", fetch_sources_node)  # pyright: ignore[reportUnknownMemberType]
    builder.add_node("review_sources", review_sources_node)  # pyright: ignore[reportUnknownMemberType]
    builder.add_node("synthesize", synthesize_node)  # pyright: ignore[reportUnknownMemberType]
    builder.add_edge(START, "fetch_sources")
    builder.add_conditional_edges(
        "fetch_sources",
        route_after_fetch,
        {"review_sources": "review_sources", END: END},
    )
    builder.add_edge("review_sources", "synthesize")
    builder.add_edge("synthesize", END)
    return builder.compile(checkpointer=checkpointer)  # pyright: ignore[reportUnknownMemberType]


def _unexpected_fetch(source: SourceURL) -> SourcePage:
    raise AssertionError("fetch_source must not run while resuming a checkpoint.")


def _unexpected_synthesize(question: str, sources: Sequence[ResearchSource]) -> str:
    raise AssertionError("synthesize must not run while pausing before review.")


def pause_research(
    request: ResearchRequest,
    fetch: Callable[[SourceURL], SourcePage],
    report_progress: Callable[[str], None],
    *,
    store_dir: Path | None = None,
) -> CheckpointSummary:
    """Read sources concurrently, persist a checkpoint, and pause before synthesis."""
    run_id = f"run-{secrets.token_hex(6)}"
    now = _utc_now()
    directory = store_dir if store_dir is not None else default_checkpoint_dir()
    config: RunnableConfig = {"configurable": {"thread_id": run_id}}
    verified_report: list[Report] = []

    with _open_checkpointer(directory, create=True) as checkpointer:
        graph = _build_graph(
            checkpointer,
            fetch,
            _unexpected_synthesize,
            report_progress,
            request,
            verified_report,
        )
        initial_state: _ResearchGraphState = {
            "run_id": run_id,
            "question": request.question,
            "status": "awaiting_approval",
            "slots": [],
            "last_error": None,
            "created_at": now,
            "updated_at": now,
        }
        result = cast(dict[str, object], graph.invoke(initial_state, config))
        if result.get("status") == "no_usable_sources":
            checkpointer.delete_thread(run_id)
            raise ResearchError("No usable sources. A report could not be produced.")
        _, parsed_slots, question = _validate_checkpoint_values(run_id, result)
        report_progress(f"Paused before synthesis. Run ID: {run_id}")
        return CheckpointSummary(
            run_id=run_id,
            status="awaiting_approval",
            question=question,
            sources=tuple(_record_to_summary(record) for record in parsed_slots),
        )


def resume_research(
    run_id: str,
    synthesize: Callable[[str, Sequence[ResearchSource]], str],
    report_progress: Callable[[str], None],
    *,
    store_dir: Path | None = None,
) -> Report:
    """Resume or retry a saved checkpoint without re-fetching any URL."""
    validated_id = validate_run_id(run_id)
    directory = store_dir if store_dir is not None else default_checkpoint_dir()
    config: RunnableConfig = {"configurable": {"thread_id": validated_id}}
    verified_report: list[Report] = []

    with _open_checkpointer(directory, create=False) as checkpointer:
        graph = _build_graph(
            checkpointer,
            _unexpected_fetch,
            synthesize,
            report_progress,
            None,
            verified_report,
        )
        try:
            snapshot = graph.get_state(config)
        except (sqlite3.Error, ValueError, TypeError):
            raise ResearchError(
                "Checkpoint storage is unreadable or corrupted."
            ) from None

        raw_values: object = getattr(snapshot, "values", None)
        if not isinstance(raw_values, dict) or not raw_values:
            raise ResearchError(f"Checkpoint not found: {validated_id}")

        status, _, _ = _validate_checkpoint_values(
            validated_id, cast(dict[object, object], raw_values)
        )
        if status == "completed":
            raise ResearchError(f"Run {validated_id} is already completed.")

        if status == "awaiting_approval":
            next_nodes: object = getattr(snapshot, "next", ())
            if "review_sources" not in cast(tuple[str, ...], next_nodes):
                raise ResearchError("Checkpoint is corrupted or incomplete.")
            report_progress(f"Resuming run {validated_id}.")
            result = cast(
                dict[str, object],
                graph.invoke(Command(resume="approve"), config),
            )
        else:
            report_progress(f"Retrying synthesis for run {validated_id}.")
            graph.update_state(
                config,
                {
                    "status": "awaiting_approval",
                    "last_error": None,
                    "updated_at": _utc_now(),
                },
                as_node="review_sources",
            )
            result = cast(dict[str, object], graph.invoke(None, config))

        final_status = result.get("status")
        if final_status == "synthesis_failed":
            error_message = result.get("last_error")
            raise ResearchError(
                error_message
                if isinstance(error_message, str) and error_message
                else "Synthesis failed."
            )
        if not verified_report:
            raise ResearchError("Checkpoint execution did not produce a report.")
        return verified_report[0]
