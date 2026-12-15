"""Tests for StateStore, `tr init`, and `tr scan`."""

from pathlib import Path

from typer.testing import CliRunner

from token_router.cli import app
from token_router.core.scanner import scan_workspace
from token_router.models.task import Plan, ScoreBreakdown, Task
from token_router.models.telemetry import UsageRecord
from token_router.state.store import StateStore

runner = CliRunner()


def test_cli_init_and_scan_flow(tmp_path: Path) -> None:
    res_init = runner.invoke(app, ["init", "--dir", str(tmp_path)])
    assert res_init.exit_code == 0
    assert (tmp_path / "roster.yaml").exists()
    assert (tmp_path / "policy.yaml").exists()
    assert (tmp_path / "AGENTS.md").exists()
    assert (tmp_path / ".tr").is_dir()

    # Running init again without --force preserves existing files
    (tmp_path / "AGENTS.md").write_text("custom rules\n", encoding="utf-8")
    res_init_2 = runner.invoke(app, ["init", "--dir", str(tmp_path)])
    assert res_init_2.exit_code == 0
    assert (tmp_path / "AGENTS.md").read_text(encoding="utf-8") == "custom rules\n"

    res_scan = runner.invoke(app, ["scan", "--dir", str(tmp_path)])
    assert res_scan.exit_code == 0
    assert "antigravity" in res_scan.stdout


def test_scan_fails_without_init(tmp_path: Path) -> None:
    res = runner.invoke(app, ["scan", "--dir", str(tmp_path)])
    assert res.exit_code == 1


def test_state_store_roundtrip_and_missing_binary_warning(tmp_path: Path) -> None:
    store = StateStore(tmp_path)
    store.ensure_dirs()
    (tmp_path / "roster.yaml").write_text(
        """roster:
  fake_cli:
    run: cli
    command: definitely_nonexistent_binary_xyz run
    tier: free
    quota: { tokens: 10000 }
    resets: daily
    data_policy: unknown
    last_checked: 2026-12-01
""",
        encoding="utf-8",
    )
    (tmp_path / "policy.yaml").write_text("policy:\n  default: free_only\n", encoding="utf-8")

    report = scan_workspace(store)
    assert report.git_initialized is False
    assert len(report.models) == 1
    assert report.models[0].binary_found is False
    assert report.models[0].is_stale is True

    plan = Plan(
        brief="Demo",
        tasks=[
            Task(
                id="T-001",
                title="Init",
                area="backend",
                factors=ScoreBreakdown(criticality=5, blast_radius=4, complexity=3, irreversibility=4),
                est_tokens=10_000,
            )
        ],
    )
    store.save_plan(plan)
    loaded = store.load_plan()
    assert loaded.tasks[0].id == "T-001"

    store.append_usage(
        UsageRecord(
            task_id="T-001",
            model="fake_cli",
            tokens_in=500,
            tokens_out=200,
            estimated_tokens=1000,
            outcome="success",
        )
    )
    assert len(store.usage_path.read_text(encoding="utf-8").splitlines()) == 1
