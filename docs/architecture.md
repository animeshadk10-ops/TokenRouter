# System Architecture

Token Router (`tr`) is a deterministic, file-backed control plane for multi-tool AI software development. It sits **above** individual coding CLIs (`agy`, `opencode`, `freebuff`, etc.) and treats each model as a constrained worker with finite quota, a reset window, specific strengths, and a data-privacy policy.

---

## 1. Architectural Invariants

1. **Control Plane vs. Workers:** Token Router never implements its own LLM loop or bypasses vendor clients. It plans once, schedules deterministically, assembles bounded context packs, dispatches external CLIs (or `manual_paste` prompts), and runs local verification gates.
2. **Files Over Chat Memory:** Every piece of operational state lives in plain, diffable files under `.tr/` and `handoffs/`. If a session crashes or a model hits a weekly cap, any model—or the developer—resumes from disk with zero conversational dependency.
3. **Zero-Token Verification:** Lint, unit tests, contract seam checks, secret scans, and dependency audits run locally using standard tools without consuming model quota.
4. **Consequence-Driven Priority:** Tasks are ranked by failure consequence (`P0`–`P3`), ensuring high-blast-radius foundations (schemas, auth, contracts) receive the cleanest context and strongest models before budget is spent on boilerplate.

---

## 2. Component Topology & Control Loop

```mermaid
flowchart TB
    subgraph Inputs ["Configuration & Workspace Inputs"]
        Roster["roster.yaml (Models, Quotas, Resets, Data Policy)"]
        Policy["policy.yaml (Mode, Margins, Rules, Limits, Gates)"]
        Brief["Project Brief + Existing Source Tree"]
    end

    subgraph Planning ["Planning & Scheduling (Once + Re-forecast)"]
        Scanner["Scanner (tr scan)"]
        RepoMap["Repo Map Cache (.tr/repo-map.md)"]
        Planner["Planner (tr plan -> .tr/plan.json + .tr/contract.yaml)"]
        Scorer["Priority Scorer (S = 0.4C + 0.3B + 0.2X + 0.1R)"]
        Estimator["Cost Estimator (Tokens + Requests + k_model)"]
        Scheduler["Greedy DAG Scheduler (tr schedule -> .tr/schedule.json)"]
    end

    subgraph Execution ["Per-Task Execution Loop (tr run)"]
        GitOps["GitOps (tr/T-xxx branch, WIP commit, diff, merge)"]
        Packer["Context Packer (AGENTS.md + repo-map + contract + HANDOFF.md)"]
        Adapter["AgentAdapter (cli_headless | manual_paste | fake)"]
        Gates["Verification & Security Gates + Seam Check"]
        Handoff["Deterministic HANDOFF.md Generator"]
        Telemetry["Usage & Decision Logs (.tr/usage.jsonl, .tr/decisions.jsonl)"]
    end

    Roster --> Scanner
    Policy --> Scanner
    Brief --> RepoMap
    RepoMap --> Planner
    Brief --> Planner
    Planner --> Scorer --> Estimator --> Scheduler

    Scheduler --> GitOps
    GitOps --> Packer --> Adapter
    Adapter -- "success" --> Gates
    Adapter -- "quota_exhausted / rate_limited_short" --> GitOps
    GitOps -- "WIP commit" --> Handoff --> Scheduler
    Gates -- "pass" --> GitOps
    Gates -- "fail <= max_fix_rounds" --> Packer
    Gates -- "fail > max_fix_rounds" --> Handoff
    Adapter --> Telemetry
    Telemetry -- "actuals -> update k_model" --> Estimator
```

---

## 3. Module Boundaries (`src/token_router/`)

| Layer | Package | Responsibility | Strictly Forbidden |
| --- | --- | --- | --- |
| **Schemas** | `models/` | Pydantic v2 validation for configs, tasks, plans, schedules, telemetry | Disk I/O, subprocess calls, business heuristics |
| **State** | `state/` | Atomic `.tr/` JSON/JSONL persistence and cached `.tr/repo-map.md` generation | Scheduling decisions, direct CLI execution |
| **Brain** | `core/` | Workspace scanning, priority scoring, cost estimation, DAG scheduling, brief decomposition | Mutating git branches or running shell gates |
| **Adapters** | `adapters/` | Translating prompt + context pack into `cli_headless`, `manual_paste`, or `fake` execution | Modifying task status, touching git state |
| **Execution** | `execution/` | Branch-per-task git safety, `HANDOFF.md` generation, tiered gates, `tr run` orchestration | Hardcoding vendor names or bypassing policy rules |
| **Pro (v2)** | `pro/` | Paid-model detection, `tr approve` diff flow, USD spend caps, P0 cross-model review | Running paid models without recorded `decisions.jsonl` approval |

---

## 4. Task Lifecycle State Machine

Every `Task` in `.tr/plan.json` transitions through explicit states with bounded loops:

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> scheduled : tr schedule assigns model
    scheduled --> in_progress : tr run creates branch tr/T-xxx
    in_progress --> gate_failed : adapter succeeds, gate/seam check fails
    gate_failed --> in_progress : fix_rounds < max_fix_rounds (error + file only)
    gate_failed --> handed_off : fix_rounds == max_fix_rounds & handoff_count < max_handoff_retries
    in_progress --> handed_off : quota_exhausted or long reset eviction (WIP commit + HANDOFF.md)
    handed_off --> scheduled : re-forecast assigns fallback/escalated model
    gate_failed --> blocked : handoff_count >= max_handoff_retries
    handed_off --> blocked : no eligible model left in chain
    in_progress --> completed : all priority gates + seam check pass
    completed --> [*]
```

---

## 5. Git Branch & Handoff Safety Model

Rather than relying on `git stash` (which shares a global stack and can lose untracked files), Token Router isolates every task on its own branch:

```mermaid
sequenceDiagram
    participant TR as Token Router (tr run)
    participant Git as Git Repo (tr/T-014)
    participant M1 as Model A (opencode)
    participant M2 as Model B (antigravity)

    TR->>Git: Checkout branch tr/T-014-auth-routes from main
    TR->>M1: Dispatch task + AGENTS.md + repo-map + contract
    M1-->>TR: quota_exhausted (partial files written)
    TR->>Git: Stage all & commit "wip(T-014): partial progress before handoff"
    TR->>TR: Generate handoffs/T-014.md from git diff + logs (0 LLM tokens)
    TR->>M2: Dispatch on same branch tr/T-014-auth-routes + handoffs/T-014.md
    M2-->>TR: success
    TR->>TR: Run P0 gates (lint, unit, contract seam, secret scan, audit, static analysis)
    TR->>Git: Finalize commit & merge tr/T-014-auth-routes -> main (or await P0 human approval)
```

---

## 6. Security & Privacy Boundaries

1. **Privacy Firewall:** Before any model is eligible for a task, the scheduler enforces:
   $$\text{eligible}(t, m) \implies \neg\big((\text{priority}(t) = \text{P0} \lor t.\text{privacy\_sensitive}) \land m.\text{data\_policy} = \text{may\_train}\big)$$
   Models with `data_policy: unknown` generate explicit warnings during `tr scan` and cannot silently receive `P0` / secret-bearing tasks without an explicit recorded override.
2. **Scoped Failure Context:** When a verification gate fails, only the failing check output and the implicated file(s) are sent back to the agent—never the entire historical transcript.
3. **Subprocess Hygiene:** Adapter commands are executed without shell interpolation (`shell=False` with parsed argv lists where possible), and raw logs under `.tr/logs/` are excluded from Git tracking via `.gitignore`.
