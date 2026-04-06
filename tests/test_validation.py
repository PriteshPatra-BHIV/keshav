"""
Tests for input validation in analyze_blockage entry point.
"""

import sys
import os
import pytest
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from analyzer.analyze_blockage import analyze_blockage


def test_missing_execution_id_raises():
    """Missing execution_id must raise ValueError with clear message."""
    with pytest.raises(ValueError, match="execution_id"):
        analyze_blockage({
            "tasks": [],
            "constraint_results": [],
            "propagation_results": [],
        })


def test_non_dict_input_raises():
    """Non-dict input must raise ValueError."""
    with pytest.raises(ValueError, match="dict"):
        analyze_blockage("not a dict")


def test_wrong_type_execution_id_raises():
    """execution_id of wrong type must raise ValueError."""
    with pytest.raises(ValueError, match="execution_id"):
        analyze_blockage({
            "execution_id": 12345,
            "tasks": [],
            "constraint_results": [],
            "propagation_results": [],
        })


def test_valid_minimal_input_passes():
    """Minimal valid input must not raise."""
    result = analyze_blockage({
        "execution_id": "exec-valid",
        "tasks": [],
        "constraint_results": [],
        "propagation_results": [],
    })
    assert result["execution_id"] == "exec-valid"
    assert result["blocked_tasks"] == []


def test_optional_fields_default_to_empty():
    """tasks, constraint_results, propagation_results are optional — default to []."""
    result = analyze_blockage({"execution_id": "exec-minimal"})
    assert result["execution_id"] == "exec-minimal"
    assert result["blocked_tasks"] == []
    assert result["summary"]["total_blocked_tasks"] == 0
