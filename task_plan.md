# Token Router — Task Plan

## Phase 0: Environment & Verification
- [x] Inspect workspace and local CLI tools (`python 3.13.4`, `git 2.52.0`, `agy.exe`, `uv`)
- [x] Audit specification and lock architectural decisions
- [x] Initialize git repo, Python 3.13 `.venv`, `pyproject.toml`, and `tr` entrypoint

## Phase 1A: Core Models, Scoring, State & `tr init` / `tr scan`
- [x] Pydantic v2 schemas (`config.py`, `task.py`, `telemetry.py`)
- [x] Atomic `.tr/` state store (`state/store.py`)
- [x] Priority scoring engine `S = 0.4C + 0.3B + 0.2X + 0.1R` (`core/scoring.py`)
- [x] Starter config templates (`roster.yaml`, `policy.yaml`, `AGENTS.md`)
- [x] Typer CLI commands `tr init` and `tr scan` (`cli.py`)
- [x] `pytest` unit + CLI tests for config validation, scoring, `tr init`, and `tr scan`

## Phase 1B: Estimator, Scheduler, Planner & Simulator (Next)
- [ ] Token & request cost estimator with `k_model` calibration
- [ ] Dependency-aware greedy scheduler with privacy & reset-window rules
- [ ] `tr plan` (using `agy -p --json-schema` + manual JSON import fallback)
- [ ] `tr schedule` timeline printer + `FakeAdapter` simulator

## Phase 2: Execution Engine, Git Safety, Handoffs & Gates (v1 MVP)
- [ ] Branch-per-task & WIP commit manager (`git_ops.py`)
- [ ] Repo map cache & `contract.yaml` seam checks
- [ ] Deterministic `HANDOFF.md` writer & tiered security/lint gate runner
- [ ] `agy` headless + `manual_paste` adapters and `tr run` / `tr status` / `tr handoff` / `tr report`

## Phase 3: Pro Mode (v2)
- [ ] Paid model detection, `tr approve`, spend caps, `decisions.jsonl`, P0 cross-model review

## Phase 4: Benchmarks & Calibration
- [ ] Reference projects, 3-way comparison, `tr report` metrics
