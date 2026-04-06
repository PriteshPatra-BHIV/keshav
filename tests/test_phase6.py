"""
Tests for Phase 6 — Aggregation Summary
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.aggregator import aggregate_summary


# ── helpers ───────────────────────────────────────────────────────────────────

def make_bottleneck(task_id, impact_score):
    return {"task_id": task_id, "impact_score": impact_score, "affected_tasks": []}


# ── tests ─────────────────────────────────────────────────────────────────────

def test_summary_keys_exact():
    """Output must have exactly the 3 required keys"""
    result = aggregate_summary(["T1"], make_bottleneck("T1", 5))
    assert set(result.keys()) == {"total_blocked_tasks", "bottleneck_task_id", "max_impact_score"}


def test_no_blocked_tasks_no_bottleneck():
    """No blocked tasks, no bottleneck -> all zero/None"""
    result = aggregate_summary([], None)
    assert result["total_blocked_tasks"] == 0
    assert result["bottleneck_task_id"] is None
    assert result["max_impact_score"] == 0


def test_single_blocked_task():
    """One blocked task -> total = 1"""
    result = aggregate_summary(["T1"], make_bottleneck("T1", 7))
    assert result["total_blocked_tasks"] == 1
    assert result["bottleneck_task_id"] == "T1"
    assert result["max_impact_score"] == 7


def test_multiple_blocked_tasks():
    """Multiple blocked tasks -> correct total count"""
    result = aggregate_summary(["T1", "T2", "T3"], make_bottleneck("T1", 15))
    assert result["total_blocked_tasks"] == 3
    assert result["bottleneck_task_id"] == "T1"
    assert result["max_impact_score"] == 15


def test_all_tasks_blocked():
    """All tasks blocked -> total reflects full count"""
    blocked = ["T1", "T2", "T3", "T4", "T5"]
    result = aggregate_summary(blocked, make_bottleneck("T3", 99))
    assert result["total_blocked_tasks"] == 5
    assert result["bottleneck_task_id"] == "T3"
    assert result["max_impact_score"] == 99


def test_bottleneck_none_with_blocked_tasks():
    """Edge: blocked tasks exist but bottleneck is None -> score = 0"""
    result = aggregate_summary(["T1", "T2"], None)
    assert result["total_blocked_tasks"] == 2
    assert result["bottleneck_task_id"] is None
    assert result["max_impact_score"] == 0


def test_zero_impact_score():
    """Bottleneck with impact_score = 0 -> max_impact_score = 0"""
    result = aggregate_summary(["T1"], make_bottleneck("T1", 0))
    assert result["max_impact_score"] == 0
    assert result["bottleneck_task_id"] == "T1"


def test_high_impact_score():
    """Large impact score passes through correctly"""
    result = aggregate_summary(["T1"], make_bottleneck("T1", 999999))
    assert result["max_impact_score"] == 999999


def test_determinism():
    """Same input -> identical output on repeated calls"""
    blocked = ["T1", "T2", "T3"]
    bottleneck = make_bottleneck("T1", 42)
    r1 = aggregate_summary(blocked, bottleneck)
    r2 = aggregate_summary(blocked, bottleneck)
    assert r1 == r2


def test_summary_wired_into_structure_output():
    """Phase 5 structure_output must use Phase 6 summary — verify consistency"""
    from analyzer.output_structurer import structure_output

    blocked = ["T1", "T2"]
    bottleneck = make_bottleneck("T1", 10)
    root_causes = {"T1": "T1", "T2": "T1"}
    impact = {"bottleneck_task_id": "T1", "affected_tasks": ["T2"], "impacted_count": 1}

    structured = structure_output("exec-1", blocked, root_causes, bottleneck, impact)
    direct = aggregate_summary(blocked, bottleneck)

    assert structured["summary"] == direct


