"""Priority scoring engine: S = 0.4C + 0.3B + 0.2X + 0.1R."""

from __future__ import annotations

from token_router.models.config import Priority
from token_router.models.task import ScoreBreakdown, Task

WEIGHT_CRITICALITY = 0.4
WEIGHT_BLAST_RADIUS = 0.3
WEIGHT_COMPLEXITY = 0.2
WEIGHT_IRREVERSIBILITY = 0.1


def compute_score(factors: ScoreBreakdown) -> float:
    """Compute weighted priority score in [1.0, 5.0]."""
    raw = (
        WEIGHT_CRITICALITY * factors.criticality
        + WEIGHT_BLAST_RADIUS * factors.blast_radius
        + WEIGHT_COMPLEXITY * factors.complexity
        + WEIGHT_IRREVERSIBILITY * factors.irreversibility
    )
    return round(raw, 2)


def priority_from_score(score: float) -> Priority:
    """Map numeric score S to P0..P3 band."""
    if score >= 4.0:
        return "P0"
    if score >= 3.0:
        return "P1"
    if score >= 2.0:
        return "P2"
    return "P3"


def score_task(task: Task) -> Task:
    """Return a copy of task with computed score and priority (honoring override)."""
    score = compute_score(task.factors)
    priority = task.priority_override or priority_from_score(score)
    return task.model_copy(update={"score": score, "priority": priority})


def score_tasks(tasks: list[Task]) -> list[Task]:
    """Score a batch of tasks."""
    return [score_task(task) for task in tasks]
