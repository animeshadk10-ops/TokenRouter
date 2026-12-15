"""Pydantic v2 models for adapter execution results, usage logs, and approval decisions."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field

AdapterStatus = Literal[
    "success",
    "quota_exhausted",
    "rate_limited_short",
    "failed",
    "manual_required",
]


class AdapterResult(BaseModel):
    status: AdapterStatus
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    requests_used: int = Field(default=1, ge=0)
    exit_code: int = 0
    summary: str = ""
    error_output: str = ""
    raw_log_path: str | None = None


class UsageRecord(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    task_id: str
    model: str
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    requests_used: int = Field(default=1, ge=0)
    estimated_tokens: int = Field(default=0, ge=0)
    outcome: AdapterStatus
    cost_usd: float = Field(default=0.0, ge=0.0)


class DecisionRecord(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    kind: Literal["paid_approval", "paid_rejection", "escalation", "privacy_override"]
    scope: str
    models: list[str] = Field(default_factory=list)
    est_cost_usd: float = Field(default=0.0, ge=0.0)
    approved: bool
    note: str = ""
