"""
Phase 6 — Aggregation Summary

Rules:
- Compute summary block from phase results directly
- total_blocked_tasks  → count of blocked task IDs
- bottleneck_task_id   → task_id of bottleneck (None if no bottleneck)
- max_impact_score     → impact_score of bottleneck (0 if no bottleneck)
- Output is always a fixed-key dict — no variation
"""


from typing import Optional


def aggregate_summary(
    blocked_task_ids: list[str],
    bottleneck: Optional[dict],
) -> dict:
    """
    Generates the aggregation summary block.

    Args:
        blocked_task_ids: sorted list of blocked task IDs (from Phase 1)
        bottleneck:       { task_id, impact_score, affected_tasks } from Phase 3
                          or None if no blocked tasks exist

    Returns:
        {
            "total_blocked_tasks": int,
            "bottleneck_task_id":  str | None,
            "max_impact_score":    int | float
        }
    """
    return {
        "total_blocked_tasks": len(blocked_task_ids),
        "bottleneck_task_id": bottleneck["task_id"] if bottleneck else None,
        "max_impact_score": bottleneck["impact_score"] if bottleneck else 0,
    }
