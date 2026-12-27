"""Offline scientific disposition of the retained Stage 1 time-limited smoke."""

from collections import Counter
from dataclasses import asdict
import gzip
from hashlib import sha256
import json
from math import hypot, isclose
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from apex.control.m1 import profile
from apex.coordinates.angles import wrap_angle
from ..plant import FORCE_TOL_N, MODE_A, NS
from ..w2.reference import digest
from ..w3.runner import LAB, ROOT, starting_state
from .evidence import inspect

EXECUTION_REVISION = "100f523b1bd10e21ab89d7f1787368eba8ce61b2"
SOURCE_HASHES = {
    "ledger.jsonl": "907ced618beee37ae74b082a9ddfe571bb38a89a5cc49d35be2bb7afc0f0fa43",
    "1-open-smoke.jsonl.gz": "1c39197a7630e3642324ad8ed1f17ba04fb65e9e8423a2fc546b2cb8bef09612",
    "1-open-smoke.stderr": "599e993fe0e505889b4c827a890123195257313fe499d4cd8a93889452d39a24",
    "qualification.json": "c6ab12b489c6f468481ec457dd3c662720f9ecf1df15d3264cb604c2157cbdc3",
}
SERIALIZATION_ERROR = "Object of type bool is not JSON serializable"
ENDPOINT_FIELD = "endpoint_reached"


def require(condition, reason):
    if not condition:
        raise ValueError(f"Stage 1 retrospective check failed: {reason}")


def verify_sources(original, stage):
    require(all(digest(original / name) == expected for name, expected in SOURCE_HASHES.items()),
            "retained artifact identity differs")
    ledger = [json.loads(line) for line in (original / "ledger.jsonl").read_text().splitlines()]
    qualification = json.loads((original / "qualification.json").read_text())
    require([row["event"] for row in ledger] == ["campaign", "reserved", "worker_exit", "outcome", "stop"],
            "retained attempt chronology differs")
    header, reservation, exit_record, outcome, stop = ledger
    binding = header["binding"]
    require(binding == qualification["binding"] and qualification["passed"] is True
            and binding["revision"] == EXECUTION_REVISION
            and binding["stages"][0] == asdict(stage)
            and stage.id == "1-open-smoke" and stage.progress_m is None and not stage.lap,
            "original Stage 1 binding is absent or is not the time-limited smoke")
    require(all(row["stage"] == stage.id for row in ledger[1:])
            and json.loads(reservation["claim"])["stage"] == asdict(stage)
            and json.loads(reservation["claim"])["revision"] == EXECUTION_REVISION
            and 0 < exit_record["worker_wall_s"] == exit_record["aggregate_worker_wall_s"] <= reservation["wall_limit_s"]
            == stage.wall_s and stop["aggregate_worker_wall_s"] == exit_record["worker_wall_s"]
            and exit_record["exit"] == 1 and outcome["passed"] is False
            and outcome["result"]["summary"] is None
            and outcome["result"]["failures"] == ["run_failed", "no completed worker summary"]
            and outcome["journal"] == "1-open-smoke.jsonl.gz" and stop["reason"] == "stage_gate",
            "retained verdict, bounds, or consumed reservation differs")
    runner_path = str((LAB / "higher_fidelity" / "wfinal" / "runner.py").relative_to(ROOT))
    runner = subprocess.check_output(["git", "show", f"{EXECUTION_REVISION}:{runner_path}"], cwd=ROOT)
    require(sha256(runner).hexdigest() == binding["sources"]["runner.py"]
            and b"endpoint_reached=x[4] >= finish_progress," in runner
            and digest(LAB / "worker.py") == binding["worker"],
            "executed terminal writer differs from the pinned source")
    stderr = (original / "1-open-smoke.stderr").read_text()
    require("worker.py (HF-FINAL composition)\", line 429, in run" in stderr
            and "worker.py (HF-FINAL composition)\", line 87, in record" in stderr
            and stderr.rstrip().endswith("TypeError: " + SERIALIZATION_ERROR),
            "worker did not fail solely in terminal summary JSON encoding")
    return binding, outcome, qualification["checks"], exit_record


def event_records(rows):
    events = {}
    for row in rows:
        events.setdefault(row["event"], []).append(row)
    return events


def indexed(events, event, key):
    records = events[event]
    result = {row[key]: row for row in records}
    require(len(result) == len(records), f"duplicate {event} identifiers")
    return result


def verify_physical_trace(events, reference, stage, binding, checks):
    states = events["state"]
    clock = [row["t"] for row in states]
    edges = list(zip(clock, clock[1:]))
    intervals = events["slipx_interval"]
    projection = np.array([row["x"] for row in states])
    initial, = events["initial"]
    plant, = events["slipx_initial"]
    require(clock[0] == 0 and clock[-1] == stage.duration_s * NS
            and all(left < right for left, right in edges)
            and [(row["start_ns"], row["end_ns"]) for row in intervals] == edges
            and all(row["truth"] == state["x"] and row["command"] == state["u"]
                    for row, state in zip(intervals, states[1:], strict=True)),
            "retained intervals must cover each native state all the way to the 3 s endpoint")
    require(initial["experiment_plant_id"] == stage.plant and initial["campaign_stage"] == stage.id
            and initial["state"] == plant["state"] == states[0]["x"] == checks["initial"]
            and np.array_equal(starting_state(reference), projection[0])
            and initial["native"] == [0., 0.]
            and initial["graph_sha256"] == binding["graph"] == profile.GRAPH
            and initial["planning_sha256"] == binding["reference"]
            and initial["track_sha256"] == binding["track"] == profile.TRACK_HASH
            and plant["parameters"] == checks["configurations"][stage.plant]["quantities"],
            "initial state, reference, graph, or qualified C2-OPEN parameters differ")
    require(np.isfinite(projection).all() and np.all(np.diff(projection[:, 4]) >= 0)
            and projection[-1, 4] < reference.length, "canonical motion is outside time-limited smoke support")
    efforts = [(row["native"], row["stage"]) for row in events["slipx_latch_preflight"]]
    for row, right in zip(intervals, states[1:], strict=True):
        stages = [step for substep in row["substeps"] for step in substep["stages"]]
        efforts.extend((row["command"], step) for step in stages)
        require(row["mode"] == MODE_A and len(stages) > 0
                and stages[-1]["motion"] == right["x"][:3],
                "Mode A plant endpoint differs from retained state")
    mass = plant["parameters"]["mass_kg"]
    for command, step in efforts:
        require(step["status"] == "ok" and step["force_evaluated"] is True and step["steer"] == command[0]
                and abs(step["body_fx"] - mass * command[1]) <= FORCE_TOL_N
                and all(fz > 0 and speed > 0
                        for fz, speed in zip(step["fz"], step["vx_wheel"], strict=True)),
                "force realization or valid tire contact missing")
        require(all(isclose(hypot(fx / xmax, fy / ymax), grip, rel_tol=0, abs_tol=1e-12)
                    and grip <= 1 + 1e-9
                    for fx, fy, xmax, ymax, grip in zip(step["fx"], step["fy"], step["fx_max"],
                                                       step["fy_max"], step["utilization"], strict=True)),
                "combined force exceeds a recorded tire budget")
    return states, len(efforts)


def verify_authority(events, terminal_ns):
    prepared = indexed(events, "prepared", "plan")
    requests = indexed(events, "release", "plan")
    optimizers = indexed(events, "optimizer_inspection", "plan")
    completions = indexed(events, "completion", "plan")
    committed = indexed(events, "commitment", "plan")
    activated = indexed(events, "activation", "plan")
    stitches = indexed(events, "stitch_check", "plan")
    proposals = indexed(events, "proposal", "t")
    selected = indexed(events, "selection", "t")
    receipts = {row["receipt"]["proposal_id"]: row for row in events["application"]}
    cancellations = indexed(events, "stitch_lease_cancellation", "proposal")
    require(requests.keys() == prepared.keys() == optimizers.keys()
            and completions.keys() == committed.keys() == activated.keys() == stitches.keys()
            and proposals.keys() == selected.keys() == (receipts.keys() | cancellations.keys())
            and not (receipts.keys() & cancellations.keys())
            and len(receipts) == len(events["application"]),
            "plan, lease, or native application evidence is incomplete")
    for plan, request in requests.items():
        available, stitch = request["availability_ns"], request["stitch"]
        preparation, observation = prepared[plan], optimizers[plan]
        require(request["t"] < available < stitch
                and available == request["t"] + request["availability_delay_ns"]
                and observation["observation"]["success"] is True
                and not observation["preparation_disposition"]
                and len(preparation["states"]) == profile.HORIZON + 1
                and len(preparation["controls"]) == profile.HORIZON
                and preparation["wall_s"] == observation["preparation_wall_s"],
                "optimizer or prepared packet admission differs")
        if available < terminal_ns:
            require(completions[plan]["t"] == committed[plan]["t"] == available
                    and not completions[plan]["reason"]
                    and activated[plan]["t"] == stitches[plan]["t"] == stitch
                    and stitches[plan]["accepted"] is True
                    and stitches[plan]["bounds"] == list(profile.CONTINUITY),
                    "commitment or activation chronology is invalid")
        else:
            require(plan not in completions, "pending preparation completed outside the smoke")
    session_ids = set()
    for application_id, row in enumerate(events["application"], 1):
        receipt = row["receipt"]
        proposal = proposals[receipt["proposal_id"]]
        session_ids.add(receipt["session"])
        require(receipt["schema"] == "apex.control/2" and receipt["application_id"] == application_id
                and receipt["endpoint_id"] == "exact-native" and selected[proposal["t"]]["plan"] == proposal["plan"]
                and row["t"] < proposal["lease"], "native application falls outside its selected lease")
    require(len(session_ids) == 1 and all(session_ids), "exact-native receipts span different sessions")
    for stamp, row in cancellations.items():
        require(row["t"] >= row["cut"] == proposals[stamp]["lease"]
                and any(request["stitch"] == row["cut"] for request in requests.values()),
                "unexpected exact-native lease cancellation")
    return requests, activated


def reconstruct_summary(events, states, requests, activated, reference):
    integral = np.zeros(3)
    reserves = []
    live = iter(activated.items())
    upcoming = next(live, None)
    horizon = None
    for left, right in zip(states, states[1:]):
        t, x = left["t"], left["x"]
        if upcoming is not None and upcoming[1]["t"] == t:
            horizon = t / NS + profile.HORIZON * profile.NODE_PERIOD
            upcoming = next(live, None)
        if horizon is not None:
            reserves.append(horizon - t / NS)
        target = reference.sample(x[4])
        error = np.array([x[5] - target["e_y_ref_m"], wrap_angle(x[3] - target["e_psi_ref_rad"]),
                          x[0] - target["v_ref_mps"]])
        integral += (right["t"] - t) / NS * error**2
    require(upcoming is None and reserves and min(reserves) > 0
            and horizon > states[-1]["t"] / NS,
            "active trajectory authority does not cover the native timer boundary")
    for proposal in events["proposal"]:
        check = (activated[proposal["plan"]]["t"] / NS + profile.HORIZON * profile.NODE_PERIOD
                 - proposal["t"] / NS)
        require(isclose(proposal["reserve_s"], check, rel_tol=0, abs_tol=1e-10),
                "recorded prediction reserve differs from the active packet horizon")
    terminal = states[-1]
    elapsed = terminal["t"] / NS
    duration = sum(row["wall_s"] for row in events["prepared"])
    counts = Counter({name: len(records) for name, records in events.items()})
    return dict(
        simulated_s=elapsed,
        lap_s=None,
        endpoint_reached=False,
        stop_reason="Configured time reached",
        rms_tracking=np.sqrt(integral / elapsed).tolist(),
        progress_m=terminal["x"][4],
        activations=counts["activation"],
        releases=counts["release"],
        applications=counts["application"],
        stitch_lease_cancellations=counts["stitch_lease_cancellation"],
        min_clearance_m=min(row["clearance"] for row in states),
        max_utilization=max(row["utilization"] for row in states),
        min_reserve_s=min(reserves),
        summed_preparation_wall_s=duration,
        pending_at_finish=any(row["availability_ns"] >= terminal["t"] for row in requests.values()),
        quality_limits=[31.811606446352375, 0.048165573037023145, 0.1003029532918043, 0.4152726422529295],
    )


def audit(original: Path, reference, stage):
    """Reconstruct a separate summary and apply the original gates offline."""
    original = Path(original)
    binding, outcome, checks, exit_record = verify_sources(original, stage)
    raw = gzip.decompress((original / outcome["journal"]).read_bytes())
    require(sha256(raw).hexdigest() == outcome["uncompressed_sha256"], "raw journal digest differs")
    lines = raw.splitlines(keepends=True)
    require(json.loads(lines[-1]) == {"event": "run_failed", "reason": SERIALIZATION_ERROR},
            "unexpected final journal record")
    rows = [json.loads(line) for line in lines[:-1]]
    events = event_records(rows)
    require(rows[-1]["event"] == "state" and not ({"summary", "finish", "authority_stop", "run_failed",
                                                  "slipx_interval_rejected"} & events.keys()),
            "physical run has an earlier failure or an unexpected spatial finish")
    states, force_stages = verify_physical_trace(events, reference, stage, binding, checks)
    requests, activated = verify_authority(events, states[-1]["t"])
    summary = reconstruct_summary(events, states, requests, activated, reference)

    # Recover the original scalar in a separate fixture. The actual archived
    # failure row remains present and the evidence writer stays strict.
    broken = summary | {ENDPOINT_FIELD: np.asarray(states[-1]["x"])[4] >= reference.length}
    try:
        json.dumps(broken, allow_nan=False)
    except TypeError as error:
        require(str(error) == SERIALIZATION_ERROR, "separate failure reproduction differs")
    else:
        raise ValueError("Stage 1 historical serialization failure did not reproduce")

    encoded = json.dumps(dict(event="summary", **summary), allow_nan=False).encode() + b"\n"
    with TemporaryDirectory(prefix="hf-final-stage1-readback-") as temp:
        replay = Path(temp) / "synthetic-inspection-input.jsonl"
        with replay.open("wb") as stream:
            stream.writelines(lines[:-1])
            stream.write(encoded)
        readback = inspect(replay, reference, stage)

    return dict(
        artifact_kind="retrospective_scientific_disposition",
        scientific_pass=readback["passed"],
        original_execution_revision=EXECUTION_REVISION,
        original_ledger_sha256=SOURCE_HASHES["ledger.jsonl"],
        original_raw_sha256=SOURCE_HASHES[outcome["journal"]],
        original_uncompressed_sha256=outcome["uncompressed_sha256"],
        original_qualification_sha256=SOURCE_HASHES["qualification.json"],
        original_stderr_sha256=SOURCE_HASHES["1-open-smoke.stderr"],
        original_stage_passed=outcome["passed"],
        original_worker_exit=exit_record["exit"],
        consumed_worker_wall_s=exit_record["worker_wall_s"],
        completion_kind="time_limited_smoke",
        spatial_finish_required=False,
        serialization_defect_reproduced=True,
        force_stages_checked_including_preflight=force_stages,
        summary=summary,
        original_scientific_gate_readback=readback,
    )
