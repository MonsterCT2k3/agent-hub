# ADR 0004 — Adopt LangChain and LangGraph progressively

## Status

Accepted in the project brief.

## Context

The project has to teach agent execution mechanics while retaining a path to
advanced orchestration.

## Decision

Build a bounded single-agent loop with a provider SDK, compare it with
LangChain, and use LangGraph as the primary graph orchestration framework
for advanced workflows.

## Alternatives considered

Starting with framework-managed agents accelerates integration and exposes fewer
loop details. Maintaining a custom production runtime increases maintenance.

## Consequences and trade-offs

The direct loop makes tool calling and termination observable. Keep the
educational implementation in experiments once its learning role is complete
if it no longer serves production use.

## Revisit conditions

A framework compatibility issue or a demonstrated execution requirement changes
the adoption path and is approved by the owner.
