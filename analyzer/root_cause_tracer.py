"""
Phase 2 — Root Cause Tracing

Rules:
- For each blocked task, traverse dependencies backward
- Find the FIRST task where:
    - dependency is invalid (is_valid = false)
    - or dependency is missing from task list entirely
- That first broken node = root cause
- If a task has no dependencies and is itself invalid → it is its own root cause
"""

from collections import deque
from typing import Optional


def trace_root_causes(
    blocked_task_ids: list[str],
    tasks: list[dict],
    constraint_results: list[dict],
) -> dict[str, str]:
    """
    For each blocked task, traces backward through dependencies to find root cause.

    Args:
        blocked_task_ids:   sorted list of blocked task IDs (from Phase 1)
        tasks:              list of { task_id, depends_on }
        constraint_results: list of { task_id, is_valid, unsatisfied_dependencies }

    Returns:
        dict mapping task_id → root_cause_task_id (deterministic)
    """
    # build lookup maps once
    validity   = {e["task_id"]: e.get("is_valid", True) for e in constraint_results}
    depends_on = {t["task_id"]: sorted(t.get("depends_on", [])) for t in tasks}
    known_tasks = set(depends_on.keys())

    def find_root_cause(task_id: str) -> str:
        visited: set[str] = set()
        last_invalid = task_id  # tracks deepest invalid node found so far

        # deque for O(1) front insertion instead of O(n) list prepend
        queue: deque[str] = deque(sorted(depends_on.get(task_id, [])))

        while queue:
            current = queue.popleft()

            # missing from task list entirely → definitive root cause
            if current not in known_tasks:
                return current

            # already seen → skip (handles circular and self deps)
            if current in visited:
                continue
            visited.add(current)

            if not validity.get(current, True):
                # invalid node found — record it and keep traversing deeper
                last_invalid = current
                # prepend children to front so we go depth-first into this branch
                queue.extendleft(reversed(sorted(depends_on.get(current, []))))
            # valid nodes are not root causes — stop traversing that branch

        return last_invalid

    return {task_id: find_root_cause(task_id) for task_id in blocked_task_ids}
