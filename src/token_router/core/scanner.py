"""Workspace and roster health scanner for `tr scan`."""

from __future__ import annotations

import shlex
import shutil
from datetime import date

from pydantic import BaseModel, Field

from token_router.models.config import DataPolicy, PolicyMode, ResetWindow, RunMode, TierKind
from token_router.state.store import StateStore


class ScanModelReport(BaseModel):
    name: str
    run: RunMode
    tier: TierKind
    quota_amount: int
    quota_unit: str
    resets: ResetWindow
    data_policy: DataPolicy
    last_checked: date
    age_days: int
    is_stale: bool
    binary: str | None = None
    binary_found: bool = True
    warnings: list[str] = Field(default_factory=list)


class ScanReport(BaseModel):
    project_root: str
    policy_mode: PolicyMode
    git_initialized: bool
    models: list[ScanModelReport] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def scan_workspace(
    store: StateStore,
    *,
    today: date | None = None,
    stale_days: int = 7,
) -> ScanReport:
    """Validate roster & policy files, check tool availability, and surface warnings."""
    ref = today or date.today()
    roster = store.load_roster()
    policy = store.load_policy()
    git_ok = (store.root / ".git").exists()

    global_warnings: list[str] = []
    if not git_ok:
        global_warnings.append("Git repository not initialized; run `git init` before `tr run`.")

    model_reports: list[ScanModelReport] = []
    for name, entry in roster.roster.items():
        age_days = max(0, (ref - entry.last_checked).days)
        is_stale = age_days >= stale_days
        warnings: list[str] = []

        binary_name: str | None = None
        binary_found = True
        if entry.run == "cli" and entry.command.strip():
            parts = shlex.split(entry.command, posix=False)
            binary_name = parts[0].strip("\"'")
            binary_found = shutil.which(binary_name) is not None
            if not binary_found:
                warnings.append(f"CLI binary '{binary_name}' not found on PATH.")
        elif entry.run == "manual":
            warnings.append("Manual-paste adapter: prompts will require interactive copy/paste.")

        if is_stale:
            warnings.append(f"Quota entry is stale ({age_days} days since last_checked).")
        if entry.data_policy == "unknown":
            warnings.append("data_policy is 'unknown'; set 'none' or 'may_train' before P0 tasks.")
        if entry.tier == "paid" and policy.policy.default == "free_only":
            warnings.append("Paid model is inactive while policy.default is 'free_only'.")

        model_reports.append(
            ScanModelReport(
                name=name,
                run=entry.run,
                tier=entry.tier,
                quota_amount=entry.quota.amount,
                quota_unit=entry.quota.unit,
                resets=entry.resets,
                data_policy=entry.data_policy,
                last_checked=entry.last_checked,
                age_days=age_days,
                is_stale=is_stale,
                binary=binary_name,
                binary_found=binary_found,
                warnings=warnings,
            )
        )

    return ScanReport(
        project_root=str(store.root),
        policy_mode=policy.policy.default,
        git_initialized=git_ok,
        models=model_reports,
        warnings=global_warnings,
    )
