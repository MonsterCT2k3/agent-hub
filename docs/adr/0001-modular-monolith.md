# ADR 0001 — Start with a modular monolith

## Status

Accepted in the project brief.

## Context

AgentHub begins with one local developer and must establish module boundaries
while delivering real workflows.

## Decision

Use one Python deployment unit with explicit logical boundaries. Extract an
independent service only when an approved feature establishes a concrete need.

## Alternatives considered

Microservices would independently deploy components but require contracts for
transport, operations, and distributed failures at the start.

## Consequences and trade-offs

Local integration and debugging stay straightforward. Modules share a process
and require deliberate dependency boundaries.

## Revisit conditions

An approved use case requires independent deployment, scaling, or remote execution.
