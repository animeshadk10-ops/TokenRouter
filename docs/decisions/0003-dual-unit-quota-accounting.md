# ADR 0003: Dual-Unit Quota Accounting (Tokens + Requests)

- **Status:** Accepted
- **Date:** 2026-12-15

## Context
Real-world free tiers meter usage inconsistently—some in tokens (`opencode`, `antigravity`), others in requests (`freebuff`) or credits—while task decomposition estimates work primarily in tokens.

## Decision
Track both `est_tokens` and `est_requests` on every `Task`, and equip `QuotaSpec` with `unit` (`tokens | requests | credits`) plus `tokens_per_unit` (default `15000`) for cross-unit comparison and tie-breaking.

## Alternatives Considered
- **Tokens-only scheduling:** Cannot accurately gate or deduct from request-capped providers without silent unit mismatches.

## Consequences
- Heterogeneous free tiers participate in a single unified scheduler without hiding unit conversions.
