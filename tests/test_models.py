"""Tests for configuration and task Pydantic models."""

from datetime import date

import pytest
from pydantic import ValidationError

from token_router.models.config import (
    ModelEntry,
    PolicyConfig,
    QuotaSpec,
    RosterConfig,
    parse_context_size,
)


def test_parse_context_size_shorthands() -> None:
    assert parse_context_size("128k") == 128_000
    assert parse_context_size("1m") == 1_000_000
    assert parse_context_size(64_000) == 64_000


def test_quota_spec_accepts_shorthand_units() -> None:
    q_tok = QuotaSpec.model_validate({"tokens": 500_000})
    assert q_tok.amount == 500_000
    assert q_tok.unit == "tokens"
    assert q_tok.to_equivalent_tokens() == 500_000

    q_req = QuotaSpec.model_validate({"requests": 100, "tokens_per_unit": 10_000})
    assert q_req.amount == 100
    assert q_req.unit == "requests"
    assert q_req.to_equivalent_tokens() == 1_000_000


def test_model_entry_requires_command_for_cli() -> None:
    with pytest.raises(ValidationError):
        ModelEntry(
            run="cli",
            command="",
            quota=QuotaSpec(amount=1000, unit="tokens"),
            last_checked=date(2026, 12, 15),
        )


def test_roster_stale_models() -> None:
    roster = RosterConfig(
        roster={
            "fresh": ModelEntry(
                run="manual",
                quota=QuotaSpec(amount=50, unit="requests"),
                last_checked=date(2026, 12, 14),
            ),
            "stale": ModelEntry(
                run="manual",
                quota=QuotaSpec(amount=50, unit="requests"),
                last_checked=date(2026, 12, 1),
            ),
        }
    )
    assert roster.stale_models(today=date(2026, 12, 15)) == ["stale"]


def test_policy_rejects_bad_tier_budget_sum() -> None:
    with pytest.raises(ValidationError):
        PolicyConfig.model_validate(
            {
                "policy": {
                    "tiers": {
                        "P0": {"budget_pct": 60},
                        "P1": {"budget_pct": 30},
                        "P2": {"budget_pct": 15},
                        "P3": {"budget_pct": 5},
                    }
                }
            }
        )
