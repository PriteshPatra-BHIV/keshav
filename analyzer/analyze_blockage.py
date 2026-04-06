"""
analyze_blockage — Main Entry Point

Wires all 6 phases together:
  Phase 1 → detect blocked tasks
  Phase 2 → trace root causes
  Phase 3 → detect bottleneck
  Phase 4 → map impact
  Phase 5 → structure output
  Phase 6 → aggregate summary (called inside Phase 5)

Input/Output match the INPUT CONTRACT and OUTPUT CONTRACT exactly.
No mutation of input. No randomness. Fully deterministic.
"""

import logging
from typing import Optional

from .blocked_task_detector import detect_blocked_tasks
from .root_cause_tracer import trace_root_causes
from .bottleneck_detector import detect_bottleneck
from .impact_mapper import map_impact
from .output_structurer import structure_output

logger = logging.getLogger(__name__)

_REQUIRED_FIELDS: dict[str, type] = {
    "execution_id": str,
    "tasks": list,
    "constraint_results": list,
    "propagation_results": list,
}


def _validate(input_data: dict) -> None:
    """Raises ValueError with a clear message on any contract violation."""
    if not isinstance(input_data, dict):
        raise ValueError(f"input_data must be a dict, got {type(input_data).__name__}")
    for field, expected_type in _REQUIRED_FIELDS.items():
        if field == "execution_id":
            if field not in input_data:
                raise ValueError(f"Missing required field: '{field}'")
            if not isinstance(input_data[field], expected_type):
                raise ValueError(
                    f"Field '{field}' must be {expected_type.__name__}, "
                    f"got {type(input_data[field]).__name__}"
                )


def analyze_blockage(input_data: dict) -> dict:
    """
    Main entry point. Accepts input contract, returns output contract.

    Args:
        input_data: {
            execution_id,
            tasks:               [{ task_id, depends_on }],
            constraint_results:  [{ task_id, is_valid, unsatisfied_dependencies }],
            propagation_results: [{ task_id, affected_tasks, impact_score }]
        }

    Returns:
        {
            execution_id,
            bottleneck:    { task_id, impact_score, root_cause },
            blocked_tasks: [{ task_id, root_cause }],
            summary:       { total_blocked_tasks, bottleneck_task_id, max_impact_score }
        }

    Raises:
        ValueError: if input_data is missing required fields or has wrong types.
    """
    _validate(input_data)

    execution_id        = input_data["execution_id"]
    tasks               = input_data.get("tasks", [])
    constraint_results  = input_data.get("constraint_results", [])
    propagation_results = input_data.get("propagation_results", [])

    logger.info("analyze_blockage started | execution_id=%s", execution_id)

    # Phase 1 — blocked task detection
    blocked_task_ids = detect_blocked_tasks(constraint_results)
    logger.info("Phase 1 complete | blocked_count=%d | ids=%s", len(blocked_task_ids), blocked_task_ids)

    # Phase 2 — root cause tracing
    root_causes = trace_root_causes(blocked_task_ids, tasks, constraint_results)
    logger.info("Phase 2 complete | root_causes=%s", root_causes)

    # Phase 3 — bottleneck detection
    bottleneck = detect_bottleneck(blocked_task_ids, propagation_results)
    logger.info("Phase 3 complete | bottleneck=%s", bottleneck["task_id"] if bottleneck else None)

    # Phase 4 — impact mapping
    impact = map_impact(bottleneck, propagation_results)
    logger.info("Phase 4 complete | impacted_count=%d", impact["impacted_count"])

    # Phase 5 + 6 — structure output + aggregate summary
    result = structure_output(execution_id, blocked_task_ids, root_causes, bottleneck, impact)
    logger.info("analyze_blockage complete | execution_id=%s", execution_id)
    return result
