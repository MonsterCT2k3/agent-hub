# Testing strategy

Default tests run with Pytest and require no external services, credentials, or
paid API calls. Dependency setup runs separately.

| Category | Coverage |
| --- | --- |
| Unit | Deterministic contracts including argument handling, config validation, routing, state transitions, and limits. Phase 0 exercises help, metadata-backed version output, and invalid arguments. |
| Integration | Provider adapter contracts, workflow execution, checkpointing, and external integrations as they are added. Use deterministic substitutes by default and explicit opt-in for live services. |
| End-to-end | Representative user workflows from the public entry point through output and failure handling. In Phase 0, smoke-test the installed CLI. |
| Agent evaluation | Track task success, tool accuracy, output validity, evidence and citation quality, latency, cost, and recovery. |
| Regression evaluation | Retain representative tasks and assert observable properties for probabilistic outputs. |

Run [local quality checks](../../README.md#quality-checks) before marking a change
done. CI repeats the locked install and the same checks. A local pass confirms
local behavior. Verify hosted runs from GitHub Actions when available.
