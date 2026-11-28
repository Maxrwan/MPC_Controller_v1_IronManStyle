"""Read-only analysis of submitted Pi evidence; never imports controller/numerical code.

Usage from the repository root:
  PYTHONDONTWRITEBYTECODE=1 .venv/bin/python \
    exports/pi_compute_benchmark_v0/reviews/pi5_20261128/analyze.py \
    --input /path/to/pi5_results --output /path/to/package/results/fresh-directory
"""

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import subprocess
import sys
import tarfile
from collections import Counter
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2]
DELIVERY = "2a6597410309a187ddbfd1ce393dcc09af71a7bb"
sys.path.insert(0, str(PACKAGE))
from common import distribution, write  # noqa: E402


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def inventory(root):
    entries = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("Unexpected source symlink: " + str(path))
        if path.is_file():
            entries[str(path.relative_to(root))] = {
                "bytes": path.stat().st_size,
                "sha256": sha(path),
            }
    return entries


def timings(plans, ticks, controls):
    result = {}
    for phase, rows in (
        ("all", plans),
        ("startup", [p for p in plans if p.get("startup")]),
        ("recurring", [p for p in plans if not p.get("startup")]),
        ("warm", [p for p in plans if p.get("warm_start")]),
        ("cold", [p for p in plans if p.get("warm_start") is False]),
    ):
        result["ipopt_" + phase] = distribution(
            [(p.get("solver") or {}).get("solve_time") for p in rows], 0.1
        )
        result["preparation_" + phase] = distribution([p.get("prepare_wall_s") for p in rows], 0.1)
    result["tracker_update"] = distribution([t.get("update_wall_s") for t in ticks], 0.01)
    controls = [c for c in controls if c.get("mode") == "trajectory"]
    result["tracker_validated_applied"] = distribution(
        [c.get("total_time") for c in controls], 0.01
    )
    result["command_validation_applied"] = distribution(
        [c.get("command_validation_time") for c in controls], 0.01
    )
    return result


def compare(actual, expected, location):
    if isinstance(expected, dict):
        if actual.keys() != expected.keys():
            raise ValueError("Object keys differ: " + location)
        for key in expected:
            compare(actual[key], expected[key], location + "/" + key)
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12):
            raise ValueError("Numeric mismatch: " + location)
    elif actual != expected:
        raise ValueError("Mismatch: " + location)


def csv_matches(path, distributions):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if {r["population"] for r in rows} != distributions.keys():
        raise ValueError("CSV populations differ: " + str(path))
    for row in rows:
        expected = distributions[row["population"]]
        parsed = {key: None if row[key] == "" else float(row[key]) for key in expected}
        compare(parsed, expected, str(path) + "/" + row["population"])


def image_binding(path, expected):
    """Bind Docker's config ID to the saved image's OCI index without executing it."""
    result = {}
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            if member.name == "blobs/sha256/" + expected.split(":", 1)[1]:
                data = archive.extractfile(member).read()
                if hashlib.sha256(data).hexdigest() != expected.split(":", 1)[1]:
                    raise ValueError("Image configuration digest mismatch")
                config = json.loads(data)
                result.update(
                    config_digest=expected,
                    architecture=config["architecture"],
                    os=config["os"],
                    config_blob_sha256_verified=True,
                )
            elif member.name == "manifest.json":
                result["docker_save_manifest"] = json.loads(archive.extractfile(member).read())
            elif member.name == "index.json":
                result["oci_index"] = json.loads(archive.extractfile(member).read())
    if result.get("config_digest") != expected or result.get("architecture") != "arm64":
        raise ValueError("Saved ARM64 image configuration not found")
    wanted = "blobs/sha256/" + expected.split(":", 1)[1]
    if result["docker_save_manifest"][0]["Config"] != wanted:
        raise ValueError("Docker save manifest does not bind expected config")
    result["explanation"] = (
        "Pi host reports image configuration digest; Docker Desktop records OCI index digest. "
        "The saved archive binds both; different digest types do not indicate different contents."
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--image-archive", type=Path)
    args = parser.parse_args()
    root, output = args.input.resolve(), args.output.resolve()
    if not output.is_relative_to((PACKAGE / "results").resolve()) or output.is_relative_to(root):
        parser.error("Use a fresh directory inside the package's results directory")
    output.mkdir(parents=True, exist_ok=False)
    before = inventory(root)
    write(output / "input_manifest.json", {"source_root": str(root), "files": before})
    manifest = read(PACKAGE / "source_manifest.json")
    frozen_scenarios = read(PACKAGE / "scenarios.json")
    recorded = read(PACKAGE / "validation_record.json")
    baselines = recorded["delivery_executable_sha256"]
    reports, timing_rows = [], []
    phase_values = []
    all_plans, all_ticks, all_controls = [], [], []
    trace = []
    for run in sorted(path for path in root.iterdir() if path.is_dir()):
        config, summary = read(run / "run_configuration.json"), read(run / "summary.json")
        if not (run / "FINISHED").is_file() or (run / "RUNNING").exists():
            raise ValueError("Run not finalized: " + run.name)
        hash_mismatches = [
            p
            for p, digest in config["package_files_sha256"].items()
            if not (PACKAGE / p).is_file() or sha(PACKAGE / p) != digest
        ]
        if hash_mismatches:
            raise ValueError("Submitted package identities differ: " + repr(hash_mismatches))
        for relative, digest in config["package_files_sha256"].items():
            blob = subprocess.check_output(
                [
                    "git",
                    "-C",
                    str(PACKAGE),
                    "show",
                    DELIVERY + ":exports/pi_compute_benchmark_v0/" + relative,
                ]
            )
            if hashlib.sha256(blob).hexdigest() != digest:
                raise ValueError("Exact Git delivery mismatch: " + relative)
        compare(config["scenarios"], frozen_scenarios, run.name + "/scenarios")
        if config["scientific_revision"] != manifest["scientific_revision"]:
            raise ValueError("Scientific revision mismatch")
        if config["producer_reference"] != manifest["producer_reference"]:
            raise ValueError("Producer mismatch")
        for p, digest in baselines.items():
            if config["package_files_sha256"].get(p) != digest:
                raise ValueError("Delivery identity mismatch: " + p)
        host = (run / "host.txt").read_text()
        model = re.search(r"Raspberry Pi 5 Model B Rev [0-9.]+", host)
        image = re.search(r"image_id=(sha256:[0-9a-f]+) platform=([^\n]+)", host)
        if not model or not image:
            raise ValueError("Missing submitted Pi model/image evidence")
        run_plans, run_ticks, run_controls, windows = [], [], [], []
        for folder in sorted(run.glob("rep-*")):
            plans, ticks = read(folder / "plans.json"), read(folder / "tracker.json")
            raw, worker = read(folder / "raw_simulation.json"), read(folder / "worker_summary.json")
            scenario, resolved = (
                read(folder / "scenario.json"),
                read(folder / "resolved_configuration.json"),
            )
            supervisor, samples = (
                read(folder / "supervisor.json"),
                read(folder / "resource_samples.json"),
            )
            wanted = next(w for w in frozen_scenarios["windows"] if w["name"] == scenario["name"])
            compare({k: scenario[k] for k in wanted}, wanted, folder.name + "/scenario")
            if [p["plan_id"] for p in plans] != list(range(len(plans))):
                raise ValueError("Unexpected plan identity sequence")
            if len(plans) != len(raw["plans"]):
                raise ValueError("Native/wrapper plan count mismatch")
            for observation, native in zip(plans, raw["plans"]):
                for key in (
                    "plan_id",
                    "release_time",
                    "planner_total_time",
                    "solve_time",
                    "warm_start",
                    "success",
                    "primal_infeasibility",
                    "max_slack",
                ):
                    compare(observation[key], native[key], folder.name + "/plans/" + key)
            for module, entry in worker["apex_imports"].items():
                path = "vendor/src/apex" + entry["path"].split("/vendor/src/apex", 1)[1]
                if entry["sha256"] != manifest["files"][path]["sha256"]:
                    raise ValueError("Imported source hash mismatch: " + module)
            if len(samples) != supervisor["sample_count"]:
                raise ValueError("Resource sample count mismatch")
            if max(s["rss_bytes"] for s in samples) != supervisor["peak_sampled_rss_bytes"]:
                raise ValueError("Peak sampled RSS mismatch")
            # Composition is checked against the frozen profile without constructing a controller.
            profile = read(
                PACKAGE / "vendor/configs/performance/apex_performance_synthetic_v1.json"
            )["profile"]
            for actual, expected in (
                (resolved["mpc"], profile["nmpc"]["configuration"]),
                (resolved["tracker"], profile["tracker"]["configuration"]),
                (resolved["solver"], profile["nmpc"]["solver"]["explicit_effective_options"]),
                (resolved["vehicle"], profile["vehicle"]["parameters"]),
                (resolved["planning"], profile["planning"]),
            ):
                compare(actual, expected, folder.name + "/resolved_configuration")
            if resolved["architecture"] != "A" or not resolved["warm_start"]:
                raise ValueError("Architecture/warm-start mismatch")
            if (
                scenario["simulation"]["latency_mode"] != "measured"
                or scenario["simulation"]["codriver_delay"] is not None
            ):
                raise ValueError("Unexpected scheduling convention")
            dist = timings(plans, ticks, raw.get("controls", []))
            reported = next(w for w in summary["windows"] if w["window"] == scenario["name"])
            compare(dist, reported["distributions"], folder.name + "/distributions")
            pools = worker["pools_before"] + worker["pools_after"]
            temps = [v["temperature_c"] for s in samples for v in s.get("sensors", {}).values()]
            native_plans = raw["plans"]
            pending = [
                {k: p.get(k) for k in ("plan_id", "release_time", "completion_time", "success")}
                for p in native_plans
                if p.get("completed") is False
            ]
            handoffs, controls, states = (
                raw.get("handoffs", []),
                raw.get("controls", []),
                raw.get("states", []),
            )
            nominal_releases = sum(not release["urgent"] for release in raw.get("releases", []))
            misses = Counter(m["reason"] for m in raw.get("misses", []))
            window = {
                "name": scenario["name"],
                "folder": folder.name,
                "status": worker["status"],
                "self_check": config["self_check"],
                "stop_reason": raw["stop_reason"],
                "simulation_failure": raw["failure"],
                "end_simulated_time_s": raw["end_time"],
                "optimizations": len(plans),
                "startup": sum(p["startup"] for p in plans),
                "recurring": sum(not p["startup"] for p in plans),
                "solver_failures": sum(not p["solver_success"] for p in plans),
                "controller_failures": sum(not p["controller_success"] for p in plans),
                "unprepared_packets": sum(not p["packet_prepared"] for p in plans),
                "maximum_slack_m": max(p["max_slack"] for p in plans),
                "maximum_primal_infeasibility": max(p["primal_infeasibility"] for p in plans),
                "ipopt_iterations": {
                    "minimum": min(p["iterations"] for p in plans),
                    "median": statistics.median(p["iterations"] for p in plans),
                    "maximum": max(p["iterations"] for p in plans),
                },
                "tracker_updates": len(ticks),
                "applied_controls": len(controls),
                "tracker_failures": sum(not t["success"] for t in ticks),
                "tracker_misses": len(raw.get("codriver_misses", [])),
                "planner_misses": dict(misses),
                "nominal_releases": nominal_releases,
                "urgent_releases": sum(r["urgent"] for r in raw.get("releases", [])),
                "accepted_handoffs": sum(h["accepted"] for h in handoffs),
                "rejected_handoffs": sum(not h["accepted"] for h in handoffs),
                "fallbacks": len(raw.get("fallbacks", [])),
                "pending_at_end": pending,
                "boundary_violation_samples": sum(s["boundary_violation"] for s in states),
                "minimum_recorded_reserve_s": min(
                    (s["reserve"] for s in raw.get("reserves", [])), default=None
                ),
                "maximum_abs_tracking_error": {
                    key: max((abs(c["error_" + key]) for c in controls), default=None)
                    for key in ("vx", "e_y", "e_psi")
                },
                "construction_wall_s": worker["construction_wall_s"],
                "loop_wall_s": worker["loop_wall_s"],
                "loop_process_cpu_s": worker["loop_process_cpu_s"],
                "plant_step_wall_s": worker["plant_step_wall_s"],
                "worker_process_cpu_s": worker["worker_process_cpu_s"],
                "peak_sampled_rss_bytes": supervisor["peak_sampled_rss_bytes"],
                "resource_sample_count": len(samples),
                "temperature_c": {"minimum": min(temps), "maximum": max(temps)} if temps else None,
                "observed_thread_counts": supervisor["observed_process_thread_counts"],
                "maximum_threads_with_cpu_delta": supervisor["maximum_threads_with_cpu_delta"],
                "loaded_pool_threads": sorted({p["num_threads"] for p in pools}),
                "loaded_pool_targets": sorted({p["architecture"] for p in pools}),
                "packages": worker["packages"],
                "machine": worker["machine"],
                "python": worker["python"],
                "container_os": worker["os_release"]["PRETTY_NAME"],
                "imported_apex_modules_matched": len(worker["apex_imports"]),
                "distributions": dist,
            }
            windows.append(window)
            run_plans.extend(plans)
            run_ticks.extend(ticks)
            run_controls.extend(controls)
            for pop, row in dist.items():
                timing_rows.append(
                    {
                        "run": run.name,
                        "self_check": config["self_check"],
                        "window": scenario["name"],
                        "population": pop,
                        **row,
                    }
                )
            if not config["self_check"]:
                phase_values.extend(p for p in plans if not p["startup"])
                for p in plans:
                    trace.append(
                        {
                            "window": scenario["name"],
                            "plan_id": p["plan_id"],
                            "startup": p["startup"],
                            "release_time_s": p["release_time"],
                            "ipopt_s": p["solver"]["solve_time"],
                            "prepare_s": p["prepare_wall_s"],
                            "prediction_s": p["prediction_time"],
                            "gain_s": p["gain_time"],
                            "preview_s": p["preview_time"],
                            "solver_adapter_s": p["solver_adapter_time"],
                        }
                    )
        dist = timings(run_plans, run_ticks, run_controls)
        compare(dist, summary["distributions"], run.name + "/aggregate_distributions")
        csv_matches(run / "timing_summary.csv", dist)
        for pop, row in dist.items():
            timing_rows.append(
                {
                    "run": run.name,
                    "self_check": config["self_check"],
                    "window": "ALL",
                    "population": pop,
                    **row,
                }
            )
        reports.append(
            {
                "run": run.name,
                "created_utc": config["created_utc"],
                "self_check": config["self_check"],
                "status": summary["status"],
                "model": model.group(),
                "image_config_digest": image.group(1),
                "image_platform": image.group(2),
                "matched_package_files": len(config["package_files_sha256"]),
                "recorded_governors": sorted(
                    set(re.findall(r"\n(ondemand|performance|powersave|schedutil)\n", host))
                ),
                "host_temperatures_c": [float(t) for t in re.findall(r"temp=([0-9.]+)'C", host)],
                "host_throttling_reports": re.findall(r"throttled=(0x[0-9a-fA-F]+)", host),
                "whole_run_wall_s": summary["whole_run_wall_s"],
                "supervisor_process_cpu_s": summary["supervisor_process_cpu_s"],
                "children_process_cpu_s": summary["children_process_cpu_s"],
                "peak_sampled_worker_rss_bytes": summary["peak_sampled_worker_rss_bytes"],
                "distributions": dist,
                "windows": windows,
            }
        )
        if not config["self_check"]:
            all_plans.extend(run_plans)
            all_ticks.extend(run_ticks)
            all_controls.extend(run_controls)
    phase_keys = ("prediction_time", "solver_adapter_time", "preview_time", "gain_time")
    phases = {key: statistics.mean(p[key] for p in phase_values) for key in phase_keys}
    phases["other_preparation"] = statistics.mean(
        p["prepare_wall_s"] - sum(p[key] for key in phase_keys) for p in phase_values
    )
    nominal = sum(
        w["nominal_releases"] for run in reports if not run["self_check"] for w in run["windows"]
    )
    busy = sum(
        w["planner_misses"].get("planner_busy", 0)
        for run in reports
        if not run["self_check"]
        for w in run["windows"]
    )
    record = {
        "status": "WORK_COMPLETE_PENDING_REVIEW",
        "analysis_date": "2026-11-28",
        "scope": "Read-only analysis of submitted artifacts; no controller or Pi execution",
        "package_delivery_revision": DELIVERY,
        "scientific_revision": manifest["scientific_revision"],
        "producer_reference": manifest["producer_reference"],
        "source_root": str(root),
        "input_file_count": len(before),
        "input_total_bytes": sum(p["bytes"] for p in before.values()),
        "input_manifest_sha256": sha(output / "input_manifest.json"),
        "analyzer_sha256": sha(Path(__file__)),
        "runs": reports,
        "closed_loop_distributions": timings(all_plans, all_ticks, all_controls),
        "recurring_phase_mean_s": phases,
        "nominal_release_opportunities": nominal + busy,
        "nominal_releases": nominal,
        "planner_busy_misses": busy,
        "planner_busy_opportunity_proportion": busy / (nominal + busy),
        "audits": {
            "all_source_files_unchanged_during_analysis": before == inventory(root),
            "all_recorded_package_hashes_match_delivery": True,
            "all_recorded_package_hashes_match_exact_git_delivery": True,
            "all_imported_apex_hashes_match_frozen_inventory": True,
            "all_resolved_controller_configs_match_frozen_profile": True,
            "all_scenarios_match_delivery": True,
            "all_json_timing_summaries_recomputed_from_raw": True,
            "all_timing_summary_csv_values_match_raw": True,
            "native_and_wrapper_plan_identity_timing_feasibility_match": True,
            "resource_sample_counts_and_peak_rss_match_raw": True,
        },
        "limits": [
            "One board, one closed-loop repetition, 2 s per starting region",
            "Startup self-check is separate from closed-loop populations",
            "Two fully measured preparations are not scheduler-ready by the window end",
            "No Pi clock-frequency, cooling, supply or competing-load series was captured",
            "Self-reported board/OS telemetry from submitted artifacts; no live board inspection",
            "Sampled RSS/temperature/thread observations are not continuous maxima or WCET",
            "No deployment, physical Safety, guaranteed real-time, scientific acceptance "
            "or Pi 4 comparison",
        ],
    }
    if not record["audits"]["all_source_files_unchanged_during_analysis"]:
        raise ValueError("Submitted source changed while reading")
    if args.image_archive:
        digests = {r["image_config_digest"] for r in reports}
        if len(digests) != 1:
            raise ValueError("Submitted runs used different reported image IDs")
        binding = image_binding(args.image_archive, next(iter(digests)))
        write(output / "image_identity_binding.json", binding)
        record["image_identity_binding"] = binding
        record["audits"]["image_config_digest_matches_saved_transfer_archive"] = True
    write(output / "plan_timing_trace.json", trace)
    with (output / "timing_distributions.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, list(timing_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(timing_rows)
    with (output / "submitted_raw_evidence.tar.gz").open("xb") as stream:
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            for relative in before:
                archive.add(root / relative, arcname="pi5_results/" + relative, recursive=False)
    if before != inventory(root):
        raise ValueError("Submitted source changed during archival")
    record["submitted_raw_archive_sha256"] = sha(output / "submitted_raw_evidence.tar.gz")
    write(output / "review_record.json", record)
    print(
        json.dumps(
            {
                "output": str(output),
                "input_files": len(before),
                "audits": record["audits"],
                "planner_busy_misses": busy,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
