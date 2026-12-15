"""Tests for priority scoring engine."""

from token_router.core.scoring import compute_score, priority_from_score, score_task
from token_router.models.task import ScoreBreakdown, Task


def test_compute_score_formula_and_bands() -> None:
    assert compute_score(ScoreBreakdown(criticality=5, blast_radius=5, complexity=5, irreversibility=5)) == 5.0
    assert compute_score(ScoreBreakdown(criticality=4, blast_radius=4, complexity=4, irreversibility=4)) == 4.0
    assert compute_score(ScoreBreakdown(criticality=3, blast_radius=3, complexity=3, irreversibility=3)) == 3.0
    assert compute_score(ScoreBreakdown(criticality=1, blast_radius=1, complexity=1, irreversibility=1)) == 1.0

    assert priority_from_score(4.0) == "P0"
    assert priority_from_score(3.99) == "P1"
    assert priority_from_score(3.0) == "P1"
    assert priority_from_score(2.0) == "P2"
    assert priority_from_score(1.9) == "P3"


def test_score_task_respects_priority_override() -> None:
    task = Task(
        id="T-001",
        title="Docs update",
        area="docs",
        factors=ScoreBreakdown(criticality=1, blast_radius=1, complexity=1, irreversibility=1),
        est_tokens=5000,
        priority_override="P1",
    )
    scored = score_task(task)
    assert scored.score == 1.0
    assert scored.priority == "P1"
