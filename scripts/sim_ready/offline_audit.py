"""Read-only post-exit reconciliation; never execute a controller or plant."""

import hashlib
import json
import math
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(ledger, claim):
    ledger = Path(ledger)
    output = ledger / "output"

    def rows(name):
        return [json.loads(line) for line in (output / (name + ".jsonl")).read_text().splitlines()]

    def require(condition, reason):
        if not condition:
            raise ValueError(reason)

    index = json.loads((output / "index.json").read_text())
    required = {
        name + ".jsonl"
        for name in [
            "claim",
            "admission",
            "preflight",
            "resolved",
            "numerical_start",
            "preparation",
            "plant",
            "segment",
            "control_event",
            "plant_latch",
            "decision",
            "availability",
            "plant_end",
            "native_after",
            "last_controller_diagnostics",
            "worker_result",
        ]
    }
    require(required <= index.keys(), "Missing required worker evidence")
    for name, digest in index.items():
        path = output / name
        require(
            path.resolve().is_relative_to(output.resolve())
            and not path.is_symlink()
            and sha(path) == digest,
            "Worker inventory mismatch: " + name,
        )
    require(rows("claim")[0] == claim, "Source claim mismatch")
    require(
        json.loads((ledger / "worker_started.json").read_text())["nonce"] == claim["nonce"],
        "Worker generation mismatch",
    )
    admission = rows("admission")[0]
    require(
        admission["source"]["head"] == claim["source_revision"]
        and admission["source"]["export_manifest_sha256"] == claim["source_manifest_sha256"],
        "Admitted source mismatch",
    )
    supervisor = json.loads((output / "result.json").read_text())
    require(supervisor["complete"] and supervisor["cleanup_confirmed"], "Worker cleanup failed")
    require(supervisor["wall_seconds"] <= 180, "Worker wall cap exceeded")
    result = rows("worker_result")[-1]
    require(
        result["status"] == "PASS"
        and result["genuine_optimization_started"]
        and result["source_revision"] == claim["source_revision"],
        "No valid genuine worker result",
    )
    require(
        result["simulated_seconds"] == 2 and result["kernel_self_cpu_seconds"] <= 120,
        "Worker duration/CPU cap violated",
    )
    config = rows("preflight")[0]["configuration"]
    resolved = rows("resolved")[0]
    require(
        resolved["solver_type"] == "apex.optimization.solvers.ipopt.IpoptSolver"
        and resolved["physical_plant_type"] == "apex.models.vehicle.dynamic_bicycle.DynamicBicycle"
        and resolved["prediction_and_plant_are_distinct"],
        "Wrong numerical implementation",
    )
    require(
        config["initial_state"] == [1.0, 0.0, -0.002733, -0.008398, 0.0, -0.493774]
        and config["actual_initial_input"] == [0.0, 0.0],
        "Unapproved initial condition",
    )
    segments, observations = rows("segment"), rows("plant")
    require(len(segments) == 400 and len(observations) == 401, "Incomplete physical history")
    latches, decisions, preparations = rows("plant_latch"), rows("decision"), rows("preparation")
    require(len(latches) == 101 and len(decisions) == 200, "Incorrect event/application coverage")
    require(
        latches[0]["prelaunch"] and latches[0]["prelaunch_wall_seconds"] >= 0,
        "Startup preposition missing",
    )
    require(
        latches[0]["report"]["command"]
        == preparations[0]["packet_stored_not_active"]["controls"][0],
        "Wrong startup preposition",
    )
    for i, row in enumerate(latches):
        require(row["report"]["application_id"] == i + 1, "Application ID gap/replay")
        expected = 0.0 if i == 0 else (i - 1) * 0.02
        require(abs(row["report"]["application_time"] - expected) <= 1e-10, "Application cadence")
    for i, row in enumerate(segments):
        require(
            abs(row["start"] - i * 0.005) <= 1e-10 and abs(row["end"] - (i + 1) * 0.005) <= 1e-10,
            "Physical time gap",
        )
        require(
            row["state_before"] == observations[i]["state"]
            and row["state_after"] == observations[i + 1]["state"],
            "Physical state discontinuity",
        )
        require(
            row["actual_held_input"] == latches[1 + i // 4]["report"]["command"],
            "Requested command substituted for actual held input",
        )
        require(all(math.isfinite(v) for v in row["state_after"]), "Nonfinite physical state")
    require(
        all(
            0.5 <= row["state"][0] <= 6
            and row["left_clearance"] >= 0
            and row["right_clearance"] >= 0
            for row in observations
        ),
        "Observed plant domain exit",
    )
    for i, row in enumerate(decisions):
        require(
            abs(row["time"] - i * 0.01) <= 1e-10
            and row["sample_id"] == i // 2
            and abs(row["capture_time"] - (i // 2) * 0.02) <= 1e-10,
            "Restamped/reordered decision feedback",
        )
    completions = {row["plan_id"]: row for row in rows("availability")}
    for row in preparations:
        ticket, diagnostics = row["ticket"], row["diagnostics"]
        require(
            diagnostics["success"]
            and "SCRIPTED" not in diagnostics["status"].upper()
            and isinstance(diagnostics["iterations"], int),
            "Not a genuine successful preparation",
        )
        release = ticket["release_time"]
        require(
            diagnostics["source_state"] == observations[round(release / 0.005)]["state"],
            "Preparation did not use authentic release state",
        )
        delay = 0.0 if ticket["plan_id"] == 0 else 0.1
        require(
            abs(ticket["available_time"] - release - delay) <= 1e-10,
            "Incorrect simulated availability delay",
        )
        if ticket["plan_id"] and ticket["available_time"] <= 2 + 1e-10:
            event = completions[ticket["plan_id"]]
            require(
                event["status"] == "ACCEPTED"
                and abs(event["time"] - ticket["available_time"]) <= 1e-10,
                "Packet chronology",
            )
    native = rows("native_after")[-1]
    samples = json.loads((output / "supervision_samples.json").read_text())
    require(
        samples
        and all(
            r["threads"] == 1 and r["rss_bytes"] <= 1073741824 and r["cpu_seconds"] < 120
            for r in samples
        ),
        "Sampled native resource fault",
    )
    require(
        native["actual_os_threads"] == native["casadi_private_openblas_threads"] == 1
        and all(p["num_threads"] == 1 for p in native["threadpools"]),
        "Native thread fault",
    )
    require(
        rows("plant_end")[-1]["no_more_steps"]
        and result["no_more_steps_confirmed_by_independent_synthetic_owner"],
        "Termination unconfirmed",
    )
    require(
        sum(p.stat().st_size for p in ledger.rglob("*") if p.is_file()) < 134000000,
        "Retained output cap exceeded",
    )
    return {
        "status": "PASS",
        "source_revision": claim["source_revision"],
        "worker_files_verified": len(index),
        "segments": len(segments),
        "decisions": len(decisions),
        "latches_including_prelaunch": len(latches),
        "preparations": len(preparations),
        "availability_events": len(completions),
        "peak_sampled_rss_bytes": max(r["rss_bytes"] for r in samples),
        "maximum_sampled_threads": max(r["threads"] for r in samples),
    }
