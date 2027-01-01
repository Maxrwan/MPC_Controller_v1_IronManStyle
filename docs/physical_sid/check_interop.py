"""Replay one existing synthetic SID case through the extracted Lite exporter."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

from apex.physics_v2.config import load_configuration
from tools.apex_workbench.m1_lab.sid import data, execution, maneuvers
from tools.apex_workbench.m1_lab.treatments import vehicle


def write(path, body):
    with path.open("x") as stream:
        json.dump(body, stream, indent=2, allow_nan=False)
        stream.write("\n")


def convert(lite, output, role, index, rec):
    name = f"{role}-{index}"
    folder = output / name
    start = 1_766_330_000_000_000_000 + (index + (10 if role == "validation" else 0)) * 10**10
    stamps = [start + round(t * 1e9) for t in rec["time_s"]]
    raw = output / f"{name}.jsonl"
    inputs = output / f"{name}-applied.csv"
    with raw.open("x") as stream:
        events = [
            dict(event="acknowledged_native", stamp_ns=start, delta_rad=-0.3, a_cmd_mps2=2.0),
            dict(event="state_estimate", stamp_ns=start + 1, valid=False),
        ]
        for i in range(0, len(stamps), 2):
            obs = rec["observed"][i]
            events.append(dict(
                event="state_estimate", stamp_ns=stamps[i], received_ns=stamps[i]+1_000_000,
                valid=True, flags=0 if i % 4 else 16, vx_mps=obs["vx"],
                vy_mps=obs["vy"], r_radps=obs["r"], e_psi_rad=0., s_abs_m=0., e_y_m=0.,
            ))
        for event in events:
            print(json.dumps(event), file=stream)
    with inputs.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["timestamp", "delta", "a_cmd"])
        writer.writerows((t, *pair) for t, pair in zip(stamps, rec["applied"], strict=True))
    args = [
        lite / "bin/apex-lite-export-sid", raw, inputs, folder, "--start-ns", str(start),
        "--stop-ns", str(stamps[-1]), "--maneuver", name, "--role", role, "--initial-vy-mps",
        str(rec["initial"][1]), "--calibration", "Synthetic truth fixture only", "--straight-cg-chart",
    ]
    subprocess.run(args, check=True)
    meta = json.loads((folder / "metadata.json").read_text())
    result = data.load_csv((folder / "observations.csv").read_text(), meta)
    assert result["original_timestamps"] == list(map(str, stamps))
    assert result["initial"] == rec["initial"] and result["applied"] == rec["applied"]
    assert result["observed"][0]["vy"] is None
    assert result["observed"][1] == {"vx": None, "vy": None, "r": None}
    if role == "training" and index == 1:
        missing, rejected = output / "missing-endpoint.csv", output / "rejected"
        missing.write_text("\n".join(inputs.read_text().splitlines()[:-1]) + "\n")
        error = subprocess.run([*args[:2], missing, rejected, *args[4:]], capture_output=True, text=True)
        assert error.returncode and "both window endpoints" in error.stderr and not rejected.exists()
    return result


def check(lite, output):
    output.mkdir()
    seed = maneuvers.demonstration("Noise-free axle stiffness")
    records, _, failure = maneuvers.synthesize(seed["maneuvers"], seed["truth"], seed["noise"], lambda: None)
    assert failure is None
    imported = {role: [convert(lite, output, role, i, rec) for i, rec in enumerate(group, 1)]
                for role, group in records.items()}
    try:
        data.bundle(imported["training"], imported["validation"], ["body_ay"])
    except ValueError as error:
        assert "insufficient observed body_ay" in str(error)
    else:
        raise AssertionError("An unavailable observation was accepted for fitting")
    fit = seed["fit"] | {"sigma": {key: data.SIGMA[key] for key in seed["fit"]["channels"]}}
    execution.run(
        dict(source="Imported", fit=fit, recordings=imported), lambda: None,
        lambda name, body: write(output / name, body), lambda _: None,
    )
    report = json.loads((output / "report.json").read_text())
    candidate = execution.candidate(report)
    assert candidate["identifiability"]["practical_rank"] == 2
    for key in candidate["adjustable"]:
        assert abs(report["fit"]["fitted"][key] - seed["truth"][key]) < 1e-6
    validation, = (case for case in candidate["maneuvers"] if case["role"] == "validation")
    record, = imported["validation"]
    assert validation["sha256"] == record["sha256"]
    assert validation["fitted_failure"] is validation["initial_failure"] is None
    assert validation["metric_coverage_s"] == record["time_s"][-1]
    for key in fit["channels"]:
        samples = sum(obs[key] is not None for obs in record["observed"])
        assert validation["fitted_metrics"][key]["samples"] == samples
        assert validation["fitted_metrics"][key]["rmse"] < 1e-6
    write(output / "apex-sid-candidate.json", candidate)

    # Apply the documented field mapping to a separate synthetic-only registry.
    registry = json.loads(json.dumps(vehicle()[2]))
    registry["name"] = "synthetic_sid_mapping_check"
    for name in candidate["adjustable"]:
        entry = registry["parameters"][name]
        entry["value"] = candidate["configuration"]["vehicle"][name]
        entry["source"] = "Synthetic mapping check; " + candidate["dataset_sha256"]
    mapped = output / "synthetic-vehicle-v2-check.json"
    write(mapped, registry)
    parameters, _, _, identity = load_configuration(mapped)
    for name in candidate["adjustable"]:
        assert getattr(parameters, name) == report["fit"]["fitted"][name]
    print(json.dumps(dict(
        evaluations=report["evaluations"], disposition=report["disposition"],
        stiffness={k: report["fit"]["fitted"][k] for k in candidate["adjustable"]},
        practical_rank=candidate["identifiability"]["practical_rank"], validation=validation,
        dataset_sha256=candidate["dataset_sha256"], synthetic_registry_identity=identity,
    ), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lite_release", type=Path)
    parser.add_argument("new_output_dir", type=Path)
    args = parser.parse_args()
    check(args.lite_release.resolve(), args.new_output_dir)
