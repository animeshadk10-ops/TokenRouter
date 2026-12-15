# Security & Privacy Policy

## Design Guarantees

Token Router treats security and data privacy as scheduling constraints, not afterthoughts:

1. **Privacy Routing (`data_policy`):** Tasks marked `P0` or `privacy_sensitive: true` (or touching auth/secrets) are blocked from models whose `data_policy` is `may_train` or `unknown` (unless explicitly overridden and logged in `.tr/decisions.jsonl`).
2. **Zero-Token Local Verification Gates:** Secret scanning, dependency audits, static analysis, and unit/contract tests run locally before any task merges.
3. **Bounded Fix Loops:** `max_fix_rounds` and `max_handoff_retries` prevent runaway error-refinement loops that amplify security defects.
4. **No Credential Harvesting or Limit Evasion:** Token Router invokes each tool through its own CLI/client and does not store vendor API keys or rotate credentials.

## Reporting a Vulnerability

If you discover a security issue in Token Router (for example, command injection in subprocess adapters, secret leakage in `HANDOFF.md` or `.tr/logs/`, or bypasses in privacy/spend-cap enforcement):

- **Do not** open a public issue with exploit details.
- Report it privately via GitHub Security Advisories or contact the maintainer (`animesh.adk10@gmail.com`).
- Include reproduction steps, affected component/version, and potential impact. We aim to acknowledge reports within 72 hours.
