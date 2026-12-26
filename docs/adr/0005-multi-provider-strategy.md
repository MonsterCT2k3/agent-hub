# ADR 0005 — Keep model provider choice open

## Status

Accepted in the project brief. The initial provider selection is pending.

## Context

Different providers offer different models, credentials, costs, and integration
constraints.

## Decision

Integrate one approved provider first and keep provider-specific behavior at
the integration boundary. Use official SDK or framework contracts where
sufficient. Select the initial provider after reviewing credentials availability,
capabilities, compatibility, and cost with the owner.

## Alternatives considered

Supporting several providers initially increases integration and testing effort.
Embedding provider details in workflows makes later changes more expensive.

## Consequences and trade-offs

The first implementation remains small. Additional providers may expose contract
differences that require a deliberate abstraction.

## Revisit conditions

An approved second provider demonstrates requirements the initial contract
cannot express.
