"""Deterministic interface and solver-boundary fixtures. No physical or optimizer runs."""

import numpy as np
import pytest

from tools.apex_workbench.m1_lab.sid import data, estimate, execution, maneuvers, model


def metadata(role="training"):
    return data.metadata("Fixture", role, source="Fixture UTC clock", calibration="Calibrated test fixture",
                         initial=[2, 0, 0, 0, 0, 0], timestamp_unit="ns",
                         channels=["vx", "r", "wheel_speed_fl"])


def recording(role="training"):
    return data.load_csv(
        "timestamp,delta,a_cmd,vx,r,wheel_speed_fl\n"
        "1766330000000000000,0,0,2,0,\n"
        "1766330000010000000,0,0,2,0,\n"
        "1766330000020000000,0,0,2,0,\n",
        metadata(role)
    )


def test_csv_preserves_original_clock_missing_values_and_required_semantics():
    rec = recording()
    assert rec["original_timestamps"][1] == "1766330000010000000"
    assert rec["time_s"] == [0., 0.01, 0.02]
    assert rec["observed"][0]["wheel_speed_fl"] is None
    assert data.load_csv(data.csv_text(rec), rec["meta"]) == rec
    with pytest.raises(ValueError, match="hold coverage"):
        data.load_csv(data.csv_text(rec), rec["meta"] | {"input_history_complete": False})
    with pytest.raises(ValueError, match="units"):
        data.load_csv(data.csv_text(rec), rec["meta"] | {"units": rec["meta"]["units"] | {"delta": "deg"}})
    with pytest.raises(ValueError, match="distinct applied histories"):
        data.bundle([rec], [recording("validation")], ["vx"])


def test_bounded_templates_respect_magnitude_and_slew():
    for kind in maneuvers.TEMPLATES:
        sched, exposed = maneuvers.schedule(maneuvers.make(kind, 2.5, duration=2.31, steering=0.4))
        assert sched["time_s"][-1] == 2.31
        assert sched["applied"][0][0] == 0
        assert all(abs(pair[0]) <= 0.4 for pair in sched["applied"])
        assert all(abs(b["delta"]-a["delta"]) <= b["time_s"]-a["time_s"]+1e-12
                   for a,b in zip(exposed, exposed[1:]))


def test_reports_rank_for_unobservable_and_underdetermined_directions():
    variables = list(model.ADJUSTABLE)[:4]
    j = np.column_stack((np.eye(3), np.ones(3)))*10
    diag = estimate.sensitivity(j, [["fixture",0,3]], variables, np.ones(4), np.array([[0.,2.]]*4))
    assert diag["numerical_rank"] == 3
    assert diag["practical_rank"] == 3
    assert diag["condition"] is None
    assert diag["flags"][variables[-1]]["status"] == "unresolved"
    dark = estimate.sensitivity(np.zeros((5,4)), [["fixture",0,5]], variables, np.ones(4),
                                np.array([[0.,2.]]*4))
    assert dark["practical_rank"] == 0
    assert dark["column_cosine"] is None


def test_counts_callable_residuals_even_when_solver_internal_counter_does_not(monkeypatch):
    rec = recording()
    spec = dict(initial={}, selected=["front_cornering_stiffness"], channels=["vx"],
                sigma={"vx":0.03}, bounds={})
    monkeypatch.setattr(model, "propagation", lambda values, dataset, guard: dict(
        rows=[{"vx":2.1}]*len(dataset["time_s"]), failure=None))
    def stub(residual, x0, **_):
        for _ in range(estimate.MAX_EVAL+1):
            residual(x0)
    monkeypatch.setattr(estimate, "least_squares", stub)
    result = estimate.fit([rec], spec, lambda: None)
    assert result["disposition"] == "Evaluation cap reached"
    assert len(result["history"]) == 200
    assert result["diagnostics"] is None


def test_failed_validation_metrics_use_same_available_prefix(monkeypatch):
    rec = recording("validation")
    def propagation(config, record, guard, **kwargs):
        if config["short"]:
            return dict(rows=[{"vx":3.0}], failure={"time_s":0.01,"reason":"Fixture failure"})
        return dict(rows=[{"vx":2.0},{"vx":3.0},{"vx":3.0}], failure=None)
    monkeypatch.setattr(model, "propagation", propagation)
    fit = dict(initial={"short":False}, fitted={"short":True}, sigma={"vx":0.03})
    comparison, = execution.evaluate(fit, {"validation":[rec]}, lambda: None)
    assert comparison["metric_coverage_s"] == 0
    assert comparison["initial"]["metrics"]["vx"]["samples"] == 1
    assert comparison["fitted"]["metrics"]["vx"]["samples"] == 1
    assert comparison["fitted"]["failure"]["time_s"] == 0.01


def test_validation_channels_share_time_prefix_with_independent_observation_masks():
    record = {"observed": [
        {"vy": None, "r": 0.0},
        {"vy": 0.0, "r": None},
        {"vy": None, "r": 1.0},
        {"vy": 1.0, "r": 0.0},
    ]}
    prediction = {"rows": [
        {"vy": 0.0, "r": 0.0},
        {"vy": 0.0, "r": 0.0},
        {"vy": 0.0, "r": 3.0},
        {"vy": 0.0, "r": 50.0},
    ]}
    metrics = execution.metrics(record, prediction, {"vy": 0.1, "r": 0.1}, count=3)
    assert metrics["vy"]["samples"] == 1
    assert metrics["r"]["samples"] == 2
    assert metrics["r"]["rmse"] == pytest.approx(np.sqrt(2))
