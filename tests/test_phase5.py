"""
Tests for Phase 5 — Deterministic Output Structuring
"""

import sys
import os
import json
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.output_structurer import structure_output


# ── helpers ───────────────────────────────────────────────────────────────────

def make_bottleneck(task_id, impact_score, affected_tasks=None):
    return {"task_id": task_id, "impact_score": impact_score, "affected_tasks": affected_tasks or []}

def make_impact(bottleneck_task_id, affected_tasks=None, impacted_count=0):
    return {"bottleneck_task_id": bottleneck_task_id, "affected_tasks": affected_tasks or [], "impacted_count": impacted_count}


# ── tests ─────────────────────────────────────────────────────────────────────

def test_output_contract_keys():
    """Output must have exactly: execution_id, bottleneck, blocked_tasks, summary"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T1"],
        root_causes={"T1": "T1"},
        bottleneck=make_bottleneck("T1", 5),
        impact=make_impact("T1", ["T2"], 1),
    )
    assert set(result.keys()) == {"execution_id", "bottleneck", "blocked_tasks", "summary"}


def test_bottleneck_block_keys():
    """bottleneck block must have exactly: task_id, impact_score, root_cause"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T1"],
        root_causes={"T1": "T1"},
        bottleneck=make_bottleneck("T1", 5),
        impact=make_impact("T1"),
    )
    assert set(result["bottleneck"].keys()) == {"task_id", "impact_score", "root_cause"}


def test_summary_block_keys():
    """summary block must have exactly: total_blocked_tasks, bottleneck_task_id, max_impact_score"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T1"],
        root_causes={"T1": "T1"},
        bottleneck=make_bottleneck("T1", 5),
        impact=make_impact("T1"),
    )
    assert set(result["summary"].keys()) == {"total_blocked_tasks", "bottleneck_task_id", "max_impact_score"}


def test_blocked_tasks_sorted_by_task_id():
    """blocked_tasks list must be sorted by task_id"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T3", "T1", "T2"],
        root_causes={"T1": "T1", "T2": "T1", "T3": "T1"},
        bottleneck=make_bottleneck("T1", 5),
        impact=make_impact("T1"),
    )
    ids = [t["task_id"] for t in result["blocked_tasks"]]
    assert ids == sorted(ids)


def test_no_blocked_tasks():
    """No blocked tasks -> empty blocked_tasks, None bottleneck"""
    result = structure_output(
        execution_id="exec-empty",
        blocked_task_ids=[],
        root_causes={},
        bottleneck=None,
        impact=make_impact(None),
    )
    assert result["blocked_tasks"] == []
    assert result["bottleneck"]["task_id"] is None
    assert result["bottleneck"]["impact_score"] == 0
    assert result["bottleneck"]["root_cause"] is None
    assert result["summary"]["total_blocked_tasks"] == 0
    assert result["summary"]["bottleneck_task_id"] is None
    assert result["summary"]["max_impact_score"] == 0


def test_summary_counts_correctly():
    """total_blocked_tasks and max_impact_score must match inputs"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T1", "T2", "T3"],
        root_causes={"T1": "T1", "T2": "T1", "T3": "T1"},
        bottleneck=make_bottleneck("T1", 42),
        impact=make_impact("T1", ["T2", "T3"], 2),
    )
    assert result["summary"]["total_blocked_tasks"] == 3
    assert result["summary"]["max_impact_score"] == 42
    assert result["summary"]["bottleneck_task_id"] == "T1"


def test_root_cause_attached_to_each_blocked_task():
    """Each blocked_task entry must carry its root_cause"""
    result = structure_output(
        execution_id="exec-1",
        blocked_task_ids=["T2", "T3"],
        root_causes={"T2": "T1", "T3": "T1"},
        bottleneck=make_bottleneck("T2", 5),
        impact=make_impact("T2"),
    )
    for entry in result["blocked_tasks"]:
        assert "root_cause" in entry
        assert entry["root_cause"] == "T1"


def test_execution_id_preserved():
    """execution_id from input must pass through unchanged"""
    result = structure_output(
        execution_id="run-xyz-999",
        blocked_task_ids=[],
        root_causes={},
        bottleneck=None,
        impact=make_impact(None),
    )
    assert result["execution_id"] == "run-xyz-999"


def test_determinism_json_identical():
    """Serialized JSON output must be byte-for-byte identical across runs"""
    kwargs = dict(
        execution_id="exec-det",
        blocked_task_ids=["T1", "T2", "T3"],
        root_causes={"T1": "T1", "T2": "T1", "T3": "T2"},
        bottleneck=make_bottleneck("T1", 10, ["T2", "T3"]),
        impact=make_impact("T1", ["T2", "T3"], 2),
    )
    r1 = json.dumps(structure_output(**kwargs), sort_keys=True)
    r2 = json.dumps(structure_output(**kwargs), sort_keys=True)
    assert r1 == r2


