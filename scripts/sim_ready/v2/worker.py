"""Native preflight or the separately claimed, independently reviewed one-shot V2 smoke."""

import argparse
import json
import os
import runpy
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", required=True)
    p.add_argument("--source-manifest-sha", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--replacement-smoke", action="store_true")
    p.add_argument("--readiness")
    p.add_argument("--attempt-ledger")
    a = p.parse_args()
    if a.smoke and a.replacement_smoke:
        raise ValueError("ONE_EXPERIMENT_MODE_REQUIRED")
    from apex.sim_ready.v2.runtime import bootstrap

    admission = bootstrap(
        ROOT,
        "/usr/local/lib/python3.12/site-packages",
        revision=a.revision,
        source_manifest_sha=a.source_manifest_sha,
    )
    out = Path(a.output)
    out.mkdir(parents=True, exist_ok=False)
    from apex.config import load_vehicle_parameters
    from apex.models.tire.config import RACING_TIRE_PHYSICS
    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.sim_ready.reference import load_levine, validate_initial_state
    from apex.sim_ready.v2.composition import compose_selected
    from apex.sim_ready.v2.reference import ExternalReference, levine_message
    from apex.sim_ready.v2.synthetic import INITIAL

    track, provider = load_levine(ROOT)
    message = levine_message(ROOT, track, provider)
    reference = ExternalReference(message, track, frame="map")
    parameters = load_vehicle_parameters(
        ROOT / "configs/vehicles/synthetic_dynamic_test_vehicle.yaml"
    )
    plant = DynamicBicycle(parameters, track, tire_physics=RACING_TIRE_PHYSICS)
    validate_initial_state(INITIAL, track, reference, plant.diagnostics, (0, 0))
    from apex.control.mpc.preview import make_preview

    preview = make_preview(
        track, parameters, reference, 0, horizon=8, dt=0.1, racing_reference=reference
    )
    if preview.values.shape != (11, 9):
        raise ValueError("PREVIEW_SHAPE")
    example = runpy.run_path(str(ROOT / "examples/sim_ready/v2/scripted_session.py"))
    config = example["configuration"](track)
    if not (a.smoke or a.replacement_smoke):
        import casadi

        def denied(*args, **kwargs):
            raise RuntimeError("OPTIMIZER_PROHIBITED_PREFLIGHT")

        casadi.nlpsol = denied
        components = compose_selected(
            ROOT, reference, admission=admission, solver_factory=lambda pb, opts: None
        )
        assert components.controller.config.horizon == 8
        scripted = example["run"](out / "scripted")
        result = {
            "status": "PASS",
            "scope": "NATIVE_ADMISSION_AND_SCRIPTED_ONLY",
            "revision": a.revision,
            "source_manifest_sha256": a.source_manifest_sha,
            "reference_sha256": reference.sha256,
            "native": admission.native,
            "scripted": scripted,
            "optimizer_constructed": False,
        }
    else:
        if not a.readiness:
            raise ValueError("INDEPENDENT_READINESS_REQUIRED")
        ready = json.loads(Path(a.readiness).read_text())
        if (
            ready.get("status") != "PASS"
            or ready.get("revision") != a.revision
            or ready.get("reference_sha256") != reference.sha256
            or ready.get("scope")
            != (
                "ONE_V2_CORRECTIVE_REPLACEMENT_2S"
                if a.replacement_smoke
                else "ONE_V2_2S_SYNTHETIC_SMOKE"
            )
        ):
            raise ValueError("READINESS_SOURCE_OR_SCOPE_MISMATCH")
        if a.replacement_smoke:
            import hashlib

            contract_path = ROOT / "configs/sim_ready/v2/corrective/replacement_smoke.json"
            contract = json.loads(contract_path.read_text())
            if (
                ready.get("source_manifest_sha256") != a.source_manifest_sha
                or ready.get("runtime_image") != contract["runtime_image"]
                or ready.get("contract_sha256")
                != hashlib.sha256(contract_path.read_bytes()).hexdigest()
                or contract["initial_state"] != list(INITIAL)
                or contract["reference_sha256"] != reference.sha256
            ):
                raise ValueError("EXACT_REPLACEMENT_READINESS_MISMATCH")
        # Exclusive persistent claim; intentionally never cleared, including on failure.
        if not a.attempt_ledger:
            raise ValueError("PERSISTENT_ATTEMPT_LEDGER_REQUIRED")
        claim = Path(a.attempt_ledger)
        with claim.open("x") as stream:
            json.dump(
                {
                    "revision": a.revision,
                    "reference_sha256": reference.sha256,
                    "maximum_attempts": 1,
                    "duration_seconds": 2,
                    "pid": os.getpid(),
                    "historical_allowances": "UNTOUCHED",
                    "scope": ready["scope"],
                    "source_manifest_sha256": a.source_manifest_sha,
                },
                stream,
                indent=2,
            )
        from apex.sim_ready.v2.control import APEXControl
        from apex.sim_ready.v2.evidence import Evidence
        from apex.sim_ready.v2.synthetic import SyntheticPlantEndpoint, run_2s

        evidence = Evidence(
            out / "run",
            {
                "source_revision": a.revision,
                "source_manifest_sha256": a.source_manifest_sha,
                "native": admission.native,
                "configuration": config,
                "reference_sha256": reference.sha256,
                "plant": "independent original NumPy DynamicBicycle synthetic parameters",
                "vehicle_parameters": asdict(parameters),
                "engine_source_identity": {
                    "revision": "48adbdf64d492592d15e23c917aca71fa58aa8a5",
                    "file": "src/apex/models/vehicle/dynamic_bicycle.py",
                    "sha256": __import__("hashlib")
                    .sha256((ROOT / "src/apex/models/vehicle/dynamic_bicycle.py").read_bytes())
                    .hexdigest(),
                },
                "launch_arguments": sys.argv,
                "physics_dt_seconds": 0.005,
                "timing_mode": "genuine100_fixed_logical100ms",
                "scope": "GENUINE_2S_SYNTHETIC_NO_EXTERNAL_ACTUATION",
                "replacement_attempt": a.replacement_smoke,
                "scientific_profile_sha256": __import__("hashlib")
                .sha256(
                    (ROOT / "configs/performance/apex_performance_synthetic_v1.json").read_bytes()
                )
                .hexdigest(),
            },
        )
        control = APEXControl(
            config,
            track=track,
            factory=lambda ref: compose_selected(ROOT, ref, admission=admission),
            evidence=evidence,
        )
        assert control.load_reference(message)["status"] == "REFERENCE_LOADED"
        owner = SyntheticPlantEndpoint(plant, track, reference, evidence)
        result = run_2s(control, owner)
    (out / "result.json").write_text(
        json.dumps(result, indent=2, default=lambda v: v.__dict__) + "\n"
    )
    print(json.dumps(result, default=lambda v: v.__dict__))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
