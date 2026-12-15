# ADR 0005: Schema-Enforced Planner via `agy --json-schema` With Manual Fallback

- **Status:** Accepted
- **Date:** 2026-12-15

## Context
`tr plan "<brief>"` must decompose a project brief into a valid, size-capped task DAG (`.tr/plan.json`) in a single cheap pass without brittle markdown-scraping loops.

## Decision
Verify-probe confirmed that the installed Antigravity CLI (`agy`) supports `-p --output-format json --json-schema <schema>`. Use this schema-enforced headless call as the default planner (`policy.planner`), paired with a `--from-file` / `manual_paste` fallback when offline or when no headless planner is configured.

## Alternatives Considered
- **Unstructured LLM output + regex parsing:** Prone to schema drift, missing dependency IDs, or oversized tasks requiring expensive repair retries.

## Consequences
- Guaranteed structural conformance to `Plan` / `Task` Pydantic schemas on the first planner call.
