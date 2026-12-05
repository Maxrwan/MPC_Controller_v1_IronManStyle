"""Independent retained-data audit. Standard library only; no scientific execution."""
import bisect
import csv
import hashlib
import json
import math
import subprocess
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
REV = "c19d98c01c90ee5b16cc8e41d2c82b4addd56001"
EXE = "35437a4203d73251535816253bbb42fb04e8c75c"
GEXE = "223c32efc81289791639df33e0c5caf3c4a7aa29"
FROZEN = "48adbdf64d492592d15e23c917aca71fa58aa8a5"
NAMES = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
BASE = "results/physics_refinement_v2/authorized_20261204_94d339a/G5"
CAMPAIGN = "results/physics_refinement_v2/continuation_20261205"
checks = []


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)
    checks.append(detail)


def load(path):
    return json.loads((ROOT / path).read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest((ROOT / path).read_bytes())


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def pinned_hashes(rev, paths):
    paths = list(paths)
    data = git("cat-file", "--batch") if not paths else subprocess.run(
        ["git", "cat-file", "--batch"], cwd=ROOT,
        input="".join(f"{rev}:{p}\n" for p in paths).encode(),
        stdout=subprocess.PIPE, check=True,
    ).stdout
    result, pos = {}, 0
    for path in paths:
        end = data.index(b"\n", pos)
        header = data[pos:end].split()
        check(header[1] == b"blob", f"pinned blob exists {rev}:{path}")
        size = int(header[2]); pos = end + 1
        result[path] = digest(data[pos:pos + size]); pos += size + 1
    return result


def wrap(v):
    return (v + math.pi) % (2 * math.pi) - math.pi


def unwrap(values):
    out = [values[0]]
    for a, b in zip(values, values[1:]):
        out.append(out[-1] + wrap(b - a))
    return out


def linear(times, values, t):
    i = bisect.bisect_right(times, t) - 1
    if i < 0:
        return values[0]
    if i >= len(times) - 1:
        return values[-1]
    f = (t - times[i]) / (times[i + 1] - times[i])
    return values[i] + f * (values[i + 1] - values[i])


class PeriodicSpline:
    """Independent cyclic tridiagonal cubic interpolation of retained tables."""
    def __init__(self, x, y):
        self.x, self.y, self.length = x, list(y), x[-1]
        self.y[-1] = self.y[0]
        n = len(x) - 1
        h = [x[i + 1] - x[i] for i in range(n)]
        slope = [(self.y[i + 1] - self.y[i]) / h[i] for i in range(n)]
        a = [0.0] + h[:-1]
        b = [2 * (h[i - 1] + h[i]) for i in range(n)]
        c = h[:-1] + [0.0]
        rhs = [6 * (slope[i] - slope[i - 1]) for i in range(n)]
        alpha = beta = h[-1]
        gamma = -b[0]
        b[0] -= gamma
        b[-1] -= alpha * beta / gamma

        def solve(rhs):
            d, r = list(b), list(rhs)
            for i in range(1, n):
                f = a[i] / d[i - 1]
                d[i] -= f * c[i - 1]
                r[i] -= f * r[i - 1]
            r[-1] /= d[-1]
            for i in range(n - 2, -1, -1):
                r[i] = (r[i] - c[i] * r[i + 1]) / d[i]
            return r

        q = solve(rhs)
        u = [0.0] * n; u[0], u[-1] = gamma, alpha
        z = solve(u)
        f = (q[0] + beta * q[-1] / gamma) / (1 + z[0] + beta * z[-1] / gamma)
        self.m = [v - f * w for v, w in zip(q, z)]
        self.m.append(self.m[0])

    def __call__(self, value):
        value %= self.length
        i = bisect.bisect_right(self.x, value) - 1
        h = self.x[i + 1] - self.x[i]
        a = (self.x[i + 1] - value) / h
        b = (value - self.x[i]) / h
        return (a * self.y[i] + b * self.y[i + 1] +
                ((a ** 3 - a) * self.m[i] + (b ** 3 - b) * self.m[i + 1]) * h * h / 6)


def tracking(rows, end, reference):
    squared, total = [0.0] * 3, 0.0
    for i, row in enumerate(rows):
        w = (rows[i + 1]["time"] if i + 1 < len(rows) else end) - row["time"]
        check(w >= 0, "nonnegative tracking quadrature weight")
        goals = (reference[0](row["s_abs"]), wrap(reference[1](row["s_abs"])), reference[2](row["s_abs"]))
        for j, (name, goal) in enumerate(zip(("e_y", "e_psi", "vx"), goals)):
            squared[j] += w * (row[name] - goal) ** 2
        total += w
    return [math.sqrt(s / total) for s in squared]


def close(a, b, tol=1e-11):
    return abs(a - b) <= tol


def audited_archive(record):
    check(sha(record["path"]) == record["sha256"], f"archive hash {record['path']}")
    inventory = {x["path"]: x for x in record["members"]}
    actual = []
    with tarfile.open(ROOT / record["path"], "r:gz") as archive:
        for member in archive:
            check(member.isfile(), f"regular archive member {member.name}")
            check(member.name in inventory, f"listed archive member {member.name}")
            expected = inventory[member.name]
            value = archive.extractfile(member).read()
            check(len(value) == expected["bytes"] == member.size, f"member size {member.name}")
            check(digest(value) == expected["sha256"] == sha(member.name), f"member hash {member.name}")
            actual.append(member.name)
    check(set(actual) == set(inventory) and len(actual) == len(inventory), "complete unique archive member set")
    return dict(path=record["path"], sha256=record["sha256"], verified_members=len(actual))


def audit():
    check(git("rev-parse", "HEAD").decode().strip() == REV, "exact reviewed delivery revision")
    report = load("docs/physics_refinement_v2/recovery_20261205/validation_record.json")
    old = load("docs/physics_refinement_v2/execution_20261204/validation_record.json")
    analysis = load(f"{CAMPAIGN}/analysis/analysis.json")
    plan = load("configs/physics_refinement_v2/corrective_execution_plan.json")
    recovered = load("docs/physics_refinement_v2/recovery_20261205/G5_RECOVERED_ASSESSMENT.json")
    receipt = load("docs/physics_refinement_v2/recovery_20261205/independent/receipt.json")
    original = load("docs/physics_refinement_v2/execution_20261204/INDEPENDENT_identity.json")
    bindings = report["source_bindings"]
    pinned = pinned_hashes(EXE, bindings)
    delivery_bindings = pinned_hashes(REV, bindings)
    for path, expected in bindings.items():
        check(delivery_bindings[path] == expected == pinned[path], f"activated source binding {path}")
    runtime_diff = git("diff", "--name-only", EXE, REV, "--", "src", "scripts", "configs", "tests", "pyproject.toml", "uv.lock").decode().splitlines()
    check(not runtime_diff, "reporting delivery leaves executable scientific members unchanged")
    for entry in original["frozen"] + original["archives"]:
        check(sha(entry["path"]) == entry["sha256"], f"protected historical identity {entry['path']}")
    # Existing legacy source must remain byte-identical to the frozen scientific baseline.
    frozen_files = git("ls-tree", "-r", "--name-only", FROZEN, "--", "src", "configs").decode().splitlines()
    frozen_hash = pinned_hashes(FROZEN, frozen_files)
    legacy_changed = [p for p in frozen_files if sha(p) != frozen_hash[p]]
    # V2 is an explicitly separate package; admission correction is separately reviewed.
    # These reviewed integration/admission extensions predate the conservative execution.
    # The frozen original is immutable Git evidence, not an assertion that current
    # shared orchestration files contain no explicitly reviewed extensions.
    allowed = ["src/apex/control/mpc/controller.py", "src/apex/control/mpc/preview.py",
               "src/apex/control/mpc/problem.py", "src/apex/control/mpc/symbolic_model.py",
               "src/apex/control/trajectory/planner.py", "src/apex/models/vehicle/dynamic_bicycle.py",
               "src/apex/simulation/asynchronous.py"]
    check(all(p in allowed for p in legacy_changed), "frozen existing source differs only in enumerated prior reviewed integration extensions")
    archive_info = [audited_archive(report[k]) for k in ("prior_complete_G5_archive", "new_complete_evidence")]
    for path, expected in report["report_source_sha256"].items():
        check(pinned_hashes(REV,[path])[path] == expected, f"reported document identity {path}")
    for path, expected in report["recovered_G5"]["receipts_sha256"].items():
        check(sha(path) == expected, f"recovery activation receipt {path}")
    check(receipt["disposition"] == "PASS" and receipt["reviewed_revision"] == report["corrective_reviewed_revision"], "exact independent recovery PASS")
    check(receipt["assessment_sha256"] == sha(receipt["assessment_path"]), "independently accepted G5 assessment identity")
    check(receipt["original_raw_sha256"] == sha(f"{BASE}/raw.json") == recovered["original_raw_sha256"], "unchanged consumed original G5 raw")
    check(load(f"{BASE}/failure.json")["error"] == "assignment destination is read-only", "original G5 failure preserved")
    check(not (ROOT / BASE / "summary.json").exists() and not (ROOT / BASE / "completed.json").exists(), "no fabricated original G5 successful summary/completion")

    with (ROOT / "configs/planning/synthetic_grand_prix_v1/planning_reference.csv").open() as stream:
        source = [{k: float(row[k]) for k in ("s_track_m","e_y_ref_m","e_psi_ref_rad","v_ref_mps")} for row in csv.DictReader(stream)]
    manifest = load("configs/planning/synthetic_grand_prix_v1/planning_manifest.json")
    length = manifest["closed_track_length_m"]
    x = [r["s_track_m"] for r in source]; x[-1] = length
    reference = [PeriodicSpline(x, [r[k] for r in source]) for k in ("e_y_ref_m", "e_psi_ref_rad", "v_ref_mps")]
    cache = load(report["cache"]["path"])
    check(sha(report["cache"]["path"]) == report["cache"]["file_sha256"], "unchanged conservative enriched cache file")
    payload_digest = digest(json.dumps({k:v for k,v in cache.items() if k != "sha256"}, sort_keys=True, separators=(",", ":")).encode())
    check(payload_digest == cache["sha256"] == report["cache"]["payload_sha256"], "enriched cache payload identity")
    cache_sources = {"src/apex/"+p:v for p,v in cache["binding"]["model"]["sha256"].items()}
    check(pinned_hashes(REV,cache_sources) == cache_sources, "exact cache model dependency source identities")
    check(cache["binding"]["track"] == manifest["track_sha256"] and cache["s_m"][0] == 0 and cache["s_m"][-1] == length and cache["values"][0] == cache["values"][-1], "cache Planning track grid and periodic value seam identity")
    check(cache["mathematical_gate_pass"] and cache["defect_ratio"] <= .7 and cache["diagnostics"]["max_steering_rate_radps"] <= 1 and cache["diagnostics"]["max_utilization"] <= 1, "prior cache mathematical prerequisite")
    enriched_reference = [reference[0], PeriodicSpline(cache["s_m"], [r[2] for r in cache["values"]]), reference[2]]
    configuration = load("configs/vehicles/physics_refinement_v2.json")
    config_id = digest(json.dumps(configuration,sort_keys=True,separators=(",", ":")).encode())
    check(config_id == old["configuration_identity"], "exact common V2 vehicle/tire configuration identity")
    results, retained = {}, {}
    for case in ("G5", "E5", "G10", "D5", "M5"):
        folder = BASE if case == "G5" else f"{CAMPAIGN}/{case}"
        raw = load(f"{folder}/raw.json")
        telemetry = load(f"{folder}/physics_telemetry.json")
        journal = load(f"{folder}/preparation_journal.json")
        summary = recovered if case == "G5" else load(f"{folder}/summary.json")
        prediction = recovered["prediction"] if case == "G5" else load(f"{folder}/prediction_metrics.json")
        supervisor = load(f"{folder}.supervisor.json")
        provenance = load(f"{folder}/provenance.json")
        check(provenance["configuration"] == configuration and provenance["configuration_identity"] == config_id, f"{case} exact configuration provenance")
        case_plan = next(c for c in plan["cases"] if c["id"] == case)
        states = raw["states"]; times = [r["time"] for r in states]
        check(all(a < b for a,b in zip(times, times[1:])), f"{case} strictly ordered recorded truth")
        check(all(all(math.isfinite(r[k]) for k in NAMES) for r in states), f"{case} finite physical state rows")
        check(raw["initial_state"] == plan["common_initial"]["state"] == [states[0][k] for k in NAMES], f"{case} exact common initial state")
        check(raw["failure"] is None and not raw["fallbacks"] and not raw["misses"] and not raw["codriver_misses"] and all(h["accepted"] for h in raw["handoffs"]), f"{case} no modeled failure/fallback/rejected handoff/deadline miss")
        check(supervisor["returncode"] == (1 if case == "G5" else 0) and not supervisor["forced_kill"], f"{case} preserved correct worker disposition")
        if case != "G5":
            check(load(f"{folder}.dispatch.json")["executable_revision"] == EXE, f"{case} exact executable dispatch")
            check(load(f"{folder}.preflight.json")["passed"], f"{case} mandatory successful preflight retained")
            check(load(f"{folder}/completed.json")["summary"] == summary and summary["pass_gate"], f"{case} successful original summary and completion")
            check(summary["simulation"]["planner_dt"] == 1 / case_plan["planner_hz"] and summary["simulation"]["injected_delay"] == .06 and summary["simulation"]["codriver_delay"] == 0 and summary["simulation"]["plant_dt"] == .005, f"{case} controlled timing configuration")
        source_pinned = pinned_hashes(GEXE if case == "G5" else EXE, provenance["source_sha256"])
        check(source_pinned == provenance["source_sha256"], f"{case} exact numerical executable source provenance")
        check(summary["pass_gate"], f"{case} original or independently recovered scientific gate")
        check(provenance["native"]["mode_name"] == "single", f"{case} SINGLE native API receipt")
        check(all(j["success"] and j["status"] == "Solve_Succeeded" and j["max_slack"] <= 1e-5 and j["optimizer_output_admission"]["accepted"] and j["optimizer_output_admission"]["raw_feasibility"]["passed"] and j["optimizer_output_admission"]["restored_feasibility"]["passed"] for j in journal), f"{case} all optimizer and unchanged scientific slack gates")
        check(raw["plans"] == journal, f"{case} exact preparation journal")
        completed = [j for j in journal if not j.get("startup") and j.get("completed")]
        check(all(close(j["completion_time"] - j["release_time"], .06) and j["actual_state"][4] > j["source_state"][4] for j in completed), f"{case} 60ms controlled availability with advancing physical progress")
        check(all(not c["boundary_violation"] for c in states), f"{case} no recorded boundary violation")
        check(all(t["frenet_denominator"] >= .01 and t["fzf"] >= 1e-6 and t["fzr"] >= 1e-6 and max(t["front_combined_utilization"],t["rear_combined_utilization"]) <= 1+1e-9 for t in telemetry), f"{case} telemetry physical-domain and force utilization gates")
        check(all(t["cf"] == (49.50000000000001 if case == "M5" else 45.) and t["cr"] == (40.5 if case == "M5" else 45.) for t in telemetry), f"{case} exact plant mismatch treatment")
        check(len(telemetry) == len(states) and all(t["time"] == s["time"] for t,s in zip(telemetry,states)), f"{case} telemetry covers all physical rows")
        force_residual = max(abs(t["front_body_x"]+t["fx_rear"]-2*t["a_cmd"]) for t in telemetry)
        front_rotation_residual = max(max(abs(t["front_body_x"]-(t["fx_front"]*math.cos(s["delta"])-t["fyf"]*math.sin(s["delta"]))), abs(t["front_body_y"]-(t["fx_front"]*math.sin(s["delta"])+t["fyf"]*math.cos(s["delta"])))) for t,s in zip(telemetry,states))
        acceleration_residual = max(max(abs(t["body_ax"]-t["a_cmd"]),abs(t["body_ay"]-t["total_body_y"]/2)) for t in telemetry)
        check(max(force_residual,front_rotation_residual,acceleration_residual) < 1e-12, f"{case} retained force rotation and body-acceleration algebra consistency")
        check(min(r["vx"] for r in states) >= .5 and max(r["vx"] for r in states) <= 6, f"{case} physical speed domain")
        check(all(abs(c["delta"]) <= .4 and -3 <= c["a_cmd"] <= 2 for c in raw["controls"]), f"{case} applied input limits")
        steering_rate = max(abs(b["delta"] - a["delta"]) / (b["application_time"] - a["application_time"]) for a,b in zip(raw["controls"], raw["controls"][1:]))
        check(steering_rate <= 1+1e-12, f"{case} steering-rate bound within floating rounding")

        # Reconstruct append-only evidence independently, including late completion replacement.
        saved, updates, count, last_checkpoint = {}, {}, 0, None
        with (ROOT / folder / "execution.jsonl").open("rb") as stream:
            for line in stream:
                check(line.endswith(b"\n"), f"{case} complete journal line")
                record = json.loads(line)
                check(record["sequence"] == count, f"{case} continuous journal sequence")
                count += 1; kind, value = record["kind"], record["payload"]
                if kind == "identity":
                    check(value["case"] == case_plan and value["common_initial"] == plan["common_initial"], f"{case} exact execution identity")
                    check(value["cache_identity"] == (cache["sha256"] if case == "E5" else None), f"{case} correct selected cache")
                elif kind == "checkpoint":
                    last_checkpoint = value
                    for key, rows in value["records"].items():
                        saved.setdefault(key, []).extend(rows)
                elif kind == "preparation_completion":
                    updates[value["plan_id"]] = value
        saved["plans"] = [updates.get(p["plan_id"],p) for p in saved["plans"]]
        check(all(rows == raw[k] for k,rows in saved.items()), f"{case} complete raw/checkpoint array reconciliation")
        check(last_checkpoint["physical_time"] == raw["end_time"] == raw["terminal_state"]["time"] and last_checkpoint["physical_state"] == raw["terminal_state"]["state"], f"{case} reconciled terminal physical endpoint")
        endpoint = {"time":raw["end_time"], **dict(zip(NAMES, raw["terminal_state"]["state"]))}
        crossing = []
        for a,b in zip(states, states[1:] + [endpoint]):
            for lap in range(int(a["s_abs"] // length) + 1, int(b["s_abs"] // length) + 1):
                crossing.append(a["time"]+(lap*length-a["s_abs"])/(b["s_abs"]-a["s_abs"])*(b["time"]-a["time"]))
        if case in ("G5", "E5", "G10"):
            check(len(crossing) == 1 and close(crossing[0],raw["lap_times"][0]) and raw["end_time"] < 90, f"{case} independently reconciled full lap")
        else:
            check(close(raw["end_time"],6) and len(crossing) == 0, f"{case} complete six-second diagnostic window")
        if case == "D5":
            check(len(raw["triggers"]) == 1, "D5 sole approved disturbance")
            trigger = raw["triggers"][0]
            check(trigger["time"] == 1 and close(trigger["after"][5]-trigger["before"][5],.04) and close(wrap(trigger["after"][3]-trigger["before"][3]),-.02), "D5 exact physical perturbation and five post-event seconds")
            at_event = next(s for s in states if close(s["time"],1,1e-12))
            check(all(close(at_event[k],trigger["after"][i]) for i,k in enumerate(NAMES)), "D5 physical row matches retained perturbation after state")

        # Original accepted packet node 4; interpolate only recorded state rows.
        values = {k: [r[k] for r in states] for k in NAMES}
        values["e_psi"] = unwrap(values["e_psi"])
        statuses = {h["plan_id"]:("accepted" if h["accepted"] else "rejected") for h in raw["handoffs"]}
        if raw["startup_packet_accepted"]: statuses[0] = "accepted"
        errors, excluded, bins = [], [], [0]*8
        for p in raw["packets"]:
            status = statuses.get(p["plan_id"], "pending")
            target = p["timestamps"][4]
            if status != "accepted": reason = status + "_packet"
            elif target > times[-1]: reason = "post_termination_or_unrecorded_target"
            else: reason = None
            if reason:
                excluded.append(dict(plan_id=p["plan_id"],packet_status=status,reason=reason,target_time=target)); continue
            check(close(p["timestamps"][0],p["intended_handoff_time"],1e-9) and close(target-p["timestamps"][0],.4,1e-9), f"{case} original fourth-node identity")
            actual = {k:linear(times,values[k],target) for k in NAMES}
            error = {k:actual[k]-p["states"][4][i] for i,k in enumerate(NAMES)}
            error["e_psi"] = wrap(error["e_psi"])
            error.update(plan_id=p["plan_id"], time=target, actual_s_abs=actual["s_abs"], nominal_origin_time=p["timestamps"][0])
            errors.append(error); bins[min(7,int((actual["s_abs"]%length)/length*8))] += 1
        error_difference = max(abs(row[k]-expected[k]) for row,expected in zip(errors,prediction["individual_six_channel_errors"]) for k in (*NAMES,"time","actual_s_abs","nominal_origin_time"))
        check(len(errors) == prediction["eligible_fourth_step_count"] and error_difference < 1e-11, f"{case} every independently reconstructed six-channel error")
        check(excluded == prediction["excluded_predictions"] and bins == prediction["coverage"]["eligible_counts_by_bin"], f"{case} complete original censoring and native spatial coverage")
        channel_rms = {k:math.sqrt(sum(e[k]**2 for e in errors)/len(errors)) for k in NAMES}
        check(all(close(channel_rms[k], prediction["rms_by_channel"][k]) for k in NAMES), f"{case} independent six-channel RMS")
        rms = tracking(states,raw["end_time"],enriched_reference if case == "E5" else reference)
        check(all(close(a,b) for a,b in zip(rms,summary["rms_ey_epsi_vx"])), f"{case} independent time-weighted selected-reference tracking RMS")
        iterations = sum(j["iterations"] for j in journal)/len(journal)
        check(close(iterations,summary["iterations_mean"]), f"{case} all-attempt iteration mean with startup and pending work")
        results[case] = dict(full_laps=len(crossing), crossing_times_s=crossing, end_time_s=raw["end_time"], recorded_state_count=len(states), checkpoint_records=count, accepted_packets=sum(statuses.get(p["plan_id"])=="accepted" for p in raw["packets"]), eligible_node4_count=len(errors), exclusions=excluded, coverage=bins, rms_ey_epsi_vx=rms, six_channel_prediction_rms=channel_rms, mean_iterations=iterations, preparation_count=len(journal), pending_ids=[j["plan_id"] for j in journal if j.get("completed") is False], min_clearance_m=min(.55-abs(s["e_y"]) for s in states), min_front_load_N=min(t["fzf"] for t in telemetry), min_rear_load_N=min(t["fzr"] for t in telemetry), min_frenet_denominator=min(t["frenet_denominator"] for t in telemetry), front_peak_utilization=max(t["front_combined_utilization"] for t in telemetry), rear_peak_utilization=max(t["rear_combined_utilization"] for t in telemetry), max_slack_m=max(j["max_slack"] for j in journal), max_primal_violation=max(j["primal_infeasibility"] for j in journal), min_reserve_s=min(r["reserve"] for r in raw["reserves"]), max_steering_rate_radps=steering_rate, max_prediction_error_reconstruction_difference=error_difference, actual_preparation_mean_s=sum(j["planner_total_time"] for j in journal)/len(journal), actual_prep_over60ms=sum(j["planner_total_time"]>.06 for j in journal), tracker_over10ms=sum(c["total_time"]>.01 for c in raw["controls"]), original_worker_returncode=supervisor["returncode"])
        results[case]["max_force_balance_residual_N"] = force_residual
        results[case]["max_front_rotation_residual_N"] = front_rotation_residual
        results[case]["max_body_acceleration_residual_mps2"] = acceleration_residual
        retained[case] = dict(states=states, times=times, endpoint=endpoint, end=raw["end_time"])

    def metric(d):
        return dict(lateral_rms=d["rms_ey_epsi_vx"][0],prediction_rms=d["six_channel_prediction_rms"]["e_y"],iterations_mean=d["mean_iterations"])
    base = metric(results["G5"])
    adoption, frequency = {}, {}
    for key in base:
        adoption[key] = (base[key]-metric(results["E5"])[key])/base[key]
        frequency[key] = (base[key]-metric(results["G10"])[key])/base[key]
        check(close(adoption[key],analysis["adoption"]["relative_changes"][key]["improvement"]), f"independent enrichment comparison {key}")
        check(close(frequency[key],analysis["frequency_comparison"][key]["improvement"]), f"independent rate comparison {key}")
    check(any(v >= .1 for v in adoption.values()) and all(v >= -.1 for v in adoption.values()) and all(results[c]["full_laps"] == 1 and all(results[c]["coverage"]) for c in ("G5","E5")), "matched full-population conservative adoption PASS")
    robustness = {}
    g = retained["G5"]
    for case in ("D5", "M5"):
        c = retained[case]
        differences = {k:[] for k in NAMES}
        terminal = {}
        for k in NAMES:
            bv = [r[k] for r in g["states"]]
            for row in c["states"]:
                d = row[k] - linear(g["times"],bv,row["time"])
                differences[k].append(wrap(d) if k == "e_psi" else d)
            d = c["endpoint"][k]-linear(g["times"],bv,c["end"])
            terminal[k] = wrap(d) if k == "e_psi" else d
        peaks = {k:max(abs(v) for v in values) for k,values in differences.items()}
        rms = {k:math.sqrt(sum(v*v for v in values)/len(values)) for k,values in differences.items()}
        expected = analysis["robustness"][case]
        check(all(close(peaks[k],expected["maximum_abs_difference_by_channel"][k]) and close(rms[k],expected["rms_difference_by_channel"][k]) and close(terminal[k],expected["terminal_difference_by_channel"][k]) for k in NAMES), f"{case} independently reconstructed all six diagnostic differences")
        prefix = tracking([r for r in g["states"] if r["time"] < c["end"]], c["end"], reference)
        check(all(close(a,b) for a,b in zip(prefix,expected["baseline_prefix_tracking_rms"])), f"{case} matching retained G5-prefix tracking")
        robustness[case] = dict(maximum_abs_difference=peaks, rms_difference=rms, terminal_difference=terminal, baseline_prefix_tracking_rms=prefix, recovery_time_s=None, recovery_disposition=expected["recovery_disposition"])
    return dict(reviewed_revision=REV, executable_revision=EXE, original_G5_executable=GEXE, disposition="PASS", checked_at_utc=datetime.now(timezone.utc).isoformat(), execution="NONE; standard library retained-data and source-identity audit only", sources_verified=len(bindings), legacy_frozen_source_count=len(frozen_files), explicit_changed_frozen_paths=legacy_changed, protected_members_verified=len(original["frozen"]), historical_archives_verified=len(original["archives"]), archives=archive_info, cases=results, enrichment_relative_improvements=adoption, frequency_relative_improvements=frequency, robustness=robustness, conservative_cache_sha256=sha(report["cache"]["path"]), conservative_cache_payload_sha256=cache["sha256"], cache_defect_ratio=cache["defect_ratio"], checks_passed=len(checks))


if __name__ == "__main__":
    try:
        result = audit()
    except Exception as error:
        (OUT / "audit_failed.json").write_text(json.dumps(dict(error_type=type(error).__name__, error=str(error), prior_checks=len(checks)),indent=2)+"\n")
        raise
    (OUT / "audit.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("cases","robustness")}, indent=2))
