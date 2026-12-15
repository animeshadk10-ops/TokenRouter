# Token Router: project documentation and build plan

Dec 15, 2026 @Ani

## Overview and vision

Token Router is a command-line scheduler that spends free AI coding quota where it matters most. It scans every model's remaining budget, ranks project tasks by how badly a mistake would hurt, and routes each task to the best model that can afford it.

The goal: finish a whole project with fewer wasted tokens, and never leave a half-finished task when a quota runs out mid-build.

|  | Default mode | Pro mode |
| --- | --- | --- |
| Who | Students and solo builders | Senior developers |
| Roster | Free tools only (OpenCode, Freebuff, Antigravity) | Developer defines every model, role and budget |
| Paid models | Never used | Allowed only after the developer approves the plan |
| Decisions | Router picks | Router proposes, developer validates |

What it is not:

- Not a new coding agent. It drives existing agents through their own CLIs.
- Not a limit-evasion tool. It does not rotate accounts or keys to get around quotas, and it follows each tool's terms.

## Problems we solve

Developers research from December 2026 (blogs, DEV threads, GitHub issues, papers) shows seven recurring pains. Each one maps to a feature below. Most sources are user reports, so percentages are directional.

| # | Problem developers report | Feature that answers it |
| --- | --- | --- |
| 1 | Quota runs out mid-task and leaves half-finished work | Pre-flight quota check, small commit-sized tasks |
| 2 | Hourly limits and weekly limits behave very differently | Reset-window tagging: wait on short resets, hand off on long ones |
| 3 | Parallel agents burn quota 3 to 5 times faster, with no cost visibility | Cost estimate before dispatch, parallelism cap, auto-stop share |
| 4 | Every new task re-reads the whole codebase | One cached repo map and API contract shared by all agents |
| 5 | Handoffs lose context and nobody owns the seams between agents | Structured HANDOFF.md, seam check, retry cap |
| 6 | AI code ships vulnerabilities and leaked secrets; more fix rounds can make it worse | Security gate between handoffs, fix-loop cap, cross-model review on P0 |
| 7 | Free tiers change constantly and carry client and data-training strings | Dated roster entries, live probe, per-model client and data-policy fields |

Key evidence: AI-generated code introduced vulnerabilities in about 45% of tested cases (Veracode), and a scan of 1,400 vibe-coded apps found 2,038 critical vulnerabilities and 400+ leaked secrets (Escape.tech). A weekly limit that hits mid-task can block a queue for days. Sources are listed at the end of this doc.

## Core concepts and glossary

Eight terms carry the whole design.

| Term | Meaning |
| --- | --- |
| Roster | The list of models and agents the developer can use, each with quota, strengths, client and data policy |
| Quota | What a model has left: tokens, requests or credits, plus its reset window (5 hours, daily, weekly, monthly) |
| Task | One small, commit-sized unit of work with an estimated token cost and a priority |
| Priority P0 to P3 | How badly a mistake hurts. P0 critical (auth, data model, API contract), P1 main features, P2 UI and CRUD, P3 docs and boilerplate |
| Tier | The model class and context size a priority is allowed to use |
| Handoff | Passing partial work from one model to the next through a structured HANDOFF.md |
| Seam check | An automated test of the contract between two agents' work, run after every handoff |
| Policy | Rules that constrain the router: free-only default, paid approval, spend cap, role locks, privacy tags |

Priority is about consequences, not looks. Auth is P0 even though users never see it. A landing-page animation is P2 even though it is flashy.

## Features

Features are grouped by release. Must-have features ship in v1 and cover the core promise: no stalled builds, no lost context, no unreviewed code.

| Feature | Solves problem | Release |
| --- | --- | --- |
| Roster and policy files (roster.yaml, policy.yaml) | 7 | v1 |
| Task breakdown into commit-sized units | 1 | v1 |
| Priority scoring P0 to P3 | all | v1 |
| Quota-aware greedy scheduler with timeline forecast | 1, 2 | v1 |
| Pre-flight check with safety margin | 1 | v1 |
| Reset-window rules: wait vs hand off | 2 | v1 |
| Shared repo map and API contract cache | 4 | v1 |
| Structured HANDOFF.md generator | 5 | v1 |
| Seam check on the API contract | 5 | v1 |
| Security gate (secrets, dependencies, static analysis) | 6 | v1 |
| Fix-loop cap | 6 | v1 |
| Live usage log and re-forecast after every task | 1, 3 | v1 |
| Cost estimate before dispatch and auto-stop share | 3 | v2 |
| Paid model detection, re-plan and approval flow | 7 | v2 |
| Spend cap and audit log for paid models | 7 | v2 |
| Cross-model review on P0 tasks | 6 | v2 |
| Roster probe and staleness warnings | 7 | v2 |
| Privacy tags that keep P0 and secret-bearing code away from training-eligible models | 7 | v2 |
| Parallel dispatch capped by budget | 3 | v3 |
| Web dashboard showing the task graph, timeline and token spend | all | v3 |
| Per-project learning of real token costs to sharpen estimates | 1, 3 | v3 |

## System architecture

*Diagram: Plan once, then dispatch, gate and hand off in a loop (architecture · 8 components, 1 feedback loop)*

Planning runs once at the top. The loop below it repeats per task: the dispatcher runs an agent, gates check the result, the handoff writer saves state, and the usage log feeds a new forecast back to the scheduler. Every component reads and writes plain files, so any agent or the developer can resume the work.

## Roster and policy config

Two YAML files drive everything. Nothing is hardcoded to a specific tool, because free tiers change monthly.

### Roster entry fields

| Field | Purpose |
| --- | --- |
| run | How the router calls it: cli, api or local |
| command | The exact CLI invocation, so the tool's own client is always used |
| quota | Tokens, requests or credits left, plus unit |
| resets | Reset window: hourly, 5h, daily, weekly or monthly |
| context | Context window size, used to size context packs |
| strengths | Task types it does well: frontend, backend, tests, debugging, architecture |
| tier | free or paid |
| data\_policy | none, may\_train or unknown. May-train models never receive P0 or secret-bearing code |
| last\_checked | Date the quota and limits were last verified. Stale entries trigger a warning |

### Example roster.yaml

```yaml
mode: default            # default (free only) or pro

roster:
  opencode:
    run: cli
    command: opencode run
    tier: free
    quota: { tokens: 500000 }
    resets: monthly
    context: 128k
    strengths: [backend, crud]
    data_policy: unknown
    last_checked: 2026-12-15
  freebuff:
    run: cli
    command: freebuff
    tier: free
    quota: { requests: 100 }
    resets: daily
    strengths: [backend, tests]
    data_policy: may_train
    last_checked: 2026-12-15
  antigravity:
    run: cli
    command: agy
    tier: free
    quota: { tokens: 300000 }
    resets: weekly
    strengths: [frontend, ui]
    data_policy: unknown
    last_checked: 2026-12-15
```

Quota numbers above are placeholders. The developer fills in real values, and the live probe corrects them when a tool exposes usage.

### Example policy.yaml

```yaml
policy:
  default: free_only
  safety_margin_pct: 20        # plan to 80% of stated quota
  paid:
    require_approval: true
    allow_auto_escalate: false
    spend_cap_usd: 5
    approve_scope: per_area    # frontend and backend asked separately
  tiers:
    P0: { budget_pct: 50, context: full,    retries: 3, review: cross_model }
    P1: { budget_pct: 30, context: slice,   retries: 2, review: security_gate }
    P2: { budget_pct: 15, context: minimal, retries: 1, review: security_gate }
    P3: { budget_pct: 5,  context: single,  retries: 1, review: lint }
  rules:
    never: { auth: [freebuff] }
    prefer: { frontend: [antigravity] }
  limits:
    max_fix_rounds: 3
    max_handoff_retries: 2
    stop_at_quota_share_pct: 80
```

The agent commands (`opencode run`, `agy`) are illustrative. The developer sets the real invocation for each installed tool.

## Task scoring and scheduling

The scheduler turns a task list into a timeline: which model does what, and when each model is predicted to run dry. v1 uses a greedy algorithm, which is simple, explainable and good enough for a few dozen tasks.

### 1. Score each task

The planner rates every task from 1 to 5 on four factors, then combines them. The weights below are starting defaults to calibrate on real projects.

| Factor | Question | Weight |
| --- | --- | --- |
| Criticality | Does the project break if this is wrong? | 0.4 |
| Blast radius | How many other tasks depend on it? | 0.3 |
| Complexity | How much reasoning does it need? | 0.2 |
| Irreversibility | How hard is it to fix later? | 0.1 |

```latex
S = 0.4\,C + 0.3\,B + 0.2\,X + 0.1\,R
```

P0 when S is 4.0 or higher, P1 from 3.0, P2 from 2.0, otherwise P3. The developer can override any task's priority.

### 2. Estimate token cost

```latex
\text{cost} = (\text{context}_{in} + \text{output}_{expected}) \times (1 + \text{retries}_{expected}) \times k_{model}
```

Here k is a per-model factor that normalizes tokenizers. Estimates start rough and improve: after every task the router compares actual to estimated cost and updates a running correction factor per model and task type.

### 3. Assign models

Tasks are processed in dependency order, highest priority first. For each task:

1. Filter the roster: drop models blocked by role locks, privacy tags or missing strengths.
2. Compute each model's usable quota: stated quota minus the safety margin (default 20%) minus what is already planned.
3. Pick the strongest eligible model whose usable quota covers the cost. Ties go to the model with the most quota left.
4. If none qualifies, check reset windows. A reset within the planning horizon means the task waits. A reset days away means the task is evicted to the next model in the fallback chain.
5. If no model in the chain can take it, stop and ask the developer.

### 4. Forecast and rebalance

- The timeline lists predicted exhaustion time per model and who takes over.
- After each task, actual usage replaces the estimate and the forecast is recomputed.
- A model that is under budget passes its leftover down to the next tier. A cheap model that fails twice escalates one tier, and the extra cost is charged to the higher tier's budget.
- Every limit is tagged short or long by its reset window, so a weekly limit never parks a task in a queue for days.

## Handoff protocol

A handoff happens when a model nears its quota limit, fails a task twice, or is evicted by a long reset window. The rule: the next model resumes from files, never from a chat summary.

### Triggers

| Trigger | Action |
| --- | --- |
| Model reaches the stop share of quota (default 80%) | Finish the current task, commit, write HANDOFF.md, switch |
| Quota exhausted mid-task | Stash the work in progress on a branch, write HANDOFF.md with the last known step, switch |
| Short reset window (under about 1 hour) | Wait for the reset if no other model is free |
| Long reset window (daily or weekly) | Evict at once and hand off |
| Two failed attempts on a task | Escalate one tier, handing over the failure log |

### HANDOFF.md format

Written by the router from the git diff, task list and agent output, so a dying agent does not need quota to write it.

```markdown
# Handoff: task T-014 (backend auth routes)
From: opencode  To: freebuff  Priority: P0

## Done
- Schema and migrations committed (a1b2c3)
- POST /login passes contract tests

## Decisions
- JWT with 15 min expiry, because the frontend refreshes silently

## Constraints
- Do not change the /login response shape (frontend depends on it)

## In progress
- POST /register: validation written, handler not started

## Open questions
- Rate limiting: per IP or per account?

## Next
1. Finish /register handler
2. Run contract tests: make test-contract
```

The Decisions, Constraints and Open questions sections follow a pattern developers report works: externalizing reasoning into a short file removes dependence on any agent's memory. Raw task output is kept and linked, and summarized at most once, so repeated compression cannot erase detail.

### Seam check

After every handoff, and after every frontend or backend task, the router runs the contract tests against the shared API contract (OpenAPI or an endpoint table). A failure goes back to the agent that broke the contract, as the error plus the relevant file only. This gives the gap between agents an owner.

### Retry cap

After two failed handoffs to different models, the router stops, logs the attempts with source, target and reason, and asks the developer rather than looping.

## Verification and security gates

Every task passes a gate before the next one starts. Stricter gates guard higher priorities, and gates run locally with free tools, so they cost no model tokens.

| Check | P0 | P1 | P2 | P3 |
| --- | --- | --- | --- | --- |
| Build and lint | Yes | Yes | Yes | Yes |
| Unit and contract tests | Yes | Yes | Yes | No |
| Secret scan (for example gitleaks) | Yes | Yes | Yes | Yes |
| Dependency audit (npm audit, pip-audit) | Yes | Yes | Yes | No |
| Static security analysis (for example Semgrep) | Yes | Yes | Yes | No |
| Review by a second model | Yes | No | No | No |
| Human approval before merge | Yes | Optional | No | No |

Tool names are suggestions. The gate is a list of commands in config, so any scanner can be swapped in.

### Fix-loop cap

Iterating on AI output does not reliably fix security flaws, and one report found more critical issues after five rounds of refinement. The router therefore allows at most 3 fix rounds per task (configurable). After that it escalates the task to a stronger model or stops and asks.

### Failure handling

A failed gate returns only the error output and the affected file to the author, not the whole conversation. This keeps retries cheap.

### Privacy rule

Code for P0 tasks and anything touching secrets, credentials or customer data is never sent to a model whose data policy is may\_train. A model marked unknown triggers a warning at scan time, and the developer must set its policy or confirm an override before it receives that code.

## Paid model approval flow

*Diagram: Nothing paid runs until the developer approves the plan (approval flow · 8 steps, 1 decision)*

The developer's yes leads to a locked plan. Edit sends the changes back through a re-plan, and no keeps the free-only roster.

Rules that keep spending safe:

- Default policy is free only. A paid model in the roster is ignored until a plan that uses it is approved.
- Approval is per area. Frontend and backend are asked separately, so one can stay free.
- Every paid model has a hard spend cap in USD. The router pauses and asks at the cap.
- Escalation to a paid model during a build asks first, unless the developer pre-approved a budget for escalations.
- Every approval, edit and rejection is written to .tr/decisions.jsonl with a timestamp.

Example of the prompt the developer sees:

```text
New model detected: claude-sonnet (paid, cap $5)

  Frontend   antigravity (free)   keep           no gain
  Backend    opencode (free)      claude-sonnet  P0 auth + DB, est. $1.80
  Debugging  none                 claude-sonnet  escalation only, est. $0.90

Estimated paid spend: $2.70 of $5.00 cap. Free-tier use drops 35%.
Approve?  [y] all   [n] none   [e] edit each   [d] details
```

## CLI design and data model

The command is `tr`. Each command does one step of the loop, so a developer can run them one at a time or chain them with `tr run`.

| Command | What it does |
| --- | --- |
| `tr init` | Creates roster.yaml, policy.yaml and the .tr/ state folder |
| `tr scan` | Reads the roster, probes tools that expose usage, warns about stale entries |
| `tr plan "<project brief>"` | Breaks the brief into tasks, scores priorities, estimates costs, writes plan.json |
| `tr schedule` | Assigns models and prints the timeline with predicted handoff points |
| `tr approve` | Shows the plan diff when a paid model is added and records the developer's decision |
| `tr run` | Dispatches tasks, runs gates, writes handoffs, re-forecasts after each task |
| `tr status` | Shows task states, quota left per model and spend |
| `tr handoff` | Forces a handoff for a chosen task or model |
| `tr report` | Prints token savings and the decision log |

### Files in the project folder

| Path | Content |
| --- | --- |
| roster.yaml, policy.yaml | Developer-edited configuration |
| .tr/plan.json | Tasks, priorities, estimates, dependencies |
| .tr/schedule.json | Model assignment and forecast per task |
| .tr/usage.jsonl | One line per model call: model, task, tokens in and out, time, outcome |
| .tr/decisions.jsonl | Every approval, override and escalation, with timestamp |
| .tr/repo-map.md | Cached file tree with function signatures, refreshed on change |
| .tr/contract.yaml | The API contract shared by frontend and backend agents |
| handoffs/T-xxx.md | One HANDOFF.md per handoff |
| AGENTS.md | Shared rules every agent reads, so fixes carry across tools |

### Task record

```json
{
  "id": "T-014",
  "title": "Backend auth routes",
  "area": "backend",
  "priority": "P0",
  "score": 4.3,
  "depends_on": ["T-009"],
  "est_tokens": 42000,
  "assigned": "opencode",
  "status": "in_progress",
  "attempts": 1,
  "gate": { "passed": false, "failed_checks": ["contract"] }
}
```

## Tech stack and key decisions

Python for the core CLI, with a React dashboard in v3. Python keeps the scheduler, token math and subprocess control simple, and matches the existing AI and backend tooling.

| Area | Choice | Why |
| --- | --- | --- |
| Language | Python 3.12 | Fast to build, strong subprocess and YAML support |
| CLI framework | Typer | Typed commands, automatic help |
| Config and schema | YAML with Pydantic validation | Human-editable, errors caught early |
| Agent control | subprocess wrappers around each tool's own CLI | Free-tier models often require the vendor's own client, so no direct API calls |
| Planner | One LLM call through whichever model the roster marks as planner | Single cheap planning pass, then reused |
| State | JSON and JSONL files in .tr/ | Diffable, no database for v1 |
| Git | Branch per task, commit per task | Clean rollback when a quota ends mid-task |
| Gates | Shell commands from config (gitleaks, Semgrep, npm audit, pip-audit) | Free, local, no tokens |
| Tests | pytest with fake agents | Scheduler is tested without spending real quota |
| Dashboard (v3) | React and a small FastAPI read-only API | Reuses your existing frontend skills |

### Key decisions

1. Files over chat memory. All state, handoffs and logs live in files so any agent or the developer can resume.
2. Roster as data. No tool is hardcoded, so a changing free tier means a config edit, not a release.
3. Estimates are corrected by evidence. Real usage per task updates the next forecast.
4. Approval before spend. Paid models cannot run without a recorded yes.
5. Fake agents first. A simulator that mimics quota exhaustion lets the scheduler and handoff logic be tested without any real model.

## Build plan

The build takes about 6 to 7 weeks in five phases. Durations are estimates for one developer, so revise them after Phase 0. v1 (free-only default) is usable after Phase 2, pro mode (v2) lands in Phase 3, and Phase 4 benchmarks both.

*Diagram: Five phases, each ending in a gate that must pass before the next starts (roadmap · 5 phases, 5 gates)*

Read the roadmap top to bottom. A gate is a pass or fail check, and the next phase does not start until it passes.

### Phase 0: verify (about 3 days)

- [ ] Install OpenCode, Freebuff and the Antigravity CLI, and note the exact non-interactive command for each
- [ ] Read each tool's terms for scripted or automated use
- [ ] Record real quotas and reset windows in roster.yaml
- [ ] For any tool with no headless mode, plan a fallback adapter that prints a prompt to paste by hand

### Phase 1: core (about 2 weeks)

- [ ] Repo, Typer CLI skeleton and `tr init`
- [ ] Pydantic models for roster, policy, task and plan
- [ ] `tr plan` with a strict JSON schema and a cap on task size
- [ ] Priority scoring and P0 to P3 bands
- [ ] Token estimator with a per-model correction factor
- [ ] Greedy scheduler with role locks, safety margin and reset-window rules
- [ ] Timeline printer with predicted handoffs
- [ ] Fake-agent simulator that mimics quota exhaustion
- [ ] pytest suite for scoring, scheduling and forecasts

### Phase 2: safety (about 1.5 weeks)

- [ ] Subprocess adapters for each real tool
- [ ] Git branch per task, commit per task, stash on cutoff
- [ ] Repo map generator and contract.yaml loader
- [ ] HANDOFF.md writer built from the diff and logs
- [ ] Seam check runner
- [ ] Gate runner: build, tests, secret scan, dependency audit, static analysis
- [ ] Fix-loop cap and handoff retry cap with escalation
- [ ] usage.jsonl logging and re-forecast after every task

### Phase 3: pro mode (about 1 week)

- [ ] Paid model detection and automatic re-plan
- [ ] `tr approve` with plan diff and per-area choice
- [ ] Cost estimate before dispatch and auto-stop at a quota share
- [ ] Spend cap, pause at cap, decisions.jsonl
- [ ] Cross-model review for P0
- [ ] Roster probe, stale warnings, privacy tags enforced

### Phase 4: prove it (about 1 week)

- [ ] Pick two reference projects and record single-model baselines
- [ ] Run the three-way benchmark and save the logs
- [ ] `tr report` with the token comparison
- [ ] README, examples and sample roster files
- [ ] Tune scoring weights and safety margins from the results

### Definition of done for v1

- A project brief produces a plan and timeline with no manual editing.
- A simulated quota cutoff mid-task leaves a clean git state and a valid HANDOFF.md.
- A real run across at least two tools finishes with every gate passing.

## Risks and open questions

The biggest risk is data, not code: most free tools do not expose remaining quota, so forecasts depend on what the developer enters and on usage the router logs itself.

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Tools expose no quota API | Forecast is wrong | Manual entry plus own usage log, 20% safety margin, re-forecast after every task |
| Free tiers change or disappear | Plan breaks overnight | Roster as data, last\_checked dates, stale warnings, fallback chains |
| A tool has no headless or scriptable mode | Cannot automate it | Verify each tool's CLI first (Milestone 0). Fall back to generating a prompt the developer pastes |
| Terms of service forbid automated use of a tool | Account risk | Check each tool's terms. Never rotate accounts or keys. Use only the tool's own client |
| Token estimates are inaccurate | Early handoffs, wasted quota | Per-model correction factor learned from real usage |
| LLM planner splits tasks badly | Tasks too big to finish within one quota | Cap estimated task size, validate the plan, let the developer edit plan.json |
| Handoff loses detail anyway | Rework | Structured file, raw output linked, seam check, retry cap |
| Free models write insecure code | Vulnerabilities ship | Mandatory security gate, fix-loop cap, cross-model review on P0 |
| Training on submitted code | Privacy leak | data\_policy field and the privacy rule |
| Over-engineering | Never ships | v1 is CLI, files and a greedy scheduler only |

### Open questions

- [ ] Which tools do you have installed now, and what does each one's CLI allow without a human at the keyboard?
- [ ] Which model should do the one-time planning pass in default mode, since it consumes quota too?
- [ ] Should the planner be a roster model or a fixed small local model?
- [ ] Do you want v1 limited to web projects (React plus FastAPI), or any stack?
- [ ] What is the first real project to test on?

## Success metrics

The project succeeds if it finishes the same projects as a single-agent baseline using fewer paid and free tokens, with no stalled builds. Targets below are starting hypotheses, to be set after the first two benchmark projects.

| Metric | How measured | Starting target |
| --- | --- | --- |
| Tokens per finished project | Sum of usage.jsonl against a single-model baseline on the same brief | At least 30% fewer |
| Stalled tasks | Tasks left half-finished after a quota hit | 0 |
| Forecast error | Predicted vs actual time of each handoff | Within 20% after 3 projects |
| Estimate error | Estimated vs actual tokens per task | Within 25% after 3 projects |
| Handoff rediscovery | Tokens the receiving model spends before its first edit | At least 50% below a cold start |
| Seam failures | Contract tests failing after integration | Fewer than 1 per project |
| Security findings reaching main | High-severity scanner findings in merged code | 0 |
| Unapproved paid spend | Paid calls without a recorded approval | 0 |

### Benchmark method

Pick two small reference projects, for example a React plus FastAPI task tracker and a resume analyzer. Build each three ways: one strong model alone, one free model alone, and Token Router. Compare tokens, wall-clock time, tests passed and scanner findings. `tr report` prints the comparison from the logs.

## Appendix: example run

A mocked session for a small web project. Numbers are illustrative.

```text
$ tr scan
opencode     free   500k tokens / month   last checked today
freebuff     free   100 requests / day    last checked today
antigravity  free   300k tokens / week    last checked 6 days ago  (stale)

$ tr plan "Resume analyzer: React UI, FastAPI backend, auth"
14 tasks: 3 x P0, 4 x P1, 5 x P2, 2 x P3. Estimated 310k tokens.

$ tr schedule
T-001 schema + auth          P0  opencode     38k   opencode left 62k usable
T-002 core API routes        P0  opencode     55k   opencode near limit
      handoff opencode -> freebuff (predicted day 2, 14:30)
T-005 resume parsing         P1  freebuff     30 requests
T-009 React dashboard        P2  antigravity  80k
T-013 README + comments      P3  freebuff     5 requests
Forecast: finishes day 3. 0 paid tokens.

$ tr run
T-002 gate: contract test FAILED (login response shape). Returning error + file to opencode. Attempt 2/3
T-002 gate: passed. Quota at 80%: writing handoffs/T-003.md, switching to freebuff.
```

If the developer then adds a paid model to roster.yaml, `tr schedule` re-plans and `tr approve` shows which frontend and backend tasks would move, the estimated spend against the cap, and waits for an answer.

## Sources

Research drew on search-result excerpts from the pages below. Open the originals to verify exact figures before relying on them.

- [Your coding agent hits its usage limit halfway through a task](https://dev.to/nicholasflemmer/your-coding-agent-hits-its-usage-limit-halfway-through-a-task-wait-or-switch-3lbg)
- [AI Coding Tool Quotas: Why They Run Out](https://intl.cloud.baidu.com/en/article/11695848)
- [Why I built an open-source AI coding agent that performs non-stop AI coding](https://dev.to/mvendev/why-i-built-an-open-source-ai-coding-agent-that-performs-non-stop-ai-coding-fpg)
- [A weekly limit is not an hourly rate limit](https://jonroosevelt.com/blog/a-weekly-limit-is-not-an-hourly-rate-limit/)
- [Claude Code Quota Exhausted? Here's What to Do](https://www.medley.sh/blog/claude-code-quota-exhausted-what-to-do)
- [Background subagents burn the weekly quota (claude-code issue 93911)](https://github.com/anthropics/claude-code/issues/93911)
- [What Happens When AI Coding Assistants Hit Usage Limits Mid-Task?](https://docs.bswen.com/blog/2026-04-18-ai-coding-assistant-usage-limits/)
- [Handoff Debt: The Rediscovery Cost When Coding Agents Take Over Interrupted Tasks](https://arxiv.org/html/2606.02875)
- [Ensure handoff reliability and context preservation (Microsoft Learn)](https://learn.microsoft.com/en-us/training/modules/aaai-apply-task-decomposition-multi-agent-azure/5-ensure-handoff-reliability-context-preservation)
- [How I solved cascading context drift in multi-agent Claude Code](https://dev.to/whoffagents/how-i-solved-cascading-context-drift-in-multi-agent-claude-code-2ck2)
- [Multi-agent orchestration patterns (Telerik)](https://www.telerik.com/blogs/details/multi-agent-orchestration-software-delivery-patterns-multi-repository-workflows)
- [Vibe Coding's Security Debt: The AI-Generated CVE Surge (Cloud Security Alliance)](https://labs.cloudsecurityalliance.org/research/csa-research-note-ai-generated-code-vulnerability-surge-2026/)
- [Vibe coding security research note (Malta Digital Skills)](https://digitalskills.mdia.gov.mt/?p=98780)
- [OpenCode Free Models: The List, the Limits and the Alternatives](https://www.betterclaw.io/blog/opencode-free-models)
- [Freebuff on GitHub](https://github.com/CodebuffAI/freebuff)
- [Google Antigravity's rate limits are changing (Android Central)](https://www.androidcentral.com/apps-software/ai/google-antigravitys-rate-limits-are-changing-amid-incredible-demand)
- [New Antigravity rate limits (Google blog)](https://blog.google/feed/new-antigravity-rate-limits-pro-ultra-subsribers/)
