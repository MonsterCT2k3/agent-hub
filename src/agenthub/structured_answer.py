"""Validate a model decision and build a result from recorded evidence."""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, cast


class InvalidDecision(ValueError):
    """A model decision cannot be rendered as a trusted result."""


@dataclass(frozen=True)
class Evidence:
    """One successful lookup as returned by the catalog."""

    topic: str
    text: str


@dataclass(frozen=True)
class StructuredAnswer:
    """The result exposed by the structured CLI mode."""

    status: Literal["answered", "insufficient_evidence"]
    answer: str | None
    evidence: tuple[Evidence, ...]


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise InvalidDecision("Invalid model decision: object keys must be unique.")
    return fields


def resolve_answer(text: str, evidence: Mapping[str, Evidence]) -> StructuredAnswer:
    """Accept one terminal decision and resolve it against this run's lookups."""
    try:
        decision: object = json.loads(text, object_pairs_hook=_unique_fields)
    except InvalidDecision:
        raise
    except (ValueError, RecursionError) as error:
        raise InvalidDecision(
            "Invalid model decision: expected one JSON object."
        ) from error

    if not isinstance(decision, dict):
        raise InvalidDecision("Invalid model decision: expected one JSON object.")
    fields = cast(dict[str, object], decision)
    if set(fields) != {"status", "evidence_ref"}:
        raise InvalidDecision(
            "Invalid model decision: expected only status and evidence_ref."
        )

    status = fields["status"]
    reference = fields["evidence_ref"]
    if status == "insufficient_evidence" and reference is None:
        return StructuredAnswer("insufficient_evidence", None, ())
    if status != "answered" or not isinstance(reference, str) or not reference.strip():
        raise InvalidDecision(
            "Invalid model decision: status and evidence_ref do not match."
        )

    source = evidence.get(reference)
    if source is None:
        raise InvalidDecision(
            "Invalid evidence reference: expected a successful lookup from this run."
        )
    return StructuredAnswer("answered", source.text, (source,))
