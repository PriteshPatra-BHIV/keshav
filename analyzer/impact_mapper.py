"""
Phase 4 — Impact Mapping

Rules:
- Takes the bottleneck task (from Phase 3)
- Lists all downstream affected_tasks from propagation_results
- Counts total impacted tasks
- If bottleneck is None → return empty impact map
- affected_tasks sorted for determinism
"""


from typing import Optional


def map_impact(
    bottleneck: Optional[dict],
    propagation_results: list[dict],
) -> dict:
    """
    Maps downstream impact for the bottleneck task.

    Args:
        bottleneck:          result from Phase 3 { task_id, impact_score, affected_tasks }
        propagation_results: list of { task_id, affected_tasks, impact_score }

    Returns:
        {
            "bottleneck_task_id": str | None,
            "affected_tasks":     list[str],   # sorted
            "impacted_count":     int
        }
    """
    if bottleneck is None:
        return {
            "bottleneck_task_id": None,
            "affected_tasks": [],
            "impacted_count": 0,
        }

    bottleneck_id = bottleneck["task_id"]

    # look up affected_tasks from propagation_results for the bottleneck
    affected = []
    for p in propagation_results:
        if p["task_id"] == bottleneck_id:
            affected = sorted(p.get("affected_tasks", []))
            break

    return {
        "bottleneck_task_id": bottleneck_id,
        "affected_tasks": affected,
        "impacted_count": len(affected),
    }
