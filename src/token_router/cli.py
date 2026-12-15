"""Typer CLI entrypoint (`tr`) for Token Router."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table
from yaml import YAMLError

from token_router import __version__
from token_router.core.scanner import scan_workspace
from token_router.state.store import StateStore, atomic_write_text
from token_router.templates import render_agents_md, render_policy_yaml, render_roster_yaml

app = typer.Typer(
    name="tr",
    help="Quota-aware CLI scheduler for AI coding tools.",
    no_args_is_help=True,
)
console = Console()


def _resolve_store(project_dir: Path | None) -> StateStore:
    return StateStore(project_dir or Path.cwd())


@app.command()
def version() -> None:
    """Show the installed Token Router version."""
    console.print(f"token-router {__version__}")


DirOption = Annotated[
    Path | None,
    typer.Option("--dir", "-d", help="Project directory (defaults to current working directory)."),
]


@app.command()
def init(
    project_dir: DirOption = None,
    force: Annotated[bool, typer.Option("--force", help="Overwrite existing config files.")] = False,
) -> None:
    """Create roster.yaml, policy.yaml, AGENTS.md, and the .tr/ state directory."""
    store = _resolve_store(project_dir)
    store.ensure_dirs()

    targets = [
        (store.roster_path, render_roster_yaml()),
        (store.policy_path, render_policy_yaml()),
        (store.agents_md_path, render_agents_md()),
    ]
    created: list[str] = []
    skipped: list[str] = []

    for path, content in targets:
        if path.exists() and not force:
            skipped.append(path.name)
            continue
        atomic_write_text(path, content)
        created.append(path.name)

    console.print(f"[green]Initialized[/green] Token Router in [bold]{store.root}[/bold]")
    if created:
        console.print(f"  Created: {', '.join(created)}")
    if skipped:
        console.print(f"  Kept existing: {', '.join(skipped)} (use --force to overwrite)")


@app.command()
def scan(project_dir: DirOption = None) -> None:
    """Validate roster.yaml and policy.yaml, check CLI binaries, and report warnings."""
    store = _resolve_store(project_dir)
    if not store.roster_path.exists() or not store.policy_path.exists():
        console.print("[red]Missing roster.yaml or policy.yaml.[/red] Run `tr init` first.")
        raise typer.Exit(code=1)

    try:
        report = scan_workspace(store)
    except (ValidationError, YAMLError) as exc:
        console.print(f"[red]Configuration error:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    table = Table(title=f"Token Router Scan ({report.policy_mode})")
    table.add_column("Model", style="bold")
    table.add_column("Run")
    table.add_column("Tier")
    table.add_column("Quota")
    table.add_column("Resets")
    table.add_column("Policy")
    table.add_column("Status")

    for item in report.models:
        quota_str = f"{item.quota_amount:,} {item.quota_unit}"
        status_parts: list[str] = []
        status_parts.append("CLI ok" if item.binary_found else f"missing '{item.binary}'")
        if item.is_stale:
            status_parts.append(f"stale ({item.age_days}d)")
        if item.data_policy == "unknown":
            status_parts.append("policy unknown")
        status_text = ", ".join(status_parts)
        style = "yellow" if item.warnings else "green"
        table.add_row(
            item.name,
            item.run,
            item.tier,
            quota_str,
            item.resets,
            item.data_policy,
            f"[{style}]{status_text}[/{style}]",
        )

    console.print(table)
    for warn in report.warnings:
        console.print(f"[yellow]Warning:[/yellow] {warn}")
    for item in report.models:
        for warn in item.warnings:
            console.print(f"[yellow]{item.name}:[/yellow] {warn}")


def _not_implemented(phase: str, command: str) -> None:
    console.print(f"[yellow]{command}[/yellow] is scheduled for {phase} and not implemented yet.")
    raise typer.Exit(code=2)


@app.command()
def plan(brief: str = typer.Argument(..., help="Project brief to break into tasks.")) -> None:
    """[Phase 1B] Break a brief into scored tasks and write .tr/plan.json."""
    _ = brief
    _not_implemented("Phase 1B", "tr plan")


@app.command()
def schedule() -> None:
    """[Phase 1B] Assign models and print the timeline forecast."""
    _not_implemented("Phase 1B", "tr schedule")


@app.command()
def approve() -> None:
    """[Phase 3] Review and approve paid-model plan changes."""
    _not_implemented("Phase 3", "tr approve")


@app.command()
def run() -> None:
    """[Phase 2] Dispatch tasks, run gates, write handoffs, and re-forecast."""
    _not_implemented("Phase 2", "tr run")


@app.command()
def status() -> None:
    """[Phase 2] Show task states, remaining quota, and spend."""
    _not_implemented("Phase 2", "tr status")


@app.command()
def handoff(task_id: str = typer.Argument(..., help="Task ID to hand off.")) -> None:
    """[Phase 2] Force a handoff for a chosen task."""
    _ = task_id
    _not_implemented("Phase 2", "tr handoff")


@app.command()
def report() -> None:
    """[Phase 2/4] Print token savings and the decision log."""
    _not_implemented("Phase 2", "tr report")
