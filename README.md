# Token Router (`tr`)

**Spend AI coding quota where consequences are highest—and never leave a half-finished task when limits hit mid-build.**

Token Router is a quota-aware, file-backed CLI scheduler that orchestrates existing AI coding tools (`agy`, `opencode`, `freebuff`, etc.) through their own clients. It scores tasks by consequence (`P0`–`P3`), forecasts model exhaustion across mixed reset windows, enforces security and API-contract seam gates between agents, and preserves state in deterministic files so any model—or human—can resume without losing context.

> **Project Status:** Architecture & Phase 1A foundation (`tr init`, `tr scan`, Pydantic schemas, scoring engine, atomic `.tr/` state store). Phase 1B+ execution modules are being implemented strictly phase-by-phase after theoretical verification.

---

## Why Token Router?

| Developer Pain | Token Router Solution |
| --- | --- |
| Quota runs out mid-task, leaving broken half-edits | Pre-flight safety margin (default 20%), branch-per-task WIP commits, deterministic `HANDOFF.md` |
| Hourly (`5h`) and weekly/monthly limits behave differently | Reset-window classification: wait on short resets, evict and hand off immediately on long resets |
| Parallel or repeated agents burn quota blindly | Cost estimation in tokens/requests, online `k_model` calibration, proactive `stop_at_quota_share_pct` |
| Every agent re-reads the full codebase | Cached `.tr/repo-map.md` and shared `.tr/contract.yaml` injected per context tier |
| Handoffs lose context and nobody owns integration seams | Structured `handoffs/T-xxx.md` generated from `git diff` + logs, plus automated seam checks |
| AI-generated code introduces vulnerabilities and leaked secrets | Priority-tiered verification & security gates (`P0`–`P3`), fix-loop caps, privacy rules (`may_train` blocked on `P0`) |
| Free tiers shift constantly and lack programmatic quota APIs | Declarative `roster.yaml` with `last_checked` staleness warnings and `manual_paste` fallback for TUI-only tools |

---

## Architecture at a Glance

```mermaid
flowchart TD
    Brief["Project Brief + Existing Repo"] --> Plan["tr plan (Schema-enforced task graph + contract seed)"]
    Plan --> Score["Priority Scoring (0.4C + 0.3B + 0.2X + 0.1R -> P0..P3)"]
    Score --> Sched["tr schedule (Dependency + Privacy + Reset-Window Scheduler)"]
    Sched --> Loop

    subgraph Loop ["Per-Task Execution Loop (tr run)"]
        Dispatch["Adapter Dispatch (agy CLI / opencode / manual_paste / fake)"] --> Cutoff{"Completed or Quota Cutoff?"}
        Cutoff -- "Quota / Rate Limit" --> WIP["WIP Commit on tr/T-xxx + Deterministic HANDOFF.md"]
        WIP --> Replan["Re-forecast & Hand Off"]
        Cutoff -- "Completed" --> Gates["Tiered Gates (Build, Tests, Seam Check, Secret Scan)"]
        Gates -- "Pass" --> Merge["Commit / Merge + Log usage.jsonl + Update k_model"]
        Gates -- "Fail (<= max_fix_rounds)" --> Dispatch
        Gates -- "Fail (> max_fix_rounds)" --> Escalate["Escalate 1 Tier / Stop at max_handoff_retries"]
    end

    Merge --> Sched
    Replan --> Sched
```

---

## Core Concepts

1. **Roster (`roster.yaml`)**: Declarative inventory of tools (`cli`, `manual`, `api`, `local`, `fake`), remaining budgets (`tokens`, `requests`, or `credits`), reset windows (`hourly`, `5h`, `daily`, `weekly`, `monthly`), strengths, and `data_policy` (`none`, `may_train`, `unknown`).
2. **Policy (`policy.yaml`)**: Mode (`free_only` default vs. `pro`), `safety_margin_pct`, tier budgets (`P0`–`P3`), `never`/`prefer` role locks, fix/handoff caps, and configurable verification gates.
3. **Priority (`P0`–`P3`)**: Consequence-driven ranking—Auth & schemas are `P0` even if invisible; UI polish is `P2`.
4. **Files Over Chat Memory**: All state lives in `.tr/` (`plan.json`, `schedule.json`, `usage.jsonl`, `decisions.jsonl`, `repo-map.md`, `contract.yaml`) and `handoffs/T-xxx.md`.
5. **Non-Evasion Principle**: Token Router never rotates accounts or keys to bypass limits; it always invokes each tool through its own sanctioned client or manual-paste prompt.

---

## CLI Surface

| Command | Phase | Purpose |
| --- | --- | --- |
| `tr init` | Phase 1A (Done) | Create `roster.yaml`, `policy.yaml`, `AGENTS.md`, and `.tr/` |
| `tr scan` | Phase 1A (Done) | Validate configs, probe binary availability, warn on stale quotas & unknown privacy |
| `tr plan "<brief>"` | Phase 1B | Decompose brief into size-capped, scored tasks (`plan.json`) + contract seed |
| `tr schedule` | Phase 1B | Assign eligible models and forecast exhaustion & handoff points |
| `tr run` | Phase 2 | Execute tasks on `tr/<id>` branches, run gates, generate handoffs, re-forecast |
| `tr status` | Phase 2 | Inspect live task states, remaining budgets, and spend |
| `tr handoff <id>` | Phase 2 | Force a deterministic handoff snapshot for a task |
| `tr approve` | Phase 3 | Review and approve paid-model plan diffs per area (`decisions.jsonl`) |
| `tr report` | Phase 2/4 | Summarize token/request usage, savings vs. baseline, and decision audit log |

---

## Quickstart (Current Phase 1A)

```powershell
# 1. Create virtual environment (Python >= 3.12) and install editable
uv venv .venv --python 3.13
uv pip install --python .\.venv\Scripts\python.exe -e ".[dev]"

# 2. Run verification suite
.\.venv\Scripts\ruff.exe check src tests
.\.venv\Scripts\pytest.exe -v

# 3. Initialize and inspect a project workspace
.\.venv\Scripts\tr.exe init
.\.venv\Scripts\tr.exe scan
```

---

## Documentation & Theory

- **[System Architecture](docs/architecture.md)** — Component topology, task state machine, Git branch/WIP-commit flow, and failure boundaries.
- **[Theory & Mathematical Model](docs/theory-and-math.md)** — Scoring equations, dual-unit budget normalization, online `k_model` calibration, scheduling algorithm, and bounded convergence guarantees.
- **[Protocols & Schemas](docs/protocols-and-schemas.md)** — File formats, `HANDOFF.md` protocol, `AgentAdapter` contract, seam checks, and gate matrix.
- **[Architecture Decision Records](docs/decisions/)** — Rationale behind key design choices (files over chat memory, WIP commits over stash, dual-unit quotas, manual-paste fallback, schema-enforced planning).
- **[Original Project Vision & Build Plan](Token%20Router%20project%20documentation%20and%20build%20plan.md)** — Full motivating research, benchmark design, and source references.
- **[Reference Examples](examples/)** — Sample `roster.yaml`, `policy.yaml`, `contract.yaml`, and `HANDOFF.md`.

---

## Roadmap

- **Phase 0 (Done):** Environment verification, Git & `.venv` setup, CLI/SDK capability audit.
- **Phase 1A (Done):** Pydantic schemas, atomic `.tr/` store, priority scoring, `tr init`, `tr scan`.
- **Phase 1B (Next):** Cost estimator (`k_model`), greedy scheduler, `tr plan`, `tr schedule`, `FakeAdapter` simulator.
- **Phase 2 (v1 MVP):** Branch-per-task Git engine, `.tr/repo-map.md`, deterministic `HANDOFF.md`, tiered gates + seam checks, `agy` & `manual_paste` adapters, `tr run`.
- **Phase 3 (v2 Pro Mode):** Paid detection, `tr approve`, USD spend caps, `decisions.jsonl`, P0 cross-model review.
- **Phase 4 (Prove It):** 3-way reference benchmarks, parameter calibration, `tr report`.

---

## License

MIT — see [LICENSE](LICENSE).
