"""Bounded Experiment C runner around the pinned M1 Workbench event driver."""
import argparse
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic, perf_counter_ns

import numpy as np

from apex.control.m1 import profile
from apex.control.m1.factory import compose
from apex.control.m1.assets import installed_assets
from apex.control.mpc.cost import TerminalSchedule
from apex.control.trajectory.tracker import TVLQR
from apex.physics_v2.config import load_configuration
from tools.apex_workbench.m1_lab.assets.independent_v2 import DynamicBicycleV2
from tools.apex_workbench.m1_lab.sandbox import verify
from ..w2.qualify import modal_rows, qualify_frames
from ..w2.reference import digest, load_reference

ROOT = Path(__file__).resolve().parents[5]
LAB = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "configs/planning/task007b/gamma_1p000"
WORKER_HASH = "55e49373a69d030f9d33b27dda7fbc1f47142d380abf4fed9cfa8c8c3aa166a1"
GRAPH = profile.GRAPH
ATTEMPTS = (("C1", 3), ("C2", 3), ("C1", 90), ("C2", 90))
MIN_QUALIFIED_SPEED = 1.0  # prospective stop outside the tested operating envelope


def source_inputs():
    verify()
    if digest(REFERENCE / "planning_reference.csv") != "f1c582bb0667ae7aa8393c66eb0b811ad45ae9cdd9e496634f7c06015fdd27c4":
        raise ValueError("Historical gamma-1 reference changed")
    if digest(REFERENCE / "track_source.json") != profile.TRACK_HASH:
        raise ValueError("Frozen track identity differs")
    if digest(LAB / "worker.py") != WORKER_HASH:
        raise ValueError("Workbench driver identity differs")
    return load_reference(REFERENCE)


def starting_state(ref):
    first = ref.sample(0)
    speed = first["v_ref_mps"]
    return np.array([speed, 0, speed * first["kappa_ref_1pm"], first["e_psi_ref_rad"], 0, first["e_y_ref_m"]])


def session_with_reference(root, configuration, solver_factory, **transport):
    session = compose(root, solver_factory, **transport)
    reference = source_inputs()
    # The track geometry and identity match. Only the numeric Planning
    # inputs use gamma-1. Preserve the exact frozen graph and session.
    controller = session.worker._controller
    session._reference = reference
    session._reference_folder = REFERENCE
    controller.racing_reference = reference
    controller.speed_reference = reference
    return session


class Bicycle(DynamicBicycleV2):
    def __init__(self, parameters, track, tire_physics, record):
        super().__init__(parameters, track, tire_physics=tire_physics)
        self.record = record
        self.t = 0

    def reset(self, x):
        pass

    def latch(self, u, t):
        # V2 diagnostics validate the physically realized force before receipt.
        self.diagnostics(self.state, u)

    def step(self, x, u, dt):
        start = perf_counter_ns()
        after = super().step(x, u, dt)
        self.record("plant_interval_cost", t=self.t, integration_ns=perf_counter_ns()-start,
                    inverse_evaluations=0)
        self.t += round(dt * 1e9)
        return after

    def diagnostics(self, x, u):
        self.state = x.copy()
        return super().diagnostics(x, u)


def driver(kind):
    from .plant import DiscreteSlipX
    file = LAB / "worker.py"
    source = file.read_text()

    def seam(old, new):
        nonlocal source
        if source.count(old) != 1:
            raise ValueError("Pinned Workbench seam differs")
        source = source.replace(old, new)

    seam("    plant = module.DynamicBicycleV2(p, ref.track, tire_physics=tire)",
         "    plant = experiment_plant(p, ref.track, tire, record)")
    seam('    x = np.array([4.0, 0.0, 4.0 * r["kappa_ref_1pm"], r["e_psi_ref_rad"], 0.0, r["e_y_ref_m"]])',
         "    x = starting_state(ref)\n    plant.reset(x)")
    seam("        gate()\n        now = t / NS",
         '        gate()\n        require(x[0] >= minimum_speed, "QUALIFIED_SPEED_FLOOR")\n        now = t / NS')
    seam("                u, latch_t = native, t",
         "                plant.latch(native, t)\n                u, latch_t = native, t")
    seam("        planning_sha256=profile.REFERENCE_HASH,", "        planning_sha256=reference_hash,")
    seam("        effective_vehicles=effective_identity(treatment[\"physics\"]),",
         "        effective_vehicles=effective_identity(treatment[\"physics\"]),\n        experiment_plant_id=experiment_kind,")
    namespace = dict(__name__="isolated_hf_w3_driver", __file__=str(file))
    exec(compile(source, str(file)+" (HF-W3 isolated composition)", "exec"), namespace)
    namespace.update(
        session_for=session_with_reference, starting_state=starting_state, minimum_speed=MIN_QUALIFIED_SPEED,
        reference_hash=digest(REFERENCE / "planning_reference.csv"), experiment_kind=kind,
        experiment_plant=lambda p, track, tire, record: (Bicycle(p, track, tire, record) if kind == "C1"
                                                        else DiscreteSlipX(p, track, record)),
    )
    return namespace


def qualify():
    from .plant import DiscreteSlipX
    ref = source_inputs()
    session = session_with_reference(installed_assets(), {}, lambda _: None,
                                     frame="map", clock="nominal-simulation", latch_producer="ideal-latch",
                                     history_capacity=128, now_ns=0)
    p, tire, _, _ = load_configuration(installed_assets() / profile.VEHICLE)
    problem = session.worker._controller.problem
    assert sha256(problem.evaluate.serialize().encode()).hexdigest() == GRAPH
    frames = qualify_frames(ref)
    if not frames["pass_"]:
        raise ValueError("Frame qualification")
    modes = modal_rows(ref, problem, TVLQR(problem.model, ref.track, 0.01), TerminalSchedule(p))
    max_nmpc = max(abs(v) for row in modes for v in row["nmpc"])
    max_tvlqr_error = max(abs(a-b) for row in modes for a,b in zip(row["tvlqr"],row["tvlqr_exact"]))
    # Analytic small-slip boundary at the prospective lower rolling speed.
    from ..w2.qualify import rk_stability
    yaw_pole = -(p.front_cornering_stiffness*p.lf**2 + p.rear_cornering_stiffness*p.lr**2) / p.yaw_inertia / MIN_QUALIFIED_SPEED
    floor_multiplier = abs(rk_stability(yaw_pole * profile.NODE_PERIOD / profile.SUBSTEPS)) ** profile.SUBSTEPS
    if max(max_nmpc, floor_multiplier) >= 1 or max_tvlqr_error > 0.05:
        raise ValueError("Frozen map suitability")
    x = starting_state(ref)
    events = []
    plant = DiscreteSlipX(p, ref.track, lambda event, **data: events.append(dict(event=event, **data)))
    plant.reset(x)
    plant.latch((0.0,0.0), 0)
    half = DiscreteSlipX(p, ref.track, lambda *a, **k: None, max_step_ns=500_000)
    half.reset(x)

    def preflight(endpoint):
        next_x = endpoint.step(x, (0.0, 0.0), 0.005)
        endpoint.latch((0.005, 0.1), 5_000_000)
        return endpoint.step(next_x, (0.005, 0.1), 0.004321123)

    refinement = float(np.max(abs(preflight(plant) - preflight(half))))
    if refinement > 1e-5:
        raise ValueError("C2 half-step qualification")
    common = Bicycle(p,ref.track,tire,lambda *a,**k: None)
    common.diagnostics(x, (0.0, 0.0))
    common.latch((0.0,0.0),0)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    return dict(revision=revision, passed=True, floor_yaw_multiplier=floor_multiplier,
                graph=GRAPH, reference=digest(REFERENCE/"planning_reference.csv"), initial=x.tolist(),
                plant_half_step_max_error=refinement, projection_error=frames["max_error_s_y_psi"], max_nmpc_mode=max_nmpc,
                max_tvlqr_damping_error=max_tvlqr_error, startup_probe=events)


def one(kind, duration, output):
    source_inputs()
    ns = driver(kind)
    with output.open("x") as stream:
        try:
            summary = ns["run"](stream, LAB/"assets/independent_v2.py", duration*10**9, lambda: None,
                                [0], ns["baseline"]())
        except Exception as error:
            stream.write(json.dumps(dict(event="run_failed", reason=str(error)))+"\n")
            raise
    return summary


def campaign(output, revision, qualification):
    current = subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    if current != revision:
        raise ValueError("Reviewed source identity differs")
    certificate = json.loads(qualification.read_text())
    if not (certificate["passed"] is True and certificate["revision"] == current
            and certificate["graph"] == GRAPH
            and certificate["reference"] == digest(REFERENCE/"planning_reference.csv")):
        raise ValueError("Exact-source qualification required")
    output.mkdir()
    ledger = output / "ledger.jsonl"
    elapsed = 0.0
    with ledger.open("x") as records:
        def log(**fields):
            records.write(json.dumps(fields)+"\n")
            records.flush()
            os.fsync(records.fileno())
        log(revision=current, reference=digest(REFERENCE/"planning_reference.csv"), graph=GRAPH)
        for index, (kind,duration) in enumerate(ATTEMPTS):
            file = output / f"{index+1}_{kind}_{duration}s.jsonl"
            limit = int(min(225, 900-elapsed))
            if limit <= 0:
                break
            claim = json.dumps(dict(kind=kind, duration=duration, output=str(file.absolute()), revision=current))
            log(event="consumed", kind=kind, simulated_s_limit=duration, wall_s_limit=limit, claim=claim)
            start = monotonic()
            with file.with_suffix(".stderr").open("x") as stderr:
                try:
                    result = subprocess.run([sys.executable, "-m", __spec__.name, "_worker",
                                             kind, str(duration), str(file)], stdout=stderr,
                                            stderr=stderr, timeout=limit, check=False,
                                            env=os.environ | {"APEX_HF_W3_CLAIM": claim})
                    code = result.returncode
                except subprocess.TimeoutExpired:
                    code = "worker_wall_timeout"
            elapsed += monotonic()-start
            summary = None
            peak = np.zeros(3)
            solver_failures = 0
            if file.exists():
                reference = load_reference(REFERENCE)
                with file.open() as records_file:
                    for line in records_file:
                        row = json.loads(line)
                        if row["event"] == "optimizer_inspection":
                            solver_failures += (row.get("observation") or {}).get("success") is not True
                        if row["event"] == "summary":
                            summary = row
                        if row["event"] == "state":
                            x = row["x"]
                            ref = reference.sample(x[4])
                            heading = (x[3]-ref["e_psi_ref_rad"]+np.pi)%(2*np.pi)-np.pi
                            peak = np.maximum(peak, abs(np.array([x[5]-ref["e_y_ref_m"], heading,
                                                                  x[0]-ref["v_ref_mps"]])))
            passed = bool(code == 0 and not solver_failures and summary and summary["activations"] > 0 and summary["applications"] > 0
                          and summary["min_clearance_m"] >= 0.08 and peak[0] <= .25 and peak[1] <= .35
                          and (summary["simulated_s"] == duration if duration == 3 else summary["lap_s"] is not None))
            log(event="outcome", kind=kind, exit=code, passed=passed, aggregate_wall_s=elapsed,
                peak_errors=peak.tolist(), solver_failures=solver_failures, summary=summary)
            if not passed:
                return 2
    return 0


def main():
    mode, *args = sys.argv[1:]
    if mode == "qualify":
        print(json.dumps(qualify(), indent=2, allow_nan=False))
        return 0
    if mode == "_worker" and len(args) == 3:
        kind, duration, output = args
        if (kind, int(duration)) not in ATTEMPTS:
            raise ValueError("Invalid admitted trial")
        lease = os.environ.pop("APEX_HF_W3_CLAIM", "")
        if not lease:
            raise ValueError("Worker requires a campaign reservation")
        claim = json.loads(lease)
        ledger = [json.loads(line) for line in (Path(output).parent/"ledger.jsonl").read_text().splitlines()]
        if (ledger[-1].get("claim") != lease or claim["kind"] != kind or claim["duration"] != int(duration)
                or claim["output"] != str(Path(output).absolute())):
            raise ValueError("Worker reservation differs")
        one(kind, int(duration), Path(output))
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("reviewed_revision")
    parser.add_argument("qualification", type=Path)
    options = parser.parse_args([mode, *args])
    lock = ROOT / "results/workbench-m1-lab/.worker.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return campaign(options.output, options.reviewed_revision, options.qualification)


if __name__ == "__main__":
    raise SystemExit(main())
