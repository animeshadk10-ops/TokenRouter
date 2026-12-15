"""Pydantic v2 models for roster.yaml and policy.yaml."""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

RunMode = Literal["cli", "manual", "api", "local", "fake"]
TierKind = Literal["free", "paid"]
DataPolicy = Literal["none", "may_train", "unknown"]
ResetWindow = Literal["hourly", "5h", "daily", "weekly", "monthly"]
QuotaUnit = Literal["tokens", "requests", "credits"]
PolicyMode = Literal["free_only", "pro"]
Priority = Literal["P0", "P1", "P2", "P3"]
ContextLevel = Literal["full", "slice", "minimal", "single"]
ReviewKind = Literal["cross_model", "security_gate", "lint"]
StackPreset = Literal["generic", "react_fastapi", "python"]


def parse_context_size(value: str | int) -> int:
    """Convert shorthand context sizes like '128k' or '1m' into token counts."""
    if isinstance(value, int):
        if value <= 0:
            raise ValueError("context size must be positive")
        return value
    raw = str(value).strip().lower()
    if raw.endswith("k"):
        return int(float(raw[:-1]) * 1_000)
    if raw.endswith("m"):
        return int(float(raw[:-1]) * 1_000_000)
    parsed = int(raw)
    if parsed <= 0:
        raise ValueError("context size must be positive")
    return parsed


class QuotaSpec(BaseModel):
    """Remaining budget for a roster model across heterogeneous units."""

    amount: int = Field(ge=0)
    unit: QuotaUnit = "tokens"
    tokens_per_unit: int = Field(default=15_000, gt=0)

    @model_validator(mode="before")
    @classmethod
    def _normalize_shorthand(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if "amount" in data:
            return data
        for unit_key in ("tokens", "requests", "credits"):
            if unit_key in data:
                normalized = dict(data)
                normalized["amount"] = normalized.pop(unit_key)
                normalized["unit"] = unit_key
                return normalized
        raise ValueError("quota must specify 'amount' or one of 'tokens', 'requests', 'credits'")

    def to_equivalent_tokens(self) -> int:
        """Convert quota to token-equivalent budget for cross-unit comparison."""
        if self.unit == "tokens":
            return self.amount
        return self.amount * self.tokens_per_unit


class ModelEntry(BaseModel):
    """Single agent/model configuration in roster.yaml."""

    run: RunMode = "cli"
    command: str = ""
    args_template: list[str] = Field(default_factory=list)
    tier: TierKind = "free"
    quota: QuotaSpec
    resets: ResetWindow = "daily"
    context: str | int = "128k"
    strengths: list[str] = Field(default_factory=list)
    data_policy: DataPolicy = "unknown"
    last_checked: date
    k_model: float = Field(default=1.0, gt=0.0)
    cost_per_mtok_usd: float = Field(default=0.0, ge=0.0)
    probe_command: str | None = None
    quota_patterns: list[str] = Field(
        default_factory=lambda: ["rate limit", "quota exceeded", "limit reached", "429"]
    )

    @model_validator(mode="after")
    def _validate_command_for_cli(self) -> ModelEntry:
        if self.run == "cli" and not self.command.strip():
            raise ValueError("command is required when run='cli'")
        parse_context_size(self.context)
        return self

    @property
    def context_tokens(self) -> int:
        return parse_context_size(self.context)

    @property
    def reset_class(self) -> Literal["short", "long"]:
        """Short resets (~<=5h) wait; long resets (daily+) evict immediately."""
        return "short" if self.resets in ("hourly", "5h") else "long"


class RosterConfig(BaseModel):
    """Root schema for roster.yaml."""

    roster: dict[str, ModelEntry] = Field(default_factory=dict)

    def stale_models(self, *, today: date | None = None, max_age_days: int = 7) -> list[str]:
        ref = today or date.today()
        return [
            name
            for name, entry in self.roster.items()
            if (ref - entry.last_checked).days >= max_age_days
        ]


class PaidPolicy(BaseModel):
    require_approval: bool = True
    allow_auto_escalate: bool = False
    spend_cap_usd: float = Field(default=5.0, ge=0.0)
    approve_scope: Literal["per_area", "all"] = "per_area"


class TierPolicy(BaseModel):
    budget_pct: int = Field(ge=0, le=100)
    context: ContextLevel = "slice"
    retries: int = Field(default=2, ge=0)
    review: ReviewKind = "security_gate"


class PlannerPolicy(BaseModel):
    model: str = "antigravity"
    mode: Literal["auto", "cli_headless", "manual_paste"] = "auto"
    max_task_tokens: int = Field(default=60_000, gt=0)


class PolicyRules(BaseModel):
    never: dict[str, list[str]] = Field(default_factory=dict)
    prefer: dict[str, list[str]] = Field(default_factory=dict)


class PolicyLimits(BaseModel):
    max_fix_rounds: int = Field(default=3, ge=1)
    max_handoff_retries: int = Field(default=2, ge=1)
    stop_at_quota_share_pct: int = Field(default=80, ge=10, le=100)


class GateCommands(BaseModel):
    preset: StackPreset = "react_fastapi"
    build_lint: list[str] = Field(default_factory=list)
    unit_tests: list[str] = Field(default_factory=list)
    contract_tests: list[str] = Field(default_factory=list)
    secret_scan: list[str] = Field(default_factory=list)
    dependency_audit: list[str] = Field(default_factory=list)
    static_analysis: list[str] = Field(default_factory=list)


def _default_tiers() -> dict[Priority, TierPolicy]:
    return {
        "P0": TierPolicy(budget_pct=50, context="full", retries=3, review="cross_model"),
        "P1": TierPolicy(budget_pct=30, context="slice", retries=2, review="security_gate"),
        "P2": TierPolicy(budget_pct=15, context="minimal", retries=1, review="security_gate"),
        "P3": TierPolicy(budget_pct=5, context="single", retries=1, review="lint"),
    }


class PolicyBody(BaseModel):
    default: PolicyMode = "free_only"
    safety_margin_pct: int = Field(default=20, ge=0, le=90)
    planner: PlannerPolicy = Field(default_factory=PlannerPolicy)
    paid: PaidPolicy = Field(default_factory=PaidPolicy)
    tiers: dict[Priority, TierPolicy] = Field(default_factory=_default_tiers)
    rules: PolicyRules = Field(default_factory=PolicyRules)
    limits: PolicyLimits = Field(default_factory=PolicyLimits)
    gates: GateCommands = Field(default_factory=GateCommands)

    @model_validator(mode="after")
    def _validate_tier_budgets(self) -> PolicyBody:
        total = sum(tier.budget_pct for tier in self.tiers.values())
        if total != 100:
            raise ValueError(f"tiers budget_pct must sum to 100, got {total}")
        return self


class PolicyConfig(BaseModel):
    """Root schema for policy.yaml."""

    policy: PolicyBody = Field(default_factory=PolicyBody)
