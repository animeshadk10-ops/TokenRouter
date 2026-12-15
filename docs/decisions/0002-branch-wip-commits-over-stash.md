# ADR 0002: Branch-Per-Task + WIP Commits Over `git stash`

- **Status:** Accepted
- **Date:** 2026-12-15

## Context
When a coding agent hits a quota limit mid-task, partial edits and untracked files must be preserved cleanly before handing off to another model.

## Decision
Isolate each task on its own branch (`tr/<task_id>-<slug>`). On mid-task quota cutoff or failure escalation, commit the working tree as a WIP commit (`wip(<task_id>): partial progress before handoff`) and reference that branch + commit SHA in `handoffs/<task_id>.md`. Merge into the target branch only after all priority gates pass.

## Alternatives Considered
- **`git stash` on cutoff:** Shares a global stack across branches, drops untracked files unless `-u` is passed, and risks merge/CRLF conflicts on Windows when switching tasks.

## Consequences
- Clean rollback and zero risk of losing untracked files during model handoffs.
- Git repository initialization (`git init`) is a prerequisite checked by `tr scan`.
