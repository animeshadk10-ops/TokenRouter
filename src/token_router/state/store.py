"""Atomic file-based state persistence for Token Router."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel

from token_router.models.config import PolicyConfig, RosterConfig
from token_router.models.task import Plan, Schedule
from token_router.models.telemetry import DecisionRecord, UsageRecord

TModel = TypeVar("TModel", bound=BaseModel)


def atomic_write_text(path: Path, content: str) -> None:
    """Write text atomically using a temporary file in the same directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


class StateStore:
    """Manages configuration and .tr/ state files for a project root."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.tr_dir = self.root / ".tr"
        self.handoffs_dir = self.root / "handoffs"
        self.logs_dir = self.tr_dir / "logs"
        self.prompts_dir = self.tr_dir / "prompts"

    @property
    def roster_path(self) -> Path:
        return self.root / "roster.yaml"

    @property
    def policy_path(self) -> Path:
        return self.root / "policy.yaml"

    @property
    def agents_md_path(self) -> Path:
        return self.root / "AGENTS.md"

    @property
    def plan_path(self) -> Path:
        return self.tr_dir / "plan.json"

    @property
    def schedule_path(self) -> Path:
        return self.tr_dir / "schedule.json"

    @property
    def usage_path(self) -> Path:
        return self.tr_dir / "usage.jsonl"

    @property
    def decisions_path(self) -> Path:
        return self.tr_dir / "decisions.jsonl"

    @property
    def repo_map_path(self) -> Path:
        return self.tr_dir / "repo-map.md"

    @property
    def contract_path(self) -> Path:
        return self.tr_dir / "contract.yaml"

    def ensure_dirs(self) -> None:
        for directory in (self.tr_dir, self.handoffs_dir, self.logs_dir, self.prompts_dir):
            directory.mkdir(parents=True, exist_ok=True)

    def load_roster(self) -> RosterConfig:
        raw = yaml.safe_load(self.roster_path.read_text(encoding="utf-8")) or {}
        return RosterConfig.model_validate(raw)

    def load_policy(self) -> PolicyConfig:
        raw = yaml.safe_load(self.policy_path.read_text(encoding="utf-8")) or {}
        return PolicyConfig.model_validate(raw)

    def save_json(self, path: Path, model: BaseModel) -> None:
        atomic_write_text(path, model.model_dump_json(indent=2) + "\n")

    def load_json(self, path: Path, model_cls: type[TModel]) -> TModel:
        return model_cls.model_validate_json(path.read_text(encoding="utf-8"))

    def load_plan(self) -> Plan:
        return self.load_json(self.plan_path, Plan)

    def save_plan(self, plan: Plan) -> None:
        self.save_json(self.plan_path, plan)

    def load_schedule(self) -> Schedule:
        return self.load_json(self.schedule_path, Schedule)

    def save_schedule(self, schedule: Schedule) -> None:
        self.save_json(self.schedule_path, schedule)

    def append_jsonl(self, path: Path, record: BaseModel) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(record.model_dump_json() + "\n")

    def append_usage(self, record: UsageRecord) -> None:
        self.append_jsonl(self.usage_path, record)

    def append_decision(self, record: DecisionRecord) -> None:
        self.append_jsonl(self.decisions_path, record)
