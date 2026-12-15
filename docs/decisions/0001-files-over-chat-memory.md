# ADR 0001: Files Over Chat Memory for All Scheduler and Handoff State

- **Status:** Accepted
- **Date:** 2026-12-15

## Context
Multi-model workflows across heterogeneous CLIs (`agy`, `opencode`, `freebuff`) cannot share in-memory chat history, and quota cutoffs frequently interrupt tasks mid-execution.

## Decision
Persist all plans, schedules, repo maps, contracts, telemetry logs, approval decisions, and handoff briefs as plain, diffable files under `.tr/` and `handoffs/` via atomic writes (`tmp` + `os.replace`).

## Alternatives Considered
- **SQLite / embedded DB:** Harder to inspect or hand-edit during debugging; overkill for v1/v2 scale (<100 tasks).
- **LLM-summarized chat transcripts:** Expensive in tokens and prone to cascading context drift across repeated handoffs.

## Consequences
- Any model or developer can resume a stalled build directly from disk.
- Raw logs stay linked on disk and are never recursively summarized.
