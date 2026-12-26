# ADR 0003 — Develop CLI-first

## Status

Accepted in the project brief.

## Context

The initial user needs local execution and inspectable behavior during agent
development.

## Decision

Use the CLI as the initial public interface. Keep application behavior independent
of its input and rendering so that later interfaces can share it.

## Alternatives considered

Starting with a web UI or HTTP API would add client, transport, and deployment
concerns to early execution experiments.

## Consequences and trade-offs

The CLI supports local iteration and repeatable workflows. Interactive collaboration
and graphical workflow editing enter when their user stories are approved.

## Revisit conditions

An approved feature requires remote access, shared interaction, or visual control.
