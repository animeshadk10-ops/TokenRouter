"""Starter configuration templates created by `tr init`."""

from __future__ import annotations

from datetime import date


def render_roster_yaml(today: date | None = None) -> str:
    stamp = (today or date.today()).isoformat()
    return f"""# Token Router roster configuration
# Update quota values and last_checked dates whenever tool limits change.

roster:
  antigravity:
    run: cli
    command: agy -p --output-format json --mode accept-edits
    tier: free
    quota: {{ tokens: 300000 }}
    resets: weekly
    context: 128k
    strengths: [architecture, frontend, backend, ui]
    data_policy: unknown
    last_checked: {stamp}

  # Example: interactive-only tool using manual-paste fallback
  # freebuff:
  #   run: manual
  #   command: freebuff
  #   tier: free
  #   quota: {{ requests: 100, tokens_per_unit: 15000 }}
  #   resets: daily
  #   context: 128k
  #   strengths: [backend, tests]
  #   data_policy: may_train
  #   last_checked: {stamp}

  # Example: OpenCode headless CLI
  # opencode:
  #   run: cli
  #   command: opencode run --format json --auto
  #   tier: free
  #   quota: {{ tokens: 500000 }}
  #   resets: monthly
  #   context: 128k
  #   strengths: [backend, crud]
  #   data_policy: unknown
  #   last_checked: {stamp}
"""


def render_policy_yaml() -> str:
    return """# Token Router policy configuration
policy:
  default: free_only
  safety_margin_pct: 20

  planner:
    model: antigravity
    mode: auto
    max_task_tokens: 60000

  paid:
    require_approval: true
    allow_auto_escalate: false
    spend_cap_usd: 5.0
    approve_scope: per_area

  tiers:
    P0: { budget_pct: 50, context: full,    retries: 3, review: cross_model }
    P1: { budget_pct: 30, context: slice,   retries: 2, review: security_gate }
    P2: { budget_pct: 15, context: minimal, retries: 1, review: security_gate }
    P3: { budget_pct: 5,  context: single,  retries: 1, review: lint }

  rules:
    never:
      auth: []
      secrets: []
    prefer:
      frontend: [antigravity]

  limits:
    max_fix_rounds: 3
    max_handoff_retries: 2
    stop_at_quota_share_pct: 80

  gates:
    preset: react_fastapi
    build_lint: []
    unit_tests: []
    contract_tests: []
    secret_scan: []
    dependency_audit: []
    static_analysis: []
"""


def render_agents_md() -> str:
    return """# AGENTS.md — Shared Token Router Rules

Every dispatched agent (across all models and tools) must follow these rules:

1. **Stay strictly scoped** to the active task ID and its acceptance criteria.
2. **Preserve shared contracts**: never change endpoint shapes in `.tr/contract.yaml` without updating tests and noting it in the commit/handoff.
3. **Read `.tr/repo-map.md`** before scanning the repository from scratch.
4. **Never commit secrets**, credentials, or `.env` files.
5. **Run local checks** before finishing so the verification gate passes on the first try.
"""
