"""One genuine two-second offline numerical case; never an external actuator test."""

import argparse
import hashlib
import json
import resource
import runpy
import sys
import time
import traceback
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))


def native_thread_witness():
    """Admission introspection only; usable by the scripted preflight without a claim."""
    import ctypes
    import os

    import psutil
    from threadpoolctl import threadpool_info

    from apex.sim_ready.runtime import check_threading

    process, pools = psutil.Process(), threadpool_info()
    check_threading(pools, process.num_threads())
    library = ctypes.CDLL(
        "/usr/local/lib/python3.12/site-packages/casadi/libcasadi-tp-openblas.so.0",
        mode=os.RTLD_NOLOAD | os.RTLD_NOW,
    )
    getter = library.openblas_get_num_threads
    getter.argtypes, getter.restype = [], ctypes.c_int
    private_threads = getter()
    if private_threads != 1:
        raise ValueError("CasADi private OpenBLAS is not SINGLE")
    return {
        "actual_os_threads": process.num_threads(),
        "threadpools": pools,
        "casadi_private_openblas_threads": private_threads,
        "rss_bytes": process.memory_info().rss,
    }


class Evidence:
    def __init__(self, directory):
        self.directory = Path(directory)

    @staticmethod
    def encode(value):
        if isinstance(value, Path):
            return str(value)
        if hasattr(value, "tolist"):
            return value.tolist()
        raise TypeError("Unsupported evidence type: " + type(value).__name__)

    def emit(self, kind, value):
        payload = json.dumps(value, default=self.encode, allow_nan=False, sort_keys=True) + "\n"
        total = sum(p.stat().st_size for p in self.directory.parent.rglob("*") if p.is_file())
        if total + len(payload.encode()) > 126000000:
            raise ValueError("RETAINED_OUTPUT_BUDGET")
        with (self.directory / (kind + ".jsonl")).open("a") as handle:
            handle.write(payload)
            handle.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--source-manifest-sha", required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    output = args.output
    evidence = Evidence(output)
    started, cpu = time.perf_counter(), time.process_time()
    module, owner, admission, numerical_started = None, None, None, False
    result = {"status": "BLOCKED", "genuine_optimization_started": False}
    try:
        gate = runpy.run_path(str(ROOT / "scripts/sim_ready/closure_gate.py"))
        claim = gate["enter_worker"](args.ledger, args.revision, args.source_manifest_sha)
        evidence.emit("claim", claim)
        from apex.sim_ready.runtime import bootstrap_linux

        admission = bootstrap_linux(
            ROOT,
            "/usr/local/lib/python3.12/site-packages",
            revision=args.revision,
            target="linux_arm64_py31214",
            source_manifest_sha=args.source_manifest_sha,
        )
        evidence.emit("admission", asdict(admission))
        from apex.config import load_vehicle_parameters
        from apex.models.tire.config import RACING_TIRE_PHYSICS
        from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
        from apex.sim_ready.composition import compose_levine
        from apex.sim_ready.module import ControlModule
        from apex.sim_ready.offline import OfflinePlantOwner, run_sequence
        from apex.sim_ready.reference import load_levine, validate_initial_state
        from apex.sim_ready.timing import HELD

        config = json.loads((ROOT / "configs/sim_ready/offline_closure_2s.json").read_text())
        if (
            config["attempt_key"] != gate["KEY"]
            or config["duration_seconds"] != 2
            or config["initial_state"] != [1.0, 0.0, -0.002733, -0.008398, 0.0, -0.493774]
            or config["actual_initial_input"] != [0.0, 0.0]
            or config["maximum_attempts"] != 1
        ):
            raise ValueError("Unsupported offline authorization/configuration")
        track, reference = load_levine(ROOT)
        parameters = load_vehicle_parameters(
            ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
        )
        plant = DynamicBicycle(parameters, track, tire_physics=RACING_TIRE_PHYSICS)
        validate_initial_state(
            config["initial_state"],
            track,
            reference,
            plant.diagnostics,
            config["actual_initial_input"],
        )
        screen = []
        for index in range(61):
            s = index * 0.05
            geometry, ref = track.sample(s), reference.sample(s)
            room = min(
                geometry.left_width - ref["e_y_ref_m"], geometry.right_width + ref["e_y_ref_m"]
            )
            if room < 0.08:
                raise ValueError("Initial local reference screen violates existing tracker margin")
            screen.append({"s_abs": s, "reference_corridor_clearance": room})
        evidence.emit(
            "preflight",
            {
                "configuration": config,
                "vehicle": asdict(parameters),
                "local_reference_screen": screen,
                "scope": "sampled local Frenet compatibility, not swept-body clearance",
            },
        )
        evidence.emit(
            "numerical_start",
            {
                "source_revision": args.revision,
                "kind": "genuine original IPOPT construction and NMPC",
                "monotonic": time.perf_counter(),
            },
        )
        numerical_started = True
        construction = time.perf_counter()
        module = ControlModule(
            lambda: compose_levine(ROOT, admission=admission),
            endpoint_id="independent-offline-numpy-plant",
            timing_mode=HELD,
            journal=lambda event: evidence.emit("control_event", asdict(event)),
        )
        evidence.emit(
            "resolved",
            {
                "configuration": module.session.components.snapshot,
                "solver_type": type(module.session.components.controller.solver).__module__
                + "."
                + type(module.session.components.controller.solver).__name__,
                "physical_plant_type": type(plant).__module__ + "." + type(plant).__name__,
                "construction_wall_seconds": time.perf_counter() - construction,
                "prediction_and_plant_are_distinct": plant
                is not module.session.components.controller.problem.model,
            },
        )
        owner = OfflinePlantOwner(
            plant,
            track,
            reference,
            config["initial_state"],
            config["actual_initial_input"],
            evidence.emit,
        )
        result = run_sequence(module, owner, evidence.emit)
        if result["status"] == "PASS" and (owner.substeps != 400 or owner.sample_id != 100):
            raise ValueError("Incomplete genuine physical observation window")
        evidence.emit("native_after", native_thread_witness())
    except Exception as error:
        result = {
            "status": "FAIL" if numerical_started else "BLOCKED",
            "termination_reason": type(error).__name__ + ": " + str(error),
        }
        evidence.emit(
            "exception",
            {
                "type": type(error).__name__,
                "message": str(error),
                "traceback": traceback.format_exc(),
            },
        )
    finally:
        if owner is not None and not owner.ended:
            owner.end(result.get("termination_reason", "WORKER_EXIT"))
        if module is not None:
            evidence.emit(
                "last_controller_diagnostics", module.session.components.controller.diagnostics()
            )
            module.close(result.get("termination_reason", "WORKER_EXIT"))
        result.update(
            source_revision=args.revision,
            genuine_optimization_started=numerical_started,
            worker_wall_seconds=time.perf_counter() - started,
            worker_cpu_seconds=time.process_time() - cpu,
            kernel_self_cpu_seconds=resource.getrusage(resource.RUSAGE_SELF).ru_utime
            + resource.getrusage(resource.RUSAGE_SELF).ru_stime,
            external_actuation=False,
            historical_allowances_changed=False,
            automatic_retry=False,
        )
        evidence.emit("worker_result", result)
        files = {
            str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(output.rglob("*"))
            if p.is_file() and p.name != "probe.log"  # Supervisor still owns open stdout.
        }
        (output / "index.json").write_text(json.dumps(files, indent=2) + "\n")
    print(json.dumps(result, default=Evidence.encode, allow_nan=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
