"""Read-only reconciliation of retained native runs; no controller construction/step."""

import gzip
import json
import os
import subprocess
import sys
from pathlib import Path

from .execution import ROOT, Execution, producer_hashes
from .history import write
from .run import context
from .source import sha

PRODUCER = "a9c8465"


def audit(output):
    execution = Execution(output)
    _, _, target, basis = context(execution)
    import casadi as ca
    import numpy as np

    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle

    def deny(*args, **kwargs):
        raise AssertionError("Retained-data audit forbids optimization and physical stepping")

    ca.nlpsol = deny
    DynamicBicycle.step = deny

    from .config import SOURCE
    from .metrics import analyze

    output = execution.output
    summary = json.loads((output / "campaign.json").read_text())
    original_code = {}
    for name, expected in json.loads((output / "stage_a_attempts/3/gate.json").read_text())[
        "producer_sha256"
    ].items():
        import hashlib

        content = subprocess.check_output(["git", "show", PRODUCER + ":" + name], cwd=ROOT)
        original_code[name] = hashlib.sha256(content).hexdigest()
        if original_code[name] != expected:
            raise ValueError("Numerical producer does not match the archived implementation commit")
    results, original_error = [], None
    for trial in summary["trials"]:
        folder = output / "trials" / trial["name"]
        request = json.loads((folder / "request.json").read_text())
        composition = json.loads((folder / "composition.json").read_text())
        observed = json.loads((folder / "execution.json").read_text())
        if request["producer_sha256"] != original_code or not observed["source_unchanged"]:
            raise ValueError("Numerical source identity failure")
        nominal, plant = composition["nominal_parameters"], composition["plant_parameters"]
        changed = [key for key in nominal if nominal[key] != plant[key]]
        expected_changes = [] if request["reduction"] == 0 else ["front_cornering_stiffness"]
        if (
            changed != expected_changes
            or composition["backup_parameters"]["front_cornering_stiffness"]
            != nominal["front_cornering_stiffness"]
        ):
            raise ValueError("Plant-only discrepancy separation failed")
        for module in composition["imported_scientific_source"].values():
            if "path" in module and sha(module["path"]) != module["sha256"]:
                raise ValueError("Imported source changed")
        with gzip.open(folder / "native.json.gz", "rt") as stream:
            native = json.load(stream)
        raw, segments = native["raw"], native["segments"]
        if any(request["weights_m"]):
            raise ValueError("This audit applies to the four stopped zero-correction pilots")
        corrected, spatial = analyze(
            raw, segments, target, target, basis, execution.protocol, False
        )
        original = json.loads((folder / "report.json").read_text())
        if corrected["target_error"] != original["target_error"] or not corrected["eligible"]:
            raise ValueError("Read-only metric correction changed the pilot conclusion")
        stored = np.load(folder / "spatial.npz")
        for key in stored.files:
            if not np.array_equal(stored[key], spatial[key]):
                raise ValueError("Native spatial reconstruction changed: " + key)
        # Every physics interval must use the most recently actually applied pair.
        application_times = np.r_[0.0, [v["application_time"] for v in raw["controls"]]]
        commands = np.array(
            [raw["plans"][0]["prepositioned_control"]]
            + [[v["delta"], v["a_cmd"]] for v in raw["controls"]]
        )
        for segment in segments:
            index = np.searchsorted(application_times, segment["start"] + 1e-10, side="right") - 1
            if not np.array_equal(commands[index], segment["control"]):
                raise ValueError("Segment command differs from the actual application history")
        error = stored["target_error_m"]
        contrast = (
            0.0
            if original_error is None
            else float(np.sqrt(np.mean((error - original_error) ** 2)))
        )
        if original_error is None:
            original_error = error.copy()
        corrected.update(
            original_numerical_producer=subprocess.check_output(
                ["git", "rev-parse", PRODUCER], cwd=ROOT, text=True
            ).strip(),
            measurement=original["measurement"],
            throughput_sim_s_per_wall_s=original["throughput_sim_s_per_wall_s"],
            actual_state_rows=len(raw["states"]),
            actual_application_rows=len(raw["controls"]),
            physics_segments=len(segments),
            successful_preparations=sum(p["success"] for p in raw["plans"]),
            mismatch_error_contrast_rms_m=contrast,
            original_report_sha256=sha(folder / "report.json"),
            native_sha256=sha(folder / "native.json.gz"),
            monitored_peak_rss_bytes=max(v["rss_bytes"] for v in observed["observations"]),
            original_rss_label_caveat="Original measurement peak_rss_bytes was end-of-run RSS; "
            "use independently monitored peak below.",
        )
        write(folder / "audit_report.json", corrected)
        results.append(dict(name=trial["name"], reduction=request["reduction"], report=corrected))
    write(
        output / "audit.json",
        dict(
            scope="Same-agent native-data reconciliation, not independent Verification",
            status="PASS",
            controller_source=SOURCE,
            numerical_producer=subprocess.check_output(
                ["git", "rev-parse", PRODUCER], cwd=ROOT, text=True
            ).strip(),
            audit_producer_sha256=producer_hashes(),
            trials=results,
            target_errors_and_eligibility_unchanged=True,
            corrected_fields=(
                "Applied steering rate uses actual latch intervals; explicit health counts"
            ),
            numerical_reruns=0,
            outcome=summary["scientific_outcome"],
            stop_reason=summary["stop_reason"],
        ),
    )
    # Bind retained raw bytes; preserve previous reports, histories and unsuccessful software logs.
    inventory = {
        str(p.relative_to(output)): dict(bytes=p.stat().st_size, sha256=sha(p))
        for p in sorted(output.rglob("*"))
        if p.is_file() and "runtime" not in p.relative_to(output).parts
    }
    write(output / "retained_inventory.json", inventory)
    print(json.dumps(dict(status="PASS", trials=len(results), numerical_reruns=0)))


if __name__ == "__main__":
    os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
    # context/bootstrap must run before NumPy; audit imports it after context in the caller below.
    raise SystemExit(audit(Path(sys.argv[1])))
