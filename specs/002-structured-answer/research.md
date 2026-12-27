# Research — Structured Answer

## Groq and tool calling

**Decision** — Retain the existing Groq Chat Completions requests and tool
declaration. In structured mode, a system instruction asks the model for a
small JSON decision when it finishes. AgentHub checks that decision locally.
This keeps lookup, correction, and answer selection within the existing
four-request budget and preserves all currently eligible tool turns.

Groq lists strict Structured Outputs for `openai/gpt-oss-20b` and documents
that tool use cannot be combined with Structured Outputs. Setting strict
`response_format` on tool-enabled requests would conflict with that
restriction. A separate strict finalizer without tools could provide schema
conformance, but it would require an explicit switch and a reserved request
within the same budget. Groq's JSON Object Mode provides JSON syntax rather
than schema validation and is unnecessary for the chosen prompt-and-validate
path. No provider rendering option can establish that a reference came from
a successful lookup in this run. [Groq Structured Outputs](https://console.groq.com/docs/structured-outputs)
and [local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).

## Evidence and rendering

**Decision** — Reuse each successful lookup's call ID as an opaque evidence
reference. In structured mode the tool message exposes the ID as
`evidence_ref` only for success. The agent records each such reference,
normalized topic, and original text in an invocation-local collection. A
model decision can select exactly one valid reference from that collection
or report insufficient evidence. The public response contains the topic and
original text. It uses neither a model-authored claim nor a provider call ID
as user-facing evidence.

A topic-only reference would also be possible, but a call ID identifies the
specific lookup and avoids ambiguity when a topic is looked up repeatedly.
Reading the current catalog again by model-supplied topic would allow a claim
about an entry the model did not retrieve. Quoting the stored result guarantees
provenance. Relevance of the selected entry to the question still depends on
the model.

## Validation and compatibility

**Decision** — Use the existing Python standard library to parse the complete
terminal text as JSON and require the exact key set and field types from the
[model contract](contracts/model-decision.md). Reject duplicate object keys,
extra prose, and fabricated evidence references. A valid insufficient-evidence
decision produces a domain result. An invalid decision produces a separate
error without stdout or an automatic repair request. Maintain the existing
text-mode path, refusal handling, provider, credentials, and dependency
versions.
