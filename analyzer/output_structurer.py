"""
Phase 5 — Deterministic Output Structuring

Rules:
- Takes results from Phases 1-4
- Assembles the final output matching the OUTPUT CONTRACT exactly
- All lists sorted by task_id
- All dict keys in fixed order
- No variation across runs
- Uses aggregate_summary (Phase 6) for the summary block
"""

from typing import Optional
from .aggregator import aggregate_summary


def structure_output(
    execution_id: str,
    blocked_task_ids: list[str],
    root_causes: dict[str, str],
    bottleneck: Optional[dict],
    impact: dict,
) -> dict:
    """
    Assembles deterministic final output from all phase results.

    Args:
        execution_id:     from input contract
        blocked_task_ids: sorted list from Phase 1
        root_causes:      task_id -> root_cause_task_id from Phase 2
        bottleneck:       { task_id, impact_score, affected_tasks } from Phase 3
        impact:           { bottleneck_task_id, affected_tasks, impacted_count } from Phase 4

    Returns:
        Strictly ordered output dict matching OUTPUT CONTRACT
    """
    # blocked_tasks — sorted by task_id (Phase 1 already sorted, enforce again)
    blocked_tasks = sorted(
        [
            {
                "task_id": tid,
                "root_cause": root_causes.get(tid, tid),
            }
            for tid in blocked_task_ids
        ],
        key=lambda x: x["task_id"],
    )

    # bottleneck block
    if bottleneck is not None:
        bottleneck_block = {
            "task_id": bottleneck["task_id"],
            "impact_score": bottleneck["impact_score"],
            "root_cause": root_causes.get(bottleneck["task_id"], bottleneck["task_id"]),
        }
    else:
        bottleneck_block = {
            "task_id": None,
            "impact_score": 0,
            "root_cause": None,
        }

    # summary block — delegated to Phase 6 aggregator
    summary = aggregate_summary(blocked_task_ids, bottleneck)

    return {
        "execution_id": execution_id,
        "bottleneck": bottleneck_block,
        "blocked_tasks": blocked_tasks,
        "summary": summary,
    }
