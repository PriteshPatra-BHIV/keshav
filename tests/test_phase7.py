"""
Tests for Phase 7 — Edge Case Coverage

All tests run end-to-end through analyze_blockage(input).
Covers every edge case from the spec:
  1. Multiple root causes
  2. Deep dependency chains
  3. Disconnected blocked components
  4. No blocked tasks
  5. All tasks blocked
  6. Circular dependency
  7. Self dependency
  8. Missing dependency (not in task list)
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.analyze_blockage import analyze_blockage


# ── helpers ───────────────────────────────────────────────────────────────────

def make_task(task_id, depends_on=None):
    return {"task_id": task_id, "depends_on": depends_on or []}

def make_constraint(task_id, is_valid, unsatisfied=None):
    return {"task_id": task_id, "is_valid": is_valid, "unsatisfied_dependencies": unsatisfied or []}

def make_propagation(task_id, affected_tasks=None, impact_score=0):
    return {"task_id": task_id, "affected_tasks": affected_tasks or [], "impact_score": impact_score}

def build_input(execution_id, tasks, constraints, propagations):
    return {
        "execution_id": execution_id,
        "tasks": tasks,
        "constraint_results": constraints,
        "propagation_results": propagations,
    }


# ── edge case 1: multiple root causes ─────────────────────────────────────────

def test_multiple_root_causes():
    """
    Two independent blocked chains each with their own root cause.
    T2 blocked because T1 invalid.
    T4 blocked because T3 invalid.
    Root causes: T2->T1, T4->T3. Bottleneck: T4 (higher score).
    """
    input_data = build_input(
        "exec-multi-root",
        tasks=[
            make_task("T1"),
            make_task("T2", ["T1"]),
            make_task("T3"),
            make_task("T4", ["T3"]),
        ],
        constraints=[
            make_constraint("T1", False),
            make_constraint("T2", False, ["T1"]),
            make_constraint("T3", False),
            make_constraint("T4", False, ["T3"]),
        ],
        propagations=[
            make_propagation("T1", ["T2"], impact_score=3),
            make_propagation("T2", [],     impact_score=1),
            make_propagation("T3", ["T4"], impact_score=8),
            make_propagation("T4", [],     impact_score=2),
        ],
    )
    result = analyze_blockage(input_data)

    blocked_ids = [t["task_id"] for t in result["blocked_tasks"]]
    assert blocked_ids == ["T1", "T2", "T3", "T4"]

    root_map = {t["task_id"]: t["root_cause"] for t in result["blocked_tasks"]}
    assert root_map["T2"] == "T1"
    assert root_map["T4"] == "T3"

    # T3 has highest impact_score (8) among blocked
    assert result["bottleneck"]["task_id"] == "T3"
    assert result["bottleneck"]["impact_score"] == 8
    assert result["summary"]["total_blocked_tasks"] == 4


# ── edge case 2: deep dependency chain ────────────────────────────────────────

def test_deep_dependency_chain():
    """
    T5 -> T4 -> T3 -> T2 -> T1. T1 is the only invalid task.
    All downstream tasks blocked. Root cause for all = T1.
    """
    input_data = build_input(
        "exec-deep-chain",
        tasks=[
            make_task("T1"),
            make_task("T2", ["T1"]),
            make_task("T3", ["T2"]),
            make_task("T4", ["T3"]),
            make_task("T5", ["T4"]),
        ],
        constraints=[
            make_constraint("T1", False),
            make_constraint("T2", False, ["T1"]),
            make_constraint("T3", False, ["T2"]),
            make_constraint("T4", False, ["T3"]),
            make_constraint("T5", False, ["T4"]),
        ],
        propagations=[
            make_propagation("T1", ["T2", "T3", "T4", "T5"], impact_score=10),
            make_propagation("T2", ["T3", "T4", "T5"],       impact_score=7),
            make_propagation("T3", ["T4", "T5"],             impact_score=4),
            make_propagation("T4", ["T5"],                   impact_score=2),
            make_propagation("T5", [],                       impact_score=0),
        ],
    )
    result = analyze_blockage(input_data)

    root_map = {t["task_id"]: t["root_cause"] for t in result["blocked_tasks"]}
    for tid in ["T2", "T3", "T4", "T5"]:
        assert root_map[tid] == "T1", f"{tid} root cause should be T1"

    assert result["bottleneck"]["task_id"] == "T1"
    assert result["bottleneck"]["impact_score"] == 10
    assert result["summary"]["total_blocked_tasks"] == 5


# ── edge case 3: disconnected blocked components ──────────────────────────────

def test_disconnected_blocked_components():
    """
    Two completely isolated blocked subgraphs with no shared nodes.
    Group A: A1 -> A2. Group B: B1 -> B2.
    """
    input_data = build_input(
        "exec-disconnected",
        tasks=[
            make_task("A1"),
            make_task("A2", ["A1"]),
            make_task("B1"),
            make_task("B2", ["B1"]),
        ],
        constraints=[
            make_constraint("A1", False),
            make_constraint("A2", False, ["A1"]),
            make_constraint("B1", False),
            make_constraint("B2", False, ["B1"]),
        ],
        propagations=[
            make_propagation("A1", ["A2"], impact_score=5),
            make_propagation("A2", [],     impact_score=1),
            make_propagation("B1", ["B2"], impact_score=9),
            make_propagation("B2", [],     impact_score=2),
        ],
    )
    result = analyze_blockage(input_data)

    blocked_ids = [t["task_id"] for t in result["blocked_tasks"]]
    assert blocked_ids == ["A1", "A2", "B1", "B2"]

    root_map = {t["task_id"]: t["root_cause"] for t in result["blocked_tasks"]}
    assert root_map["A2"] == "A1"
    assert root_map["B2"] == "B1"

    assert result["bottleneck"]["task_id"] == "B1"
    assert result["summary"]["total_blocked_tasks"] == 4


# ── edge case 4: no blocked tasks ─────────────────────────────────────────────

def test_no_blocked_tasks():
    """
    All tasks valid. No blocked tasks, no bottleneck, summary all zero/None.
    """
    input_data = build_input(
        "exec-no-blocked",
        tasks=[make_task("T1"), make_task("T2", ["T1"])],
        constraints=[
            make_constraint("T1", True),
            make_constraint("T2", True),
        ],
        propagations=[
            make_propagation("T1", ["T2"], impact_score=5),
            make_propagation("T2", [],     impact_score=0),
        ],
    )
    result = analyze_blockage(input_data)

    assert result["blocked_tasks"] == []
    assert result["bottleneck"]["task_id"] is None
    assert result["bottleneck"]["impact_score"] == 0
    assert result["bottleneck"]["root_cause"] is None
    assert result["summary"]["total_blocked_tasks"] == 0
    assert result["summary"]["bottleneck_task_id"] is None
    assert result["summary"]["max_impact_score"] == 0


# ── edge case 5: all tasks blocked ────────────────────────────────────────────

def test_all_tasks_blocked():
    """
    Every task is invalid. All appear in blocked_tasks.
    Bottleneck = task with highest impact_score.
    """
    input_data = build_input(
        "exec-all-blocked",
        tasks=[make_task("T1"), make_task("T2"), make_task("T3")],
        constraints=[
            make_constraint("T1", False),
            make_constraint("T2", False),
            make_constraint("T3", False),
        ],
        propagations=[
            make_propagation("T1", ["T2", "T3"], impact_score=4),
            make_propagation("T2", ["T3"],        impact_score=7),
            make_propagation("T3", [],            impact_score=1),
        ],
    )
    result = analyze_blockage(input_data)

    blocked_ids = [t["task_id"] for t in result["blocked_tasks"]]
    assert blocked_ids == ["T1", "T2", "T3"]
    assert result["summary"]["total_blocked_tasks"] == 3
    assert result["bottleneck"]["task_id"] == "T2"
    assert result["bottleneck"]["impact_score"] == 7


# ── edge case 6: circular dependency ─────────────────────────────────────────

def test_circular_dependency():
    """
    T1 -> T2 -> T1 (circular). Both blocked.
    Must not loop forever. Output must be deterministic.
    """
    input_data = build_input(
        "exec-circular",
        tasks=[
            make_task("T1", ["T2"]),
            make_task("T2", ["T1"]),
        ],
        constraints=[
            make_constraint("T1", False),
            make_constraint("T2", False),
        ],
        propagations=[
            make_propagation("T1", ["T2"], impact_score=5),
            make_propagation("T2", ["T1"], impact_score=5),
        ],
    )
    result = analyze_blockage(input_data)

    # both blocked
    blocked_ids = [t["task_id"] for t in result["blocked_tasks"]]
    assert "T1" in blocked_ids
    assert "T2" in blocked_ids

    # root causes must be valid task IDs (no crash, no infinite loop)
    root_map = {t["task_id"]: t["root_cause"] for t in result["blocked_tasks"]}
    assert root_map["T1"] in ("T1", "T2")
    assert root_map["T2"] in ("T1", "T2")

    # tie-break: T1 wins (lexicographically lower)
    assert result["bottleneck"]["task_id"] == "T1"
    assert result["summary"]["total_blocked_tasks"] == 2


# ── edge case 7: self dependency ──────────────────────────────────────────────

def test_self_dependency():
    """
    T1 depends on itself. Blocked. Must not loop. Root cause = T1.
    """
    input_data = build_input(
        "exec-self-dep",
        tasks=[make_task("T1", ["T1"])],
        constraints=[make_constraint("T1", False)],
        propagations=[make_propagation("T1", [], impact_score=3)],
    )
    result = analyze_blockage(input_data)

    assert result["summary"]["total_blocked_tasks"] == 1
    assert result["blocked_tasks"][0]["task_id"] == "T1"
    assert result["blocked_tasks"][0]["root_cause"] == "T1"
    assert result["bottleneck"]["task_id"] == "T1"


# ── edge case 8: missing dependency ──────────────────────────────────────────

def test_missing_dependency():
    """
    T2 depends on GHOST which does not exist in task list.
    Root cause = GHOST (missing node).
    """
    input_data = build_input(
        "exec-missing-dep",
        tasks=[make_task("T2", ["GHOST"])],
        constraints=[make_constraint("T2", False, ["GHOST"])],
        propagations=[make_propagation("T2", [], impact_score=6)],
    )
    result = analyze_blockage(input_data)

    assert result["summary"]["total_blocked_tasks"] == 1
    assert result["blocked_tasks"][0]["task_id"] == "T2"
    assert result["blocked_tasks"][0]["root_cause"] == "GHOST"
    assert result["bottleneck"]["task_id"] == "T2"


