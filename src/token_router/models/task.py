"""Pydantic v2 models for tasks, plans, and schedules."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

from token_router.models.config import Priority

TaskStatus = Literal[
    "pending",
    "scheduled",
    "in_progress",
    "gate_failed",
    "handed_off",
    "completed",
    "blocked",
]


class ScoreBreakdown(BaseModel):
    """Four-factor priority inputs rated 1..5."""

    criticality: int = Field(ge=1, le=5)
    blast_radius: int = Field(ge=1, le=5)
    complexity: int = Field(ge=1, le=5)
    irreversibility: int = Field(ge=1, le=5)


class GateState(BaseModel):
    passed: bool = False
    failed_checks: list[str] = Field(default_factory=list)
    last_error: str | None = None


class HandoffEvent(BaseModel):
    from_model: str
    to_model: str | None = None
    reason: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    handoff_file: str


class Task(BaseModel):
    """Commit-sized unit of work managed by Token Router."""

    id: str
    title: str
    description: str = ""
    area: str
    tags: list[str] = Field(default_factory=list)
    factors: ScoreBreakdown
    score: float = 0.0
    priority: Priority = "P2"
    priority_override: Priority | None = None
    privacy_sensitive: bool = False
    depends_on: list[str] = Field(default_factory=list)
    est_tokens: int = Field(gt=0)
    est_requests: int = Field(default=1, ge=1)
    assigned: str | None = None
    status: TaskStatus = "pending"
    attempts: int = 0
    fix_rounds: int = 0
    handoff_count: int = 0
    branch: str | None = None
    commit_sha: str | None = None
    actual_tokens: int = 0
    actual_requests: int = 0
    gate: GateState = Field(default_factory=GateState)
    handoff_history: list[HandoffEvent] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    files_hint: list[str] = Field(default_factory=list)


class Plan(BaseModel):
    """Persisted .tr/plan.json artifact."""

    brief: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    planner_model: str = "manual"
    tasks: list[Task] = Field(default_factory=list)


class ScheduleSlot(BaseModel):
    task_id: str
    title: str
    priority: Priority
    area: str
    model: str | None = None
    est_tokens: int
    est_requests: int
    action: Literal["assign", "wait_reset", "handoff", "blocked"] = "assign"
    note: str = ""


class Schedule(BaseModel):
    """Persisted .tr/schedule.json artifact."""

    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    slots: list[ScheduleSlot] = Field(default_factory=list)
    remaining_quota: dict[str, int] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
