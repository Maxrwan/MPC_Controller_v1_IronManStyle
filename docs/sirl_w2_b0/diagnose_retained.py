"""Read-only W2-A diagnosis. No controller solve, plant evaluation, cache generation or dispatch."""

# Scientific imports must follow the pinned runtime bootstrap.
# ruff: noqa: E402

import argparse
import csv
import gzip
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
LEGACY = "48adbdf64d492592d15e23c917aca71fa58aa8a5"
V2 = "2d8697ed5ccb0decc8ec02979328808ae48e1c74"
REVIEW = "107d0b9b4b0e647e3fab18b8066b59bbce9683be"
DATA = ROOT / "results/sirl_w2_a"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=pathlib.Path, default=ROOT / "results/sirl_w2_b0/final")
OUT = parser.parse_args().output.resolve()
OUT.mkdir(parents=True, exist_ok=False)
from experiments.sirl.source import bootstrap, sha

common = pathlib.Path(
    subprocess.check_output(["git", "rev-parse", "--git-common-dir"], cwd=ROOT, text=True).strip()
).resolve()
ledger_paths = [
    common.parent / "results" / name
    for name in [
        "sirl_w1_execution_budget.json",
        "sirl_w2_execution_budget.json",
        "sirl_w2_preparation_costs.json",
        "sirl_w2_allocation.json",
    ]
]
ledger_hashes = {str(p): sha(p) for p in ledger_paths}
index = json.loads((DATA / "delivery_inventory.json").read_text())
for name, entry in index.items():
    assert sha(DATA / name) == entry["sha256"] and (DATA / name).stat().st_size == entry["bytes"]
assert not subprocess.check_output(
    ["git", "diff", REVIEW, "--", "src", "scripts", "configs", "experiments/sirl"],
    cwd=ROOT,
    text=True,
)
guard, native = bootstrap(DATA / "runtime")
import casadi as ca
import numpy as np

from apex.config import load_vehicle_parameters
from apex.control.mpc.controller import MPCController
from apex.control.mpc.preview import make_preview
from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track
from apex.simulation.asynchronous import AsyncRunner


def deny(*args, **kwargs):
    raise AssertionError("W2-B0 retained-data assessment forbids controller/model execution")


ca.nlpsol = deny
MPCController.compute_control = deny
DynamicBicycle.derivative = deny
DynamicBicycle.step = deny
DynamicBicycle.diagnostics = deny
AsyncRunner.run = deny
from experiments.sirl.alignment import native_samples
from experiments.sirl.config import TARGET, identity
from experiments.sirl.reference import package_identity

base = DATA / "runtime" / TARGET
track, _, track_id = load_track(base / "track_source.json")
target = PlanningReference(base, track, track_id)
parameters = load_vehicle_parameters(
    DATA / "runtime/configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
)


def stats(a):
    a = np.asarray(a, dtype=float)
    if not len(a):
        return None
    assert np.isfinite(a).all()
    return dict(
        count=len(a),
        mean=float(np.mean(a)),
        rms=float(np.sqrt(np.mean(a * a))),
        minimum=float(min(a)),
        maximum=float(max(a)),
        p95_abs=float(np.quantile(abs(a), 0.95)),
    )


def at_time(times, states, query):
    query = np.asarray(query)
    assert min(query) >= times[0] - 1e-10 and max(query) <= times[-1] + 1e-10
    return np.column_stack([np.interp(query, times, states[:, k]) for k in range(6)])


result = dict(
    status="WORK_COMPLETE_PENDING_REVIEW",
    scope="Retained-data arithmetic and exact-revision source inspection only",
    review=REVIEW,
    legacy=LEGACY,
    physics_v2=V2,
    new_controller_trials=0,
    new_QP_solves=0,
    new_plant_evaluations=0,
    cache_generation=False,
    W2_budget_spent_s=0,
    ledger_before=ledger_hashes,
    legacy_native_control=native,
    records={},
    source_contract={},
    causal_acceleration_response_identified=False,
    analysis_script_sha256=sha(__file__),
)
for path in [
    "src/apex/control/mpc/cost.py",
    "src/apex/control/trajectory/tracker.py",
    "src/apex/control/mpc/preview.py",
    "src/apex/physics_v2/reference.py",
    "src/apex/physics_v2/composition.py",
    "src/apex/physics_v2/plant.py",
    "src/apex/physics_v2/symbolic.py",
    "src/apex/models/vehicle/dynamic_bicycle.py",
    "src/apex/planning_reference/reference.py",
]:
    bindings = {}
    for rev in [LEGACY, V2]:
        proc = subprocess.run(["git", "show", rev + ":" + path], cwd=ROOT, capture_output=True)
        if proc.returncode == 0:
            bindings[rev] = dict(
                sha256=hashlib.sha256(proc.stdout).hexdigest(), lines=len(proc.stdout.splitlines())
            )
    result["source_contract"][path] = bindings
for g in ["A", "B"]:
    for repeat in [1, 2]:
        name = f"{g}_baseline_{repeat}"
        folder = DATA / "trials" / name
        request = json.loads((folder / "request.json").read_text())
        comp = json.loads((folder / "composition.json").read_text())
        authority = json.loads((folder / "authority.json").read_text())
        assert all(sha(folder / n) == h for n, h in authority["files"].items())
        assert package_identity(folder / "reference") == authority["commanded_sha256"]
        ref = PlanningReference(folder / "reference", track, track_id)
        with gzip.open(folder / "native.json.gz", "rt") as stream:
            native_record = json.load(stream)
        raw, segments = native_record["raw"], native_record["segments"]
        t, x = native_samples(segments)
        packets = {p["plan_id"]: p for p in raw["packets"]}
        controls = [
            c
            for c in raw["controls"]
            if track.length <= c["reference_s_abs"] + c["error_s_abs"] <= 2 * track.length
        ]
        times = np.array([c["time"] for c in controls])
        actual = at_time(t, x, times)
        recorded = np.array(
            [
                [
                    c["reference_" + k] + c["error_" + k]
                    for k in ["vx", "vy", "r", "e_psi", "s_abs", "e_y"]
                ]
                for c in controls
            ]
        )
        assert np.max(abs(actual - recorded)) < 1e-9
        s = actual[:, 4]
        smod = s % track.length
        p_v = ref.splines["v_ref_mps"](smod)
        nominal = np.array([c["reference_vx"] for c in controls])
        nominal_s = np.array([c["reference_s_abs"] for c in controls])
        nominal_a = np.array([c["nominal_a_cmd"] for c in controls])
        feedback = np.array([c["acceleration_correction"] for c in controls])
        requested = np.array([c["requested_a_cmd"] for c in controls])
        applied_new = np.array([c["a_cmd"] for c in controls])
        assert np.max(abs(feedback + actual[:, 0] - nominal)) < 1e-10
        assert np.max(abs(applied_new - requested)) < 1e-12
        packet_sample_error = []
        for c in controls:
            p = packets[c["plan_id"]]
            pt = np.asarray(p["timestamps"])
            px = np.asarray(p["states"])
            pu = np.asarray(p["controls"])
            assert pt[0] - 1e-10 <= c["time"] <= pt[-1] + 1e-10
            vx = np.interp(c["time"], pt, px[:, 0])
            k = min(int(np.searchsorted(pt, c["time"] + 1e-10, side="right") - 1), len(pu) - 1)
            packet_sample_error.extend([vx - c["reference_vx"], pu[k, 1] - c["nominal_a_cmd"]])
        assert max(abs(np.array(packet_sample_error))) < 1e-10
        starts = np.array([v["start"] for v in segments])
        indices = np.searchsorted(starts, times + 1e-10, side="right") - 1
        chosen = [segments[i] for i in indices]
        mu = comp["plant_parameters"]["tire_road_friction_coefficient"]
        f = np.array([v["forces_N"] for v in chosen])
        loads = np.array([v["loads_N"] for v in chosen])
        ux = abs(f[:, :2]) / (mu * loads)
        uy = abs(f[:, 2:]) / (mu * loads)
        combined = np.hypot(ux, uy)
        rho = combined.max(axis=1)
        assert (
            np.max(abs(combined[:, 0] - np.array([v["front_utilization"] for v in chosen]))) < 1e-12
        )
        assert (
            np.max(abs(combined[:, 1] - np.array([v["rear_utilization"] for v in chosen]))) < 1e-12
        )
        high = rho > 0.8
        gradient = ref.splines["v_ref_mps"](smod, 1)
        kcenter = np.array([track.sample(float(v)).curvature for v in smod])
        ey = ref.splines["e_y_ref_m"](smod)
        epsi = ref.splines["e_psi_ref_rad"](smod)
        q = (1 - kcenter * ey) / np.cos(epsi)
        a_geom = p_v * gradient / q
        a_base = np.array([ref.sample(float(v))["a_ref_mps2"] for v in smod])
        physical_a = np.array([v["control"][1] for v in chosen])
        rv = actual[:, 2] * actual[:, 1]
        station_mismatch = nominal_s - s
        planning_at_nominal = ref.splines["v_ref_mps"](nominal_s % track.length)
        phase = planning_at_nominal - p_v
        nominal_soft = nominal - planning_at_nominal
        actual_minus_nominal = actual[:, 0] - nominal
        assert (
            np.max(abs(actual[:, 0] - p_v - (actual_minus_nominal + nominal_soft + phase))) < 1e-12
        )
        application_times = np.array([c["application_time"] for c in controls])
        latch_state = at_time(t, x, application_times)
        durations = np.array([segments[i]["end"] - segments[i]["start"] for i in indices])
        fd = np.array(
            [
                (segments[i]["state_after"][0] - segments[i]["state_before"][0]) / durations[j]
                for j, i in enumerate(indices)
            ]
        )
        preview_station = []
        preview_speed = []
        preview_phase = []
        preview_soft = []
        node_brake = []
        preview_node_horizon = []
        for p in raw["packets"]:
            px = np.asarray(p["states"])
            selected = (px[:, 4] >= track.length) & (px[:, 4] <= 2 * track.length)
            if not selected.any():
                continue
            preview = make_preview(
                track,
                parameters,
                ref,
                float(p["predicted_handoff_state"][4]),
                horizon=comp["controller_configuration"]["horizon"],
                dt=comp["controller_configuration"]["dt"],
                racing_reference=ref,
            )
            assert abs(preview.progress[0] - px[0, 4]) < 1e-8
            true_v = ref.splines["v_ref_mps"](px[:, 4] % track.length)
            preview_station.extend((px[:, 4] - preview.progress)[selected])
            preview_speed.extend((px[:, 0] - true_v)[selected])
            preview_phase.extend((preview.values[3] - true_v)[selected])
            preview_soft.extend((px[:, 0] - preview.values[3])[selected])
            node_brake.extend((ref.splines["v_ref_mps"](px[:, 4] % track.length, 1) < 0)[selected])
            preview_node_horizon.extend(np.arange(len(px))[selected])
        preview_station = np.array(preview_station)
        preview_speed = np.array(preview_speed)
        preview_phase = np.array(preview_phase)
        preview_soft = np.array(preview_soft)
        node_brake = np.array(node_brake)
        assert np.max(abs(preview_speed - preview_phase - preview_soft)) < 1e-12
        columns = dict(
            time_s=times,
            station_m=smod,
            planning_vx_mps=p_v,
            nominal_vx_mps=nominal,
            actual_vx_mps=actual[:, 0],
            actual_minus_nominal_mps=actual_minus_nominal,
            nominal_minus_planning_at_nominal_station_mps=nominal_soft,
            planning_phase_contribution_mps=phase,
            nominal_station_mismatch_m=station_mismatch,
            nominal_a_cmd_mps2=nominal_a,
            feedback_a_mps2=feedback,
            requested_a_for_next_latch_mps2=requested,
            applied_a_at_sample_mps2=physical_a,
            next_latch_station_m=latch_state[:, 4] % track.length,
            reference_a_mps2=a_base,
            computed_geometric_feedforward_mps2=a_geom,
            planning_speed_gradient_per_s=gradient,
            body_r_vy_mps2=rv,
            front_longitudinal_utilization=ux[:, 0],
            rear_longitudinal_utilization=ux[:, 1],
            front_lateral_utilization=uy[:, 0],
            rear_lateral_utilization=uy[:, 1],
            combined_utilization=rho,
            high_utilization=high,
        )
        with (OUT / (name + ".csv")).open("x", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(columns)
            writer.writerows(zip(*columns.values()))
        np.savez_compressed(
            OUT / (name + ".npz"),
            **columns,
            preview_station_mismatch_m=preview_station,
            preview_nominal_speed_error_mps=preview_speed,
            preview_phase_speed_mps=preview_phase,
            preview_soft_error_mps=preview_soft,
            preview_braking=node_brake,
            preview_horizon_node=preview_node_horizon,
        )

        def scope(mask):
            return {
                key: stats(value[mask])
                for key, value in dict(
                    actual_minus_planning=actual[:, 0] - p_v,
                    nominal_minus_planning=nominal - p_v,
                    actual_minus_nominal=actual_minus_nominal,
                    planning_phase=phase,
                    nominal_soft_error=nominal_soft,
                    nominal_station_mismatch=station_mismatch,
                    nominal_a=nominal_a,
                    feedback_a=feedback,
                    requested_a=requested,
                    currently_applied_a=physical_a,
                    geometric_a=a_geom,
                    planning_speed_gradient=gradient,
                    r_vy=rv,
                    front_longitudinal_utilization=ux[:, 0],
                    rear_longitudinal_utilization=ux[:, 1],
                    front_lateral_utilization=uy[:, 0],
                    rear_lateral_utilization=uy[:, 1],
                    combined_utilization=rho,
                ).items()
            }

        result["records"][name] = dict(
            record_sha256=sha(folder / "native.json.gz"),
            controller_configuration_id=identity(comp["controller_configuration"]),
            reference_a=stats(a_base),
            all_samples=scope(np.ones(len(s), dtype=bool)),
            high_utilization_samples=scope(high),
            high_utilization_sample_count=int(high.sum()),
            acceleration_clip_samples=int(np.sum(abs(requested - nominal_a - feedback) > 1e-12)),
            decomposition_residual_max=float(
                np.max(abs(actual[:, 0] - p_v - (actual_minus_nominal + nominal_soft + phase)))
            ),
            force_balance_fd_start_difference=stats(fd - physical_a - rv),
            preview_station_mismatch=stats(preview_station),
            preview_speed_error=stats(preview_speed),
            preview_phase_speed=stats(preview_phase),
            preview_soft_error=stats(preview_soft),
            preview_braking_phase_speed=stats(preview_phase[node_brake]),
            preview_braking_soft_error=stats(preview_soft[node_brake]),
            reconstructed_preview=(
                "Pure frozen make_preview on retained packet initial state; "
                "not original persisted preview telemetry or a new optimization"
            ),
        )
for g in ["A", "B"]:
    a = np.load(OUT / (g + "_baseline_1.npz"))
    b = np.load(OUT / (g + "_baseline_2.npz"))
    assert set(a.files) == set(b.files)
    assert all(np.array_equal(a[k], b[k]) for k in a.files)
result["diagnostic_arrays_identical_between_repeats"] = True
result["ledger_after"] = {str(p): sha(p) for p in ledger_paths}
assert result["ledger_after"] == ledger_hashes
for name, entry in index.items():
    assert sha(DATA / name) == entry["sha256"]
result["prior_W2A_indexed_files_unchanged"] = len(index)
result["post_source"] = guard.audit()
assert result["analysis_script_sha256"] == sha(__file__)
(OUT / "diagnosis.json").write_text(json.dumps(result, indent=2) + "\n")
print(
    json.dumps(
        {k: v for k, v in result.items() if k not in ["post_source", "source_contract", "records"]},
        indent=2,
    )
)
for name, r in result["records"].items():
    print(name, "high count", r["high_utilization_sample_count"])
    for k in [
        "actual_minus_planning",
        "nominal_minus_planning",
        "actual_minus_nominal",
        "nominal_a",
        "feedback_a",
        "geometric_a",
        "front_longitudinal_utilization",
        "front_lateral_utilization",
    ]:
        print(k, json.dumps(r["high_utilization_samples"][k]))
    print("preview", r["preview_station_mismatch"], r["preview_phase_speed"])
