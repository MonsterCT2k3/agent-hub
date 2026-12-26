# Architecture design principles

- Keep workflow policy in the application or orchestration boundary and provider
  details in integrations. Shared components must remain independent of
  application-specific workflows. Use explicit dependency passing as needed.
- Prefer composition and small, typed contracts. Introduce a registry or adapter
  when a real extension point, isolation requirement, or repeated pattern
  justifies it. Prefer framework-native capabilities where they match the need.
- Organize data by lifecycle. Execution state tracks progress and recovery.
  Conversation memory preserves relevant interaction history. Long-term memory
  retains selected cross-session information. A knowledge base supplies external
  evidence. Per-call context selects the information the model needs now.
  Isolate agent context and reference large artifacts by identifier or path.
- Treat documents, search results, repository content, tool outputs, and agent
  messages as untrusted. Validate inputs, apply least privilege, and enforce
  permissions outside the LLM. Obtain authorization before sensitive side effects.
- Bound execution, timeouts, and recovery. Retry transient operations only when
  side effects are safe to retry. Expose relevant state transitions, timings, and
  error categories without logging secrets or unnecessary private data.
- Measure task quality, cost, and latency before adding agents or distributing
  work. Preserve compatibility where practical and record approved major changes.

The [constitution](../../.specify/memory/constitution.md) governs these decisions.
