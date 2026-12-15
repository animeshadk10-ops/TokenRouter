# AGENTS.md — Rules for Agents Working in TokenRouter

1. **Respect Phase Gates:** Do not implement features belonging to a later phase unless explicitly asked; verify the current phase's gate (`ruff check` + `pytest`) before moving on.
2. **Keep Logic Deterministic & File-Backed:** Scheduler, scorer, estimator, and handoff generation must be deterministic and persist state atomically via `StateStore`.
3. **Never Hardcode Tool Vendors:** All agent capabilities, quotas, reset windows, and commands belong in `roster.yaml` and `AgentAdapter` implementations—never hardcode vendor limits in core logic.
4. **Windows & Cross-Platform Safety:** Prefer `pathlib.Path`, `sys.executable`, and explicit encoding (`utf-8`); avoid POSIX-only assumptions (`make`, `/tmp`, `git stash` edge cases).
5. **Preserve Existing Docs & Comments:** Maintain architectural docs in `docs/` in sync whenever schemas or state transitions change.
