"""
Tests for Phase 8 — Determinism Proof

Rules:
- Same input → byte-for-byte identical JSON output every time
- No variation allowed across any number of runs
- Covers all scenario types: normal, edge, complex

Proof method:
- Run analyze_blockage(input) N times
- Serialize each output to JSON with sorted keys
- Assert all N outputs are identical strings
"""

import sys
import os
import json
import copy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.analyze_blockage import analyze_blockage

RUNS = 10  # number of repeated executions per proof


# ── helper ────────────────────────────────────────────────────────────────────

def serialize(result: dict) -> str:
    """Canonical JSON string — sorted keys, no whitespace variation."""
    return json.dumps(result, sort_keys=True, separators=(",", ":"))

def run_n_times(input_data: dict, n: int = RUNS) -> list[str]:
    """Run analyze_blockage n times, return list of serialized outputs."""
    # deep copy input before each run to prove no mutation occurs
    return [serialize(analyze_blockage(copy.deepcopy(input_data))) for _ in range(n)]

def assert_all_identical(outputs: list[str], label: str):
    """Assert every output in the list is identical to the first."""
    for i, out in enumerate(outputs[1:], start=2):
        assert out == outputs[0], (
            f"{label}: run {i} differs from run 1\n"
            f"  run 1: {outputs[0][:120]}\n"
            f"  run {i}: {out[:120]}"
        )


# ── proof fixtures ────────────────────────────────────────────────────────────

FIXTURES = {

    "normal_mixed": {
        "execution_id": "proof-normal",
        "tasks": [
            {"task_id": "T1", "depends_on": []},
            {"task_id": "T2", "depends_on": ["T1"]},
            {"task_id": "T3", "depends_on": ["T1"]},
            {"task_id": "T4", "depends_on": ["T2", "T3"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
            {"task_id": "T3", "is_valid": True,  "unsatisfied_dependencies": []},
            {"task_id": "T4", "is_valid": False, "unsatisfied_dependencies": ["T2"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2", "T4"], "impact_score": 9},
            {"task_id": "T2", "affected_tasks": ["T4"],       "impact_score": 4},
            {"task_id": "T3", "affected_tasks": ["T4"],       "impact_score": 2},
            {"task_id": "T4", "affected_tasks": [],           "impact_score": 0},
        ],
    },

    "no_blocked_tasks": {
        "execution_id": "proof-no-blocked",
        "tasks": [
            {"task_id": "T1", "depends_on": []},
            {"task_id": "T2", "depends_on": ["T1"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": True, "unsatisfied_dependencies": []},
            {"task_id": "T2", "is_valid": True, "unsatisfied_dependencies": []},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2"], "impact_score": 5},
            {"task_id": "T2", "affected_tasks": [],     "impact_score": 0},
        ],
    },

    "all_tasks_blocked": {
        "execution_id": "proof-all-blocked",
        "tasks": [
            {"task_id": "T1", "depends_on": []},
            {"task_id": "T2", "depends_on": ["T1"]},
            {"task_id": "T3", "depends_on": ["T2"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
            {"task_id": "T3", "is_valid": False, "unsatisfied_dependencies": ["T2"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2", "T3"], "impact_score": 10},
            {"task_id": "T2", "affected_tasks": ["T3"],       "impact_score": 5},
            {"task_id": "T3", "affected_tasks": [],           "impact_score": 0},
        ],
    },

    "deep_chain": {
        "execution_id": "proof-deep-chain",
        "tasks": [
            {"task_id": "T1", "depends_on": []},
            {"task_id": "T2", "depends_on": ["T1"]},
            {"task_id": "T3", "depends_on": ["T2"]},
            {"task_id": "T4", "depends_on": ["T3"]},
            {"task_id": "T5", "depends_on": ["T4"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
            {"task_id": "T3", "is_valid": False, "unsatisfied_dependencies": ["T2"]},
            {"task_id": "T4", "is_valid": False, "unsatisfied_dependencies": ["T3"]},
            {"task_id": "T5", "is_valid": False, "unsatisfied_dependencies": ["T4"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2","T3","T4","T5"], "impact_score": 20},
            {"task_id": "T2", "affected_tasks": ["T3","T4","T5"],      "impact_score": 14},
            {"task_id": "T3", "affected_tasks": ["T4","T5"],           "impact_score": 8},
            {"task_id": "T4", "affected_tasks": ["T5"],                "impact_score": 3},
            {"task_id": "T5", "affected_tasks": [],                    "impact_score": 0},
        ],
    },

    "circular_dependency": {
        "execution_id": "proof-circular",
        "tasks": [
            {"task_id": "T1", "depends_on": ["T2"]},
            {"task_id": "T2", "depends_on": ["T1"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": ["T2"]},
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2"], "impact_score": 5},
            {"task_id": "T2", "affected_tasks": ["T1"], "impact_score": 5},
        ],
    },

    "self_dependency": {
        "execution_id": "proof-self-dep",
        "tasks": [
            {"task_id": "T1", "depends_on": ["T1"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": [], "impact_score": 3},
        ],
    },

    "missing_dependency": {
        "execution_id": "proof-missing-dep",
        "tasks": [
            {"task_id": "T2", "depends_on": ["GHOST"]},
        ],
        "constraint_results": [
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["GHOST"]},
        ],
        "propagation_results": [
            {"task_id": "T2", "affected_tasks": [], "impact_score": 6},
        ],
    },

    "disconnected_components": {
        "execution_id": "proof-disconnected",
        "tasks": [
            {"task_id": "A1", "depends_on": []},
            {"task_id": "A2", "depends_on": ["A1"]},
            {"task_id": "B1", "depends_on": []},
            {"task_id": "B2", "depends_on": ["B1"]},
        ],
        "constraint_results": [
            {"task_id": "A1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "A2", "is_valid": False, "unsatisfied_dependencies": ["A1"]},
            {"task_id": "B1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "B2", "is_valid": False, "unsatisfied_dependencies": ["B1"]},
        ],
        "propagation_results": [
            {"task_id": "A1", "affected_tasks": ["A2"], "impact_score": 5},
            {"task_id": "A2", "affected_tasks": [],     "impact_score": 1},
            {"task_id": "B1", "affected_tasks": ["B2"], "impact_score": 9},
            {"task_id": "B2", "affected_tasks": [],     "impact_score": 2},
        ],
    },

    "multiple_root_causes": {
        "execution_id": "proof-multi-root",
        "tasks": [
            {"task_id": "T1", "depends_on": []},
            {"task_id": "T2", "depends_on": ["T1"]},
            {"task_id": "T3", "depends_on": []},
            {"task_id": "T4", "depends_on": ["T3"]},
        ],
        "constraint_results": [
            {"task_id": "T1", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "T2", "is_valid": False, "unsatisfied_dependencies": ["T1"]},
            {"task_id": "T3", "is_valid": False, "unsatisfied_dependencies": []},
            {"task_id": "T4", "is_valid": False, "unsatisfied_dependencies": ["T3"]},
        ],
        "propagation_results": [
            {"task_id": "T1", "affected_tasks": ["T2"], "impact_score": 3},
            {"task_id": "T2", "affected_tasks": [],     "impact_score": 1},
            {"task_id": "T3", "affected_tasks": ["T4"], "impact_score": 8},
            {"task_id": "T4", "affected_tasks": [],     "impact_score": 2},
        ],
    },
}


# ── proof tests ───────────────────────────────────────────────────────────────

def test_determinism_normal_mixed():
    outputs = run_n_times(FIXTURES["normal_mixed"])
    assert_all_identical(outputs, "normal_mixed")

def test_determinism_no_blocked_tasks():
    outputs = run_n_times(FIXTURES["no_blocked_tasks"])
    assert_all_identical(outputs, "no_blocked_tasks")

def test_determinism_all_tasks_blocked():
    outputs = run_n_times(FIXTURES["all_tasks_blocked"])
    assert_all_identical(outputs, "all_tasks_blocked")

def test_determinism_deep_chain():
    outputs = run_n_times(FIXTURES["deep_chain"])
    assert_all_identical(outputs, "deep_chain")

def test_determinism_circular_dependency():
    outputs = run_n_times(FIXTURES["circular_dependency"])
    assert_all_identical(outputs, "circular_dependency")

def test_determinism_self_dependency():
    outputs = run_n_times(FIXTURES["self_dependency"])
    assert_all_identical(outputs, "self_dependency")

def test_determinism_missing_dependency():
    outputs = run_n_times(FIXTURES["missing_dependency"])
    assert_all_identical(outputs, "missing_dependency")

def test_determinism_disconnected_components():
    outputs = run_n_times(FIXTURES["disconnected_components"])
    assert_all_identical(outputs, "disconnected_components")

def test_determinism_multiple_root_causes():
    outputs = run_n_times(FIXTURES["multiple_root_causes"])
    assert_all_identical(outputs, "multiple_root_causes")

def test_input_not_mutated():
    """Input dict must be identical before and after analyze_blockage call."""
    input_data = copy.deepcopy(FIXTURES["normal_mixed"])
    snapshot_before = serialize(input_data)
    analyze_blockage(input_data)
    snapshot_after = serialize(input_data)
    assert snapshot_before == snapshot_after, "Input was mutated by analyze_blockage"


