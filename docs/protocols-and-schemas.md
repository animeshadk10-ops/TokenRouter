# Protocols & Schemas

This document defines the file contracts, adapter interfaces, handoff format, seam checks, and verification gate matrix used across Token Router.

---

## 1. Workspace Artifact Layout

```text
<project-root>/
├── roster.yaml                 # Human-edited model inventory & current quotas
├── policy.yaml                 # Mode, safety margins, tier rules, limits & gates
├── AGENTS.md                   # Shared coding invariants injected into every agent
├── handoffs/
│   └── T-xxx.md                # Deterministic handoff state per interrupted/escalated task
└── .tr/
    ├── plan.json               # Scored & size-capped task DAG
    ├── schedule.json           # Model assignments, timeline & exhaustion forecast
    ├── contract.yaml           # Shared API/interface contract for seam checks
    ├── repo-map.md             # Cached file tree & function/class signatures
    ├── usage.jsonl             # Append-only telemetry (one JSON line per dispatch)
    ├── decisions.jsonl         # Append-only audit log (approvals, rejections, overrides)
    ├── logs/                   # Raw stdout/stderr logs per attempt (gitignored)
    └── prompts/                # Rendered prompts for manual_paste adapters (gitignored)
```

---

## 2. Configuration Contracts

### 2.1 `roster.yaml`

Validates against `RosterConfig` (`src/token_router/models/config.py`):

| Field | Type | Required | Description |
| --- | --- | --- | --- |
| `run` | `cli \| manual \| api \| local \| fake` | Yes | Invocation mechanism |
| `command` | `string` | If `run=cli` | Executable + base non-interactive flags |
| `tier` | `free \| paid` | Yes | Cost classification (`paid` ignored in `free_only` mode) |
| `quota` | `{ tokens \| requests \| credits, tokens_per_unit? }` | Yes | Remaining budget + conversion factor |
| `resets` | `hourly \| 5h \| daily \| weekly \| monthly` | Yes | Determines short (`<=5h`) vs. long (`daily+`) reset policy |
| `context` | `int \| "<n>k" \| "<n>m"` | No (`128k`) | Maximum input context size |
| `strengths` | `list[string]` | No (`[]`) | Capability tags (`frontend`, `backend`, `architecture`, `tests`, etc.) |
| `data_policy` | `none \| may_train \| unknown` | Yes | Governs P0/secret privacy firewall |
| `last_checked` | `YYYY-MM-DD` | Yes | Triggers staleness warning at `>= 7` days |
| `k_model` | `float > 0` | No (`1.0`) | Tokenizer/estimate correction multiplier |

### 2.2 `policy.yaml`

Validates against `PolicyConfig`:
- `policy.default`: `free_only | pro`
- `policy.safety_margin_pct`: planning reserve (default `20`, planning to 80% of stated quota)
- `policy.planner`: `{ model, mode: auto | cli_headless | manual_paste, max_task_tokens }`
- `policy.tiers`: `P0..P3` weights (`budget_pct` must sum to `100`), context depth (`full | slice | minimal | single`), and review type (`cross_model | security_gate | lint`)
- `policy.rules`: `never` and `prefer` keyed by task `area`, `tags`, or `priority`
- `policy.limits`: `max_fix_rounds`, `max_handoff_retries`, `stop_at_quota_share_pct`
- `policy.gates`: `preset` (`react_fastapi | python | generic`) plus explicit command overrides for each gate category

---

## 3. Shared API Contract (`.tr/contract.yaml`)

When a brief spans multiple surfaces (e.g., `frontend` and `backend`), `tr plan` either seeds `.tr/contract.yaml` or schedules an early `P0` contract task before downstream integration tasks.

```yaml
version: 1
services:
  api:
    base_url: /api
    endpoints:
      - method: POST
        path: /auth/login
        request:
          email: string
          password: string
        response_200:
          access_token: string
          token_type: string
          expires_in: integer
```

**Seam Check Protocol:** After any `frontend`, `backend`, or handed-off task completes, the runner checks `.tr/contract.yaml` consistency (schema/OpenAPI validation + configured `contract_tests` command). On failure, only the failing contract diff and implicated file path are returned to the responsible task's author.

---

## 4. `AgentAdapter` & `AdapterResult` Protocol

All execution backends implement a uniform interface:

```python
class AgentAdapter(Protocol):
    def run_task(
        self,
        *,
        task: Task,
        prompt: str,
        workdir: Path,
        log_path: Path,
    ) -> AdapterResult: ...
```

### Supported Adapter Modes
1. **`cli_headless` (`agy`, `opencode`, generic):** Spawns `command` with `shell=False`, passes the bounded prompt (e.g., `agy -p "<prompt>" --output-format json --mode accept-edits`), parses token/cost telemetry if emitted, and matches stderr/exit codes against `quota_patterns`.
2. **`manual_paste` (e.g., `freebuff` TUI):** Writes a self-contained prompt packet to `.tr/prompts/T-xxx.md`, prints instructions to the terminal, and waits for the user to confirm completion (`[d]one / [q]uota hit / [a]bort`).
3. **`fake` (Testing & Simulation):** Deterministic simulator configured with token budgets, failure injections, and quota-cutoff steps for zero-cost `pytest` verification.

### `AdapterResult` Status Semantics

| Status | Meaning | Next Runner Action |
| --- | --- | --- |
| `success` | Agent finished and exited cleanly | Run priority-tiered verification gates |
| `quota_exhausted` | Hit hard limit or `stop_at_quota_share_pct` | WIP commit on `tr/T-xxx`, write `handoffs/T-xxx.md`, re-schedule |
| `rate_limited_short` | Transient short-window throttle (`<= 5h`) | Wait/backoff or hand off per reset-window rule |
| `failed` | Non-quota tool/runtime failure | Retry up to `max_fix_rounds`, else escalate/block |
| `manual_required` | Headless CLI unavailable; prompt staged | Pause for user paste completion |

---

## 5. Deterministic `HANDOFF.md` Protocol

**Golden Rule:** A dying or failed agent **never** writes its own handoff using scarce quota. Token Router generates `handoffs/T-xxx.md` deterministically from:
1. `Task` metadata (`id`, `title`, `priority`, `area`, `acceptance_criteria`)
2. `git diff --stat` and staged/committed WIP patch summary on `tr/T-xxx`
3. Tail of the last `.tr/logs/<attempt>.log` and failing gate error (if any)

Raw logs are linked by file path and **never** recursively summarized across multiple handoffs, preventing cascading context drift.

---

## 6. Verification & Security Gate Matrix

Gates run locally after `AdapterResult.status == "success"` according to task priority:

| Gate Check | P0 | P1 | P2 | P3 | Default Fallback When Binary Missing |
| --- | --- | --- | --- | --- | --- |
| Build & Lint | Required | Required | Required | Required | Python `py_compile` / `ruff` if present |
| Unit & Seam Contract Tests | Required | Required | Required | Optional | `pytest` + `.tr/contract.yaml` check |
| Secret Scan | Required | Required | Required | Required | Built-in regex + entropy scanner (or `gitleaks`) |
| Dependency Audit | Required | Required | Required | Optional | `pip-audit` / `npm audit` if installed (warn if absent) |
| Static Security Analysis | Required | Required | Required | Optional | `semgrep` / `ruff S` rules if installed (warn if absent) |
| Cross-Model Review (v2) | Required | Optional | Optional | Optional | Distinct second model reviews diff |
| Human Approval Before Merge | Required | Optional | Optional | Optional | Interactive CLI confirmation |
