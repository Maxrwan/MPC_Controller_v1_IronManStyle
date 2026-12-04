"""Prospective W1-A progression; no NMPC execution or old-campaign mutation."""

import json
from types import SimpleNamespace

import numpy as np
import pytest

from experiments.sirl import amendment, execution, report, run
from experiments.sirl.amendment import pilot_eligibility, signed_response
from experiments.sirl.config import LearningConfig, Protocol


def metric(rms=0.0159222, residual=0.000337, eligible=True):
    return dict(
        eligible=eligible,
        reasons=[] if eligible else ["health_stop"],
        target_error=dict(rms=rms),
        basis_fit_residual_rms_m=residual,
    )


def protocol():
    return Protocol(mismatch_levels=(0.15,), headroom_policy="repeatable_target_error")


def test_lower_rms_than_matched_can_pass_prospective_gate():
    # Retained mismatch RMS is below 16.5654 mm matched RMS; that is no longer a gate.
    result = pilot_eligibility(metric(), 0.0001, protocol())
    assert result["eligible"] and not result["matched_rms_comparison_required"]


@pytest.mark.parametrize(
    "value,scatter,reason",
    [
        (metric(0.001), 0, "target_rms_below_2mm"),
        (metric(), 0.004, "insufficient_repeatability"),
        (metric(residual=0.005), 0, "insufficient_basis_representation"),
        (metric(eligible=False), 0, "baseline_health"),
        (metric(), float("nan"), "invalid_repeatability"),
    ],
)
def test_independent_gates_remain_binding(value, scatter, reason):
    result = pilot_eligibility(value, scatter, protocol())
    assert not result["eligible"] and reason in result["reasons"]


def test_signed_response_requires_resolution_and_health():
    assert signed_response(metric(), metric(0.015), metric(0.0168), 0, protocol())["eligible"]
    assert not signed_response(metric(), metric(0.016), metric(0.0168), 0, protocol())["eligible"]
    assert not signed_response(metric(), metric(0.0159), metric(0.0160), 0, protocol())["eligible"]
    assert not signed_response(metric(), metric(0.015), metric(0.0168), 0.0006, protocol())[
        "eligible"
    ]
    assert not signed_response(
        metric(), metric(0.015, eligible=False), metric(0.0168), 0, protocol()
    )["eligible"]


def test_new_policy_cannot_search_other_mismatches():
    with pytest.raises(ValueError, match="only the selected 15%"):
        Protocol(headroom_policy="repeatable_target_error")
    assert Protocol().headroom_policy == "mismatch_increase"
    assert protocol().mismatch_levels == (0.15,)


def test_new_output_does_not_reset_shared_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(execution, "ROOT", tmp_path)
    monkeypatch.setattr(execution, "export", lambda *args: None)
    ledger = tmp_path / "results/sirl_w1_execution_budget.json"
    ledger.parent.mkdir()
    prefix = [dict(name="retained_W1", wall_s=191.045906)]
    ledger.write_text(json.dumps(prefix))
    first = execution.Execution(tmp_path / "first")
    second = execution.Execution(tmp_path / "amendment")
    assert first.ledger_path == second.ledger_path == ledger
    assert second.ledger() == prefix


def test_amended_orchestration_reuses_then_repeats_only_selected_baseline(tmp_path, monkeypatch):
    output, old = tmp_path / "amendment", tmp_path / "original"
    output.mkdir()
    old.mkdir()
    sentinel = old / "campaign.json"
    sentinel.write_text('{"scientific_outcome":"STOPPED_AT_GATE"}\n')
    original_bytes = sentinel.read_bytes()
    np.savez(old / "spatial.npz", target_error_m=np.full(4, 0.02))
    basis = SimpleNamespace(count=4, id="basis-id", config=LearningConfig())
    monkeypatch.setattr(run, "context", lambda _: (old, "track", None, basis))
    monkeypatch.setattr(
        amendment,
        "reuse_selected",
        lambda *args: (old, metric(), {"sentinel": True}, dict(review=amendment.REVIEW)),
    )
    monkeypatch.setattr(amendment, "verify_original", lambda _: None)
    monkeypatch.setattr(report, "plots", lambda *args: [])
    calls = []

    class FakeExecution:
        learning = LearningConfig()
        protocol = protocol()

        def __init__(self):
            self.output = output

        def trial(self, name, kind, reduction, weights):
            calls.append((name, kind, reduction))
            folder = output / "trials" / name
            folder.mkdir(parents=True)
            np.savez(folder / "spatial.npz", target_error_m=np.full(4, 0.02))
            return metric(0.001, residual=0)  # Correctly stop at amended 2 mm gate.

        def ledger(self):
            return [dict(wall_s=191.045906)]

    run.campaign(FakeExecution(), amendment=True)
    result = json.loads((output / "campaign.json").read_text())
    assert calls == [("B_repeat", "pilot", 0.15)]
    assert result["scientific_outcome"] == "STOPPED_AT_GATE"
    assert result["pilot_eligibility"]["reasons"] == ["target_rms_below_2mm"]
    assert sentinel.read_bytes() == original_bytes


def test_inherited_prerequisites_match_reviewed_controller_worker():
    assert amendment.inherited_contracts()["inherited_passes"] == 85


def test_dependency_drift_blocks_retained_data_reuse(monkeypatch):
    monkeypatch.setattr(amendment.importlib.metadata, "version", lambda _: "recorded")
    assert amendment.verify_dependencies({"numpy": "recorded"}) == {"numpy": "recorded"}
    with pytest.raises(ValueError, match="not comparable"):
        amendment.verify_dependencies({"numpy": "different"})
