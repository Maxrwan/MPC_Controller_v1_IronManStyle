"""W2-A observation, actual reference authority, scenario and prospective paired policy tests."""

import ast
import json
import shutil
from dataclasses import asdict, replace
from types import SimpleNamespace

import numpy as np
import pytest

from apex.config import load_vehicle_parameters
from experiments.sirl.config import LearningConfig
from experiments.sirl.execution import ROOT
from experiments.sirl.reference import package_identity
from experiments.sirl.source import sha
from experiments.sirl.tests.test_velocity_signal import observation
from experiments.sirl.velocity.config import VelocityBasis, VelocityConfig
from experiments.sirl.velocity.observations import desired_reduction
from experiments.sirl.w2a.acceptance import paired
from experiments.sirl.w2a.config import ALLOCATION, SCHEMA, W2Protocol
from experiments.sirl.w2a.execution import W2Execution, explicitly_inactive
from experiments.sirl.w2a.route import bind_controller, load_commanded, scenario_composition


def test_measurement_guards_require_explicit_inactivity_and_no_live_owner():
    alive = lambda pid: pid == 42  # noqa: E731
    assert explicitly_inactive({"active": False}, alive)
    assert explicitly_inactive({"active": False, "pid": 13}, alive)
    for record in ({}, {"active": True}, {"active": False, "pid": 42}, {"pid": 13}):
        assert not explicitly_inactive(record, alive)


@pytest.mark.parametrize(
    "field",
    [
        "controller_id",
        "nominal_model_id",
        "timing_id",
        "initial_protocol_id",
        "geometry_id",
        "target_id",
    ],
)
def test_repeated_observations_require_complete_comparable_context(field):
    basis = VelocityBasis(12)
    first = observation(basis)
    second = replace(first, context=replace(first.context, **{field: "changed"}))
    with pytest.raises(ValueError, match="comparable"):
        desired_reduction(first, second, basis)


def test_core_is_source_independent_but_requires_validated_complete_laps():
    basis = VelocityBasis(12)
    lap = observation(basis)
    source = replace(
        lap.provenance,
        kind="independent_validated_table_fixture",
        record_id="different-provider",
        eligibility_scope="validated_offline_fixture",
    )
    generic = replace(lap, diagnostics={}, provenance=source)
    a, _ = desired_reduction(lap, lap, basis)
    b, report = desired_reduction(generic, generic, basis)
    np.testing.assert_array_equal(a, b)
    assert not report["synthetic_force_diagnostics"]
    for change in ({"validated": False}, {"eligible": False}, {"complete_lap": False}):
        with pytest.raises(ValueError):
            desired_reduction(
                replace(generic, provenance=replace(source, **change)), generic, basis
            )


def metrics(rms, util=0.92, lap=60):
    return dict(
        eligible=True,
        reasons=[],
        target_error=dict(rms=rms, peak=0.02, p95=0.015),
        minimum_center_clearance_m=0.3,
        steering_rms_rad=0.1,
        steering_total_variation_rad=1.0,
        steering_rate_rms_radps=0.2,
        error_spatial_total_variation_m=0.1,
        near_saturation_s=0.0,
        preparation_time_s=dict(p95=0.04),
        tracker_time_s=dict(p95=0.001),
        front_utilization_peak=util,
        rear_utilization_peak=0.5,
        lap_time_s=lap,
    )


def paired_fixture():
    basis = VelocityBasis(12)
    base = observation(basis)
    candidate = replace(
        base,
        reference_id="candidate",
        context=replace(base.context, reference_id="candidate"),
        error_m=np.full(len(basis.grid), 0.0098),
        utilization=np.full(len(basis.grid), 0.89),
    )
    return basis, base, candidate


def test_small_favorable_update_can_retain_without_stronger_10_25_percent_targets():
    basis, base, candidate = paired_fixture()
    result = paired(
        [base, base],
        [candidate, candidate],
        [metrics(0.01), metrics(0.01)],
        [metrics(0.0098, 0.915, 60.4), metrics(0.0098, 0.915, 60.4)],
        np.ones(len(basis.grid), dtype=bool),
        basis,
    )
    assert result["retain"]
    assert not any(result["stronger_descriptive_targets"].values())
    assert not result["cumulative_velocity_learning_viability_established"]


def test_fixed_baseline_region_cannot_be_replaced_by_favorable_candidate_region():
    basis, base, candidate = paired_fixture()
    mask = basis.grid < 2
    rho = np.full(len(basis.grid), 0.1)
    rho[mask] = 0.897
    candidate = replace(candidate, utilization=rho)
    result = paired(
        [base, base],
        [candidate, candidate],
        [metrics(0.01), metrics(0.01)],
        [metrics(0.0098), metrics(0.0098)],
        mask,
        basis,
    )
    assert (
        not result["retain"]
        and "insufficient_utilization_single_update_response" in result["reasons"]
    )


def test_repeatability_and_physical_failures_still_reject_and_realized_speed_is_separate():
    basis, base, candidate = paired_fixture()
    mask = np.ones(len(basis.grid), dtype=bool)
    altered = replace(candidate, error_m=candidate.error_m + 0.0002)
    result = paired(
        [base, base],
        [candidate, altered],
        [metrics(0.01), metrics(0.01)],
        [metrics(0.0098), metrics(0.0098)],
        mask,
        basis,
    )
    assert "candidate_error_repeatability" in result["reasons"]
    bad = metrics(0.0098, util=0.95)
    assert not paired(
        [base, base],
        [candidate, candidate],
        [metrics(0.01), metrics(0.01)],
        [bad, bad],
        mask,
        basis,
    )["retain"]
    faster = replace(candidate, realized_vx_mps=candidate.requested_speed_mps * 1.1)
    assert paired(
        [base, base],
        [faster, faster],
        [metrics(0.01), metrics(0.01)],
        [metrics(0.0098), metrics(0.0098)],
        mask,
        basis,
    )["retain"]


def test_actual_scenario_is_plant_friction_only_and_backups_remain_nominal():
    nominal = load_vehicle_parameters(
        ROOT / "results/sirl_w2_a/runtime/configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )
    plant, backup = scenario_composition(nominal, 1.0)
    assert plant.tire_road_friction_coefficient == 0.25
    assert replace(plant, tire_road_friction_coefficient=1) == nominal
    assert backup.tire_road_friction_coefficient == 1
    assert plant.front_cornering_stiffness == plant.rear_cornering_stiffness == 45


def test_worker_preserves_native_planner_plant_recording_mechanics():
    def classes(path):
        tree = ast.parse(path.read_text())
        return {
            n.name: ast.dump(n, include_attributes=False)
            for n in ast.walk(tree)
            if isinstance(n, ast.ClassDef) and n.name in ("Planner", "Plant")
        }

    assert classes(ROOT / "experiments/sirl/worker.py") == classes(
        ROOT / "experiments/sirl/w2a/worker.py"
    )


@pytest.fixture(scope="module")
def command_context():
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track
    from experiments.sirl.basis import PeriodicBasis

    folder = ROOT / "results/sirl_w2_a/runtime/configs/planning/task007b/gamma_1p000"
    track, _, track_id = load_track(folder / "track_source.json")
    return (
        folder,
        track_id,
        PlanningReference(folder, track, track_id),
        PeriodicBasis(track.length),
        VelocityBasis(track.length),
    )


def request(packet, kind="full"):
    meta = json.loads((packet / "packet.json").read_text())
    return dict(
        schema=SCHEMA,
        dispatch_authority=ALLOCATION,
        protocol=asdict(W2Protocol()),
        learning=asdict(LearningConfig()),
        velocity_config=asdict(VelocityConfig()),
        packet_folder=str(packet),
        packet_sha256=sha(packet / "packet.json"),
        target_sha256=meta["target_sha256"],
        weights_m=meta["lateral_weights_m"],
        kind=kind,
    )


def test_worker_loads_nonzero_admitted_speed_and_binds_both_controller_channels(
    tmp_path, command_context, monkeypatch
):
    import experiments.sirl.reference as old
    from experiments.sirl.w2a.packets import seal

    folder, track_id, target, lateral, velocity = command_context
    fixture = ROOT / "results/sirl_w2/software_fixture_candidate"
    proposal = json.loads((fixture / "proposal.json").read_text())
    packet = tmp_path / "packet"
    shutil.copytree(fixture / "reference", packet / "reference")
    from apex.planning_reference.reference import PlanningReference

    ref = PlanningReference(packet / "reference", target.track, track_id)
    seal(
        packet,
        folder,
        target,
        ref,
        folder,
        lateral,
        velocity,
        np.zeros(lateral.count),
        proposal["proposed_velocity_weights_m2ps2"],
        "velocity_only",
        "learned",
        proposal["admission"],
    )
    monkeypatch.setattr(
        old,
        "build_reference",
        lambda *a, **k: pytest.fail("Worker must never regenerate W1 fixed speed"),
    )
    trial = tmp_path / "trial"
    trial.mkdir()
    commanded, admission = load_commanded(request(packet), trial, target, track_id, lateral)
    captured = {}

    def factory(*args, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace()

    bind_controller(factory, object(), target.track, object(), commanded)
    assert captured["speed_reference"] is commanded and captured["racing_reference"] is commanded
    assert commanded(40) < target(40) - 0.001
    assert admission["commanded_sha256"] == package_identity(trial / "reference")
    assert not admission["scientific_retention"]
    with pytest.raises(ValueError, match="partial-lap"):
        load_commanded(request(packet, "pilot"), tmp_path / "partial", target, track_id, lateral)


def test_packet_authority_rejects_mutation_before_controller_creation(tmp_path, command_context):
    _, track_id, target, lateral, _ = command_context
    packet = ROOT / "results/sirl_w2_a/packets/A"
    r = request(packet)
    r["packet_sha256"] = "wrong"
    with pytest.raises(ValueError, match="metadata changed"):
        load_commanded(r, tmp_path / "bad", target, track_id, lateral)


def test_separate_allocation_costs_do_not_reset_or_borrow_w1(tmp_path):
    exe = object.__new__(W2Execution)
    exe.ledger_path = tmp_path / "w2.json"
    exe.preparation_path = tmp_path / "prep.json"
    exe.ledger_path.write_text(json.dumps([dict(wall_s=250)]))
    exe.preparation_path.write_text("[]")
    exe.charge_preparation("reference", 10, dict(kind="software fixture ledger"))
    assert exe.spent() == 260 and len(exe.ledger()) == 1
    with pytest.raises(ValueError, match="already charged"):
        exe.charge_preparation("reference", 10, {})


@pytest.mark.parametrize("qp_noop", [False, True])
def test_noop_geometry_does_not_stop_independently_eligible_combined_arm(
    tmp_path, monkeypatch, qp_noop
):
    """Protocol state-machine fixture: fabricated records, no simulated dynamics or ledger use."""
    import experiments.sirl.velocity.prepare as prepare_module
    import experiments.sirl.velocity.signal as signal_module
    from experiments.sirl.w2a import packets, report, run, setup

    basis = VelocityBasis(12)
    base = observation(basis)
    a = replace(
        base,
        utilization=np.full(len(basis.grid), 0.4),
        reference_id="A",
        context=replace(base.context, reference_id="A", geometry_id="geometry-A"),
    )
    b = replace(
        base,
        reference_id="B",
        context=replace(base.context, reference_id="B", geometry_id="geometry-B"),
    )
    d = replace(
        b,
        reference_id="D",
        context=replace(b.context, reference_id="D"),
        error_m=np.full(len(basis.grid), 0.0098),
        utilization=np.full(len(basis.grid), 0.89),
    )
    for name in ("A", "B"):
        p = tmp_path / "packets" / name
        p.mkdir(parents=True)
        (p / "packet.json").write_text(
            json.dumps(
                dict(
                    lateral_weights_m=np.zeros(basis.count).tolist(),
                    admission=dict(preparation_wall_s=0.01),
                )
            )
        )
    (tmp_path / "frozen_protocol.json").write_text("{}")
    calls = []
    costs = []

    class FixtureExecution:
        output = tmp_path

        def ledger(self):
            return [dict(name=n, wall_s=0.01) for n in calls]

        def preparation_costs(self):
            return costs

        def spent(self):
            return sum(r["wall_s"] for r in self.ledger() + costs)

        def charge_preparation(self, name, wall_s, detail):
            costs.append(dict(name=name, wall_s=wall_s))

        def check_w1(self):
            pass

        def execute(self, name, kind, packet):
            calls.append(name)
            r = metrics(0.0098 if name.startswith("D_") else 0.01)
            r.update(measurement=dict(wall_s=100), throughput_sim_s_per_wall_s=1.0, failure=None)
            return r

    monkeypatch.setattr(
        setup,
        "prepare",
        lambda execution: (None, None, None, basis, basis, SimpleNamespace(audit=lambda: {}), None),
    )
    monkeypatch.setattr(
        signal_module,
        "from_record",
        lambda folder, *args, **kwargs: (
            a if folder.name.startswith("A_") else (d if folder.name.startswith("D_") else b)
        ),
    )

    def fake_prepare(*args, **kwargs):
        assert kwargs["mode"] == "combined"
        return (
            SimpleNamespace(),
            np.full(basis.count, 0 if qp_noop else 0.1),
            dict(
                admission={},
                status="NO_SPEED_DEMAND_EVIDENCE"
                if qp_noop
                else "REFERENCE_ADMITTED_PENDING_NUMERICAL_REVIEW",
            ),
        )

    monkeypatch.setattr(prepare_module, "prepare", fake_prepare)
    monkeypatch.setattr(packets, "seal", lambda *args, **kwargs: {})

    def no_uniform(*args, **kwargs):
        raise ValueError("No uniform packet in protocol fixture")

    monkeypatch.setattr(packets, "uniform", no_uniform)
    monkeypatch.setattr(report, "plots", lambda *args: [])
    run.campaign(FixtureExecution())
    result = json.loads((tmp_path / "campaign.json").read_text())
    assert result["arms"]["C"]["status"] == "ELIGIBLE_NO_OP"
    if qp_noop:
        assert result["arms"]["D"]["status"] == "ELIGIBLE_CONSTRAINED_NO_OP"
        assert not any(n.startswith("D_candidate_") for n in calls)
        assert result["scientific_velocity_efficacy"] == "UNTESTED"
    else:
        assert result["arms"]["D"]["status"] == "RETAINED_SINGLE_UPDATE"
        assert "D_candidate_1" in calls and "D_candidate_2" in calls
        assert result["scientific_velocity_efficacy"] == "TESTED_SINGLE_UPDATE_SEE_ARM_DISPOSITIONS"


def test_uniform_control_matches_predicted_time_and_keeps_physical_admission(
    tmp_path, command_context
):
    """Static constant-scaling fixture, not an admitted learning update or vehicle result."""
    from scipy.interpolate import PPoly

    from experiments.sirl.w2a.packets import reference_time, uniform

    folder, track_id, target, lateral, velocity = command_context
    channels = dict(target.splines)
    v = target.splines["v_ref_mps"]
    channels["v_ref_mps"] = PPoly(v.c * 0.98, v.x, extrapolate="periodic")
    time_fixture = SimpleNamespace(s=target.s, track=target.track, splines=channels)
    packet = tmp_path / "uniform"
    meta = uniform(
        packet,
        folder,
        target,
        track_id,
        lateral,
        velocity,
        ROOT / "results/sirl_w2_a/packets/A/reference",
        time_fixture,
        np.zeros(lateral.count),
    )
    assert meta["velocity_weights_m2ps2"] is None
    assert meta["admission"]["velocity_certificate"]["comparison_control"]
    assert meta["admission"]["velocity_certificate"]["maximum_increment_m2ps2"] > 0.25
    assert meta["predicted_uniform_time_s"] == pytest.approx(meta["predicted_target_time_s"])
    trial = tmp_path / "trial"
    trial.mkdir()
    commanded, admission = load_commanded(request(packet), trial, target, track_id, lateral)
    actual_reference_time, _ = reference_time(commanded, v)
    assert actual_reference_time == pytest.approx(meta["predicted_target_time_s"], rel=1e-9)
    assert admission["velocity_certificate"]["accepted"]
    np.testing.assert_allclose(
        commanded.splines["v_ref_mps"](velocity.grid), 0.98 * v(velocity.grid)
    )
