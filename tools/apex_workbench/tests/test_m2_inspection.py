"""Focused read-only checks for the laboratory boundary and recorded layout."""

from dataclasses import asdict

import pytest

from tools.apex_workbench.m1_lab.comparison import progress_at
from tools.apex_workbench.m1_lab.microscope import constraint_rows
from tools.apex_workbench.m1_lab.weights import BASE_NMPC, EXPERIMENT, baseline, parse


def test_reset_is_baseline_but_preserves_experimental_identity():
    weights = baseline(EXPERIMENT)
    assert weights["mode"] == EXPERIMENT
    assert asdict(parse(weights)[0]) == asdict(BASE_NMPC)
    exact = baseline()
    exact["nmpc"]["lateral"] = 3.0
    with pytest.raises(ValueError, match="Exact frozen M1"):
        parse(exact)


def test_progress_alignment_does_not_extrapolate():
    assert progress_at([0.0, 0.5], [1.0, 2.0], 0.25) == 1.5
    assert progress_at([0.0, 0.5], [1.0, 2.0], 0.5) == 2.0
    assert progress_at([0.0, 0.5], [1.0, 2.0], 0.51) is None


def test_constraint_view_indexes_frozen_bound_layout():
    # Distinct row indices expose any UI off-by-one without simulating dynamics.
    observation = {
        "constraints": list(range(386)),
        "constraint_lower": [None]*386,
        "constraint_upper": [None]*386,
        "optimized": [[[0]*6]*9, [[0]*2]*8, [[0]*2]*9],
        "decision_lower": [None]*88,
        "decision_upper": [None]*88,
    }
    start = {r["Row"]: r["Value"] for r in constraint_rows(0, observation)}
    terminal = {r["Row"]: r["Value"] for r in constraint_rows(8, observation)}
    assert start["Steering increment [rad]"] == 58
    assert start["RK4 stage 16 denominator [1]"] == 94
    assert terminal["Node Frenet denominator [1]"] == 385
    assert "Steering increment [rad]" not in terminal
    assert "Decision δ [rad]" not in terminal
