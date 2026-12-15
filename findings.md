# Token Router — Engineering Findings & Decisions

## Observed Environment (2026-12-15)
- OS: Windows, PowerShell 5.1
- Python: `3.13.4` at `C:\Python313\python.exe`; `uv` at `C:\Users\Animesh\.local\bin\uv.exe`
- Git: `2.52.0.windows.1`
- `agy.exe`: `C:\Users\Animesh\AppData\Local\agy\bin\agy.exe`
  - Verified flags: `-p`/`--print`, `--output-format json|stream-json`, `--json-schema`, `--mode accept-edits|plan`, `--model`, `--sandbox`, `--print-timeout`, `--dangerously-skip-permissions`.
  - Note: `agy models` timed out in sandbox; live model discovery must degrade gracefully.
- `opencode`, `freebuff`, `gitleaks`, `semgrep`, `ruff`: not installed globally on PATH.
- `freebuff` CLI is interactive-TUI-only (no `-p` / `--json`), so `manual_paste` adapter is required as first-class fallback.

## Locked Decisions (User-Confirmed)
1. **Primary Phase 0/2 CLI:** Antigravity CLI (`agy`).
2. **Planner (`tr plan`):** `agy -p --json-schema` headless with `manual_paste` / file-import fallback.
3. **Stack scope:** Stack-agnostic gate config with React + FastAPI presets for repo-map & seam checks.
4. **Git cutoff safety:** Branch-per-task (`tr/<task_id>-<slug>`) + WIP commits instead of `git stash`.
5. **Dual-unit budgets:** Track `est_tokens` and `est_requests` alongside `quota.unit` (`tokens | requests | credits`).
