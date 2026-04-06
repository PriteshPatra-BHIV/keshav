"""
Tests for Phase 4 — Impact Mapping
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.impact_mapper import map_impact


# ── helpers ───────────────────────────────────────────────────────────────────

def make_bottleneck(task_id, impact_score=0, affected_tasks=None):
    return {
        "task_id": task_id,
        "impact_score": impact_score,
        "affected_tasks": affected_tasks or [],
    }

def make_propagation(task_id, affected_tasks=None, impact_score=0):
    return {
        "task_id": task_id,
        "affected_tasks": affected_tasks or [],
        "impact_score": impact_score,
    }


# ── tests ─────────────────────────────────────────────────────────────────────

def test_no_bottleneck():
    """bottleneck is None -> empty impact map"""
    result = map_impact(None, [make_propagation("T1", ["T2", "T3"])])
    assert result == {
        "bottleneck_task_id": None,
        "affected_tasks": [],
        "impacted_count": 0,
    }


def test_single_affected_task():
    """Bottleneck affects one downstream task"""
    bottleneck = make_bottleneck("T1", impact_score=5)
    propagation = [make_propagation("T1", ["T2"], impact_score=5)]
    result = map_impact(bottleneck, propagation)
    assert result["bottleneck_task_id"] == "T1"
    assert result["affected_tasks"] == ["T2"]
    assert result["impacted_count"] == 1


def test_multiple_affected_tasks():
    """Bottleneck affects multiple downstream tasks"""
    bottleneck = make_bottleneck("T1", impact_score=10)
    propagation = [make_propagation("T1", ["T4", "T2", "T3"], impact_score=10)]
    result = map_impact(bottleneck, propagation)
    assert result["affected_tasks"] == ["T2", "T3", "T4"]
    assert result["impacted_count"] == 3


def test_affected_tasks_sorted():
    """affected_tasks must always be sorted regardless of input order"""
    bottleneck = make_bottleneck("T1")
    propagation = [make_propagation("T1", ["T5", "T1", "T3", "T2"])]
    result = map_impact(bottleneck, propagation)
    assert result["affected_tasks"] == sorted(result["affected_tasks"])


def test_bottleneck_not_in_propagation():
    """Bottleneck task missing from propagation_results -> empty affected list"""
    bottleneck = make_bottleneck("T1", impact_score=7)
    propagation = [make_propagation("T2", ["T3"])]  # T1 not present
    result = map_impact(bottleneck, propagation)
    assert result["bottleneck_task_id"] == "T1"
    assert result["affected_tasks"] == []
    assert result["impacted_count"] == 0


def test_empty_propagation_results():
    """Empty propagation list -> zero impact"""
    bottleneck = make_bottleneck("T1", impact_score=5)
    result = map_impact(bottleneck, [])
    assert result["affected_tasks"] == []
    assert result["impacted_count"] == 0


def test_only_bottleneck_task_used():
    """Only the bottleneck task's propagation entry is used, not others"""
    bottleneck = make_bottleneck("T2", impact_score=9)
    propagation = [
        make_propagation("T1", ["T5", "T6"], impact_score=3),
        make_propagation("T2", ["T3", "T4"], impact_score=9),
        make_propagation("T3", ["T7"], impact_score=1),
    ]
    result = map_impact(bottleneck, propagation)
    assert result["affected_tasks"] == ["T3", "T4"]
    assert result["impacted_count"] == 2


def test_no_affected_tasks():
    """Bottleneck has empty affected_tasks -> count is 0"""
    bottleneck = make_bottleneck("T1", impact_score=5)
    propagation = [make_propagation("T1", [], impact_score=5)]
    result = map_impact(bottleneck, propagation)
    assert result["affected_tasks"] == []
    assert result["impacted_count"] == 0


def test_determinism():
    """Same input -> identical output on repeated calls"""
    bottleneck = make_bottleneck("T1", impact_score=8)
    propagation = [make_propagation("T1", ["T3", "T2"], impact_score=8)]
    r1 = map_impact(bottleneck, propagation)
    r2 = map_impact(bottleneck, propagation)
    assert r1 == r2


