"""Execute the prospectively bounded HF-FINAL campaign on a reviewed revision."""

import argparse
from dataclasses import asdict, dataclass
import fcntl
import gzip
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import monotonic

import numpy as np
import slipx
from slipx import _slipx as native_slipx
from threadpoolctl import threadpool_limits

from apex.control.m1 import profile
from apex.coordinates.angles import wrap_angle
from tools.apex_workbench.m1_lab.sandbox import RESULTS, THREAD_ENV
from ..w2.reference import digest
from ..w3 import runner as w3
from .plant import make_plant

BASE = "f83f96fcc667e6ca4dccfd45bef342b12a44f5b9"
AGGREGATE_WALL_S = 3000
CONTINUATION_BASE = "e3975433bff10b26f75e50d9e03feff2c1a0aecd"
ORIGINAL_EXECUTION = "100f523b1bd10e21ab89d7f1787368eba8ce61b2"
CONTINUATION_WALL_S = 2971.220
ORIGINAL = w3.ROOT / "docs/workbench_m1_lab/hf_final_evidence"
RETROSPECTIVE = w3.ROOT / "docs/workbench_m1_lab/hf_final_stage1_retrospective.json"
SECTION_END_M = 41.1
PROTOCOL = w3.ROOT / "docs/workbench_m1_lab/HF_FINAL_PROTOCOL.md"
CLAIM_ENV = "APEX_HF_FINAL_CLAIM"


@dataclass(frozen=True)
class Stage:
    id: str
    plant: str
    duration_s: int
    wall_s: int
    progress_m: float | None = None
    lap: bool = False


def stages(reference):
    return (
        Stage("1-open-smoke", "C2-OPEN", 3, 225),
        Stage("2-final-smoke", "C2-FINAL", 3, 225),
        Stage("3-final-section", "C2-FINAL", 20, 600, SECTION_END_M),
        Stage("4-final-lap", "C2-FINAL", 90, 1200, reference.length, lap=True),
        Stage("5-v2-lap", "C1", 90, 1200, reference.length, lap=True),
    )


def sample_nominal(packet, seconds):
    if packet is None:
        return None
    try:
        return packet.sample(seconds)[0]
    except (ValueError, RuntimeError, ArithmeticError):
        # Authority performs its own sampling and validity checks.
        return None


def nominal_record(packet, seconds):
    state = sample_nominal(packet, seconds)
    return None if state is None else state.tolist()


def watch_stitches(session, record):
    """Read the authentic estimate and packet around the unchanged activation."""
    truth = {}
    original = session._activate

    def observed(now):
        if not session._queued or now < session._queued[0][0].stitch_ns:
            return original(now)
        request, packet = session._queued[0]
        estimate = session._io.feedback_at(now)
        state = truth.get("state") if truth.get("stamp_ns") == now else None
        result = original(now)
        nominal = sample_nominal(packet, session._seconds(now))

        def residual(value):
            if value is None or nominal is None:
                return None
            difference = np.asarray(value) - nominal
            difference[3] = wrap_angle(difference[3])
            return difference.tolist()

        record("stitch_check", t=now, plan=packet.plan_id,
               scheduled_stitch_ns=request.stitch_ns, estimate_t=None if estimate is None else estimate.stamp_ns,
               nominal_state=None if nominal is None else nominal.tolist(),
               actual_error=residual(state), estimate_error=residual(None if estimate is None else estimate.state),
               accepted=session._active is packet, reason=session._handoff,
               bounds=list(profile.CONTINUITY))
        return result

    session._activate = observed
    return truth


def quality(x, clearance, ref):
    sample = ref.sample(x[4])
    return (x[0] >= w3.MIN_QUALIFIED_SPEED and clearance >= 0.08
            and abs(x[5]-sample["e_y_ref_m"]) <= 0.25
            and abs(wrap_angle(x[3]-sample["e_psi_ref_rad"])) <= 0.35)


def driver(stage, reference):
    """Small, verified substitutions at the same HF-W3 Workbench seams."""
    file = w3.LAB / "worker.py"
    if digest(file) != w3.WORKER_HASH:
        raise ValueError("Frozen Workbench event driver differs")
    source = file.read_text()

    def seam(old, new, count=1):
        nonlocal source
        if source.count(old) != count:
            raise ValueError(f"Pinned HF-FINAL seam differs: {old}")
        source = source.replace(old, new)

    # HF-W3 composition and physical latching.
    seam("    plant = module.DynamicBicycleV2(p, ref.track, tire_physics=tire)",
         "    plant = experiment_plant(p, ref.track, tire, record)")
    seam('    x = np.array([4.0, 0.0, 4.0 * r["kappa_ref_1pm"], r["e_psi_ref_rad"], 0.0, r["e_y_ref_m"]])',
         "    x = starting_state(ref)\n    plant.reset(x)")
    seam("                u, latch_t = native, t",
         "                plant.latch(native, t)\n                u, latch_t = native, t")
    seam("        planning_sha256=profile.REFERENCE_HASH,", "        planning_sha256=reference_hash,")
    seam('        effective_vehicles=effective_identity(treatment["physics"]),',
         '        effective_vehicles=effective_identity(treatment["physics"]),\n'
         '        experiment_plant_id=experiment_kind, campaign_stage=stage_id,')
    # Diagnostic readback observes the session and leaves the packet, estimate and authority unchanged.
    seam('    treatment = settings(configuration)',
         '    truth_sample = watch_stitches(session, record)\n    treatment = settings(configuration)')
    seam('        if pending and pending[0] == t:',
         '        truth_sample.update(stamp_ns=t, state=x)\n        if pending and pending[0] == t:')
    seam('            grip=dict(front=d.front_combined_utilization,',
         '            active_plan=None if active is None else active.plan_id,\n'
         '            active_nominal=nominal_record(active, now),\n'
         '            grip=dict(front=d.front_combined_utilization,')
    # Enforce the declared quality envelope online after retaining each state.
    seam('        require(clearance > 0 and utilization <= 1 + 1e-9, "PHYSICAL_GATE")',
         '        require(clearance > 0 and utilization <= 1 + 1e-9, "PHYSICAL_GATE")\n'
         '        require(x[0] >= minimum_speed, "QUALIFIED_SPEED_FLOOR")\n'
         '        require(campaign_quality(x, clearance, ref), "TRACKING_QUALITY_GATE")')
    seam('            require(result.packet is not None, f"PREPARATION: {result.reason}")',
         '            require(result.packet is not None, f"PREPARATION: {result.reason}")\n'
         '            require((observation or {}).get("success") is True, "OPTIMIZER_ADMISSION_READBACK")')
    # End a section at its predeclared progress using the original crossing convention.
    seam("ref.length", "finish_progress", count=6)
    seam('                pending_application=bool(app),',
         '                pending_application=bool(app), target_progress_m=finish_progress,\n'
         '                endpoint_native=list(u),')
    seam('            break\n        integrated += dt * e**2',
         '            require(campaign_quality(after, clearance, ref), "TERMINAL_TRACKING_QUALITY_GATE")\n'
         '            break\n        integrated += dt * e**2')
    seam('        record("state", t=t, x=x.tolist(), u=u, clearance=min(g.left_width-x[5], g.right_width+x[5]),\n'
         '               utilization=max(d.front_combined_utilization, d.rear_combined_utilization))',
         '        final_clearance = min(g.left_width-x[5], g.right_width+x[5])\n'
         '        final_grip = max(d.front_combined_utilization, d.rear_combined_utilization)\n'
         '        record("state", t=t, x=x.tolist(), u=u, clearance=final_clearance, utilization=final_grip,\n'
         '               active_plan=None if active is None else active.plan_id,\n'
         '               active_nominal=nominal_record(active, t / NS))\n'
         '        require(final_grip <= 1 + 1e-9 and campaign_quality(x, final_clearance, ref),\n'
         '                "TERMINAL_TRACKING_QUALITY_GATE")\n'
         '        min_clearance = min(min_clearance, final_clearance)\n'
         '        peak_utilization = max(peak_utilization, final_grip)')
    seam('        lap_s=t / NS if x[4] >= finish_progress else None,',
         '        lap_s=t / NS if stage_lap and x[4] >= finish_progress else None,\n'
         '        endpoint_reached=bool(x[4] >= finish_progress),')
    seam('        min_reserve_s=min_reserve,',
         '        min_reserve_s=None if activations == 0 else min_reserve,')
    seam('        stop_reason="Lap crossed" if x[4] >= finish_progress else "Configured time reached",',
         '        stop_reason=endpoint_label if x[4] >= finish_progress else "Configured time reached",')
    namespace = dict(__name__="isolated_hf_final_driver", __file__=str(file))
    exec(compile(source, str(file) + " (HF-FINAL composition)", "exec"), namespace)
    namespace.update(
        session_for=w3.session_with_reference, starting_state=w3.starting_state,
        minimum_speed=w3.MIN_QUALIFIED_SPEED, campaign_quality=quality, watch_stitches=watch_stitches, nominal_record=nominal_record,
        reference_hash=digest(w3.REFERENCE / "planning_reference.csv"),
        stage_id=stage.id, experiment_kind=stage.plant, stage_lap=stage.lap,
        finish_progress=reference.length if stage.progress_m is None else stage.progress_m,
        endpoint_label="Lap crossed" if stage.lap else "Section endpoint crossed",
        experiment_plant=lambda p, track, tire, record: (
            w3.Bicycle(p, track, tire, record) if stage.plant == "C1"
            else make_plant(stage.plant, p, track, record)
        ),
    )
    return namespace


def git(*args):
    return subprocess.check_output(["git", *args], cwd=w3.ROOT, text=True).strip()


def binding(reference):
    package = Path(__file__).resolve().parent
    return dict(revision=git("rev-parse", "HEAD"), accepted_base=BASE, graph=profile.GRAPH,
                reference=digest(w3.REFERENCE / "planning_reference.csv"), track=profile.TRACK_HASH,
                protocol=digest(PROTOCOL), worker=w3.WORKER_HASH,
                slipx_version=slipx.__version__, slipx_binary=digest(Path(native_slipx.__file__)),
                sources={p.name: digest(p) for p in sorted(package.glob("*.py"))},
                stages=[asdict(stage) for stage in stages(reference)],
                aggregate_worker_wall_s=AGGREGATE_WALL_S)


def clean_binding(reference):
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Tracked source must match the reviewed revision")
    subprocess.run(["git", "merge-base", "--is-ancestor", BASE, "HEAD"], check=True, cwd=w3.ROOT)
    return binding(reference)


def certify():
    from .qualify import qualify

    reference = w3.source_inputs()
    identity = clean_binding(reference)
    for stage in stages(reference):
        driver(stage, reference)
    with threadpool_limits(limits=1):
        checks = qualify()
    if checks.get("passed") is not True:
        raise ValueError("Focused preflight did not pass")
    return dict(passed=True, binding=identity, checks=checks)


def journal_row(stream, **fields):
    stream.write(json.dumps(fields, allow_nan=False) + "\n")
    stream.flush()
    os.fsync(stream.fileno())


def worker(stage_id, raw):
    reference = w3.source_inputs()
    stage = next(stage for stage in stages(reference) if stage.id == stage_id)
    raw = raw.resolve()
    lease = os.environ.pop(CLAIM_ENV, "")
    rows = (raw.parent / "ledger.jsonl").read_text().splitlines()
    last = json.loads(rows[-1])
    claim = json.loads(lease)
    if (last.get("event") != "reserved" or last.get("claim") != lease
            or claim["stage"] != asdict(stage) or claim["journal"] != str(raw)
            or claim["revision"] != git("rev-parse", "HEAD")):
        raise ValueError("Worker requires the exact campaign reservation")
    if stage == stages(reference)[0]:
        raise ValueError("Stage 1 is consumed")
    run_worker_journal(raw, driver(stage, reference), stage)


def run_worker_journal(raw, data, stage):
    """Finalize a new trace or retain the original worker exception."""
    with raw.open("x") as stream:
        try:
            return data["run"](stream, w3.LAB / "assets/independent_v2.py", stage.duration_s * 10**9,
                        lambda: None, [0], data["baseline"]())
        except Exception as exc:
            stream.write(json.dumps(dict(event="run_failed", reason=str(exc))) + "\n")
            raise


def archive(raw):
    """Compress only after the worker exits, retaining the original on transfer failure."""
    target = raw.with_suffix(".jsonl.gz")
    with raw.open("rb") as source, target.open("xb") as file:
        with gzip.GzipFile(fileobj=file, filename="", mode="wb", compresslevel=5, mtime=0) as compressed:
            shutil.copyfileobj(source, compressed)
    with gzip.open(target, "rb") as source:
        restored = sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            restored.update(chunk)
    with raw.open("rb") as source:
        original = file_digest(source, "sha256").hexdigest()
    if restored.hexdigest() != original:
        raise ValueError("Compressed journal differs from retained raw bytes")
    raw.unlink()
    return target, original


def continuation_admission(output, reference, reviewed_revision):
    """Verify the preserved reservation and reuse the exact physical qualification."""
    identity = clean_binding(reference)
    if identity["revision"] != reviewed_revision:
        raise ValueError("Exact independently reviewed continuation required")
    subprocess.run(["git", "merge-base", "--is-ancestor", CONTINUATION_BASE, "HEAD"],
                   check=True, cwd=w3.ROOT)
    certificate = json.loads((ORIGINAL / "qualification.json").read_text())
    qualified = certificate["binding"]
    immutable = set(qualified) - {"revision", "sources"}
    if (certificate["passed"] is not True or qualified["revision"] != ORIGINAL_EXECUTION
            or any(qualified[key] != identity[key] for key in immutable)
            or any(identity["sources"].get(key) != value for key, value in qualified["sources"].items()
                   if key != "runner.py")):
        raise ValueError("Original physical and controller qualification binding differs")
    original_ledger = ORIGINAL / "ledger.jsonl"
    ledger = [json.loads(line) for line in original_ledger.read_text().splitlines()]
    if ([row["event"] for row in ledger] != ["campaign", "reserved", "worker_exit", "outcome", "stop"]
            or ledger[0]["binding"] != qualified
            or any(row["stage"] != "1-open-smoke" for row in ledger[1:])
            or ledger[2]["exit"] != 1 or ledger[3]["passed"] is not False
            or ledger[4]["reason"] != "stage_gate"):
        raise ValueError("Original failed attempt ledger differs")
    original_slot = Path(json.loads(ledger[1]["claim"])["journal"]).parent.resolve()
    live_ledger = output / "ledger.jsonl"
    if (output != original_slot or live_ledger.samefile(original_ledger)
            or live_ledger.read_bytes() != original_ledger.read_bytes()):
        raise ValueError("Continuation requires the original live ledger with no new reservations")
    disposition = json.loads(RETROSPECTIVE.read_text())
    raw = ORIGINAL / ledger[3]["journal"]
    if (disposition["scientific_pass"] is not True or disposition["original_ledger_sha256"] != digest(original_ledger)
            or disposition["original_raw_sha256"] != digest(raw)
            or digest(output / raw.name) != disposition["original_raw_sha256"]
            or digest(output / "qualification.json") != digest(ORIGINAL / "qualification.json")):
        raise ValueError("Verified retrospective scientific acceptance required")
    return identity, ledger[2]["worker_wall_s"]


def campaign(output, reviewed_revision):
    from .evidence import inspect

    reference = w3.source_inputs()
    output = output.resolve(strict=True)
    identity, wall = continuation_admission(output, reference, reviewed_revision)
    consumed = wall
    env = os.environ | {variable: "1" for variable in THREAD_ENV}
    with (output / "ledger.jsonl").open("a") as records:
        journal_row(records, event="primary_retrospective_acceptance", stage="1-open-smoke",
                    scientific_pass=True, historical_worker_exit=1, historical_formal_pass=False,
                    original_execution=ORIGINAL_EXECUTION, retrospective_sha256=digest(RETROSPECTIVE),
                    aggregate_worker_wall_s=wall)
        journal_row(records, event="continuation", binding=identity, qualification_revision=ORIGINAL_EXECUTION,
                    remaining_attempts=4, remaining_worker_wall_s=CONTINUATION_WALL_S)
        for stage in stages(reference)[1:]:
            limit = min(stage.wall_s, AGGREGATE_WALL_S - wall, CONTINUATION_WALL_S - (wall - consumed))
            if limit <= 0:
                journal_row(records, event="stop", reason="aggregate_worker_wall_limit", aggregate_worker_wall_s=wall)
                return 2
            if shutil.disk_usage(output).free < 2**30:
                journal_row(records, event="stop", reason="insufficient_evidence_disk", aggregate_worker_wall_s=wall)
                return 2
            raw = output / (stage.id + ".jsonl")
            claim = json.dumps(dict(stage=asdict(stage), revision=reviewed_revision, journal=str(raw)))
            with raw.with_suffix(".stderr").open("x") as stderr:
                journal_row(records, event="reserved", stage=stage.id, wall_limit_s=limit, claim=claim)
                begin = monotonic()
                try:
                    child = subprocess.run([sys.executable, "-m", __spec__.name, "_worker", stage.id, str(raw)],
                                           stdout=stderr, stderr=stderr, timeout=limit, check=False,
                                           env=env | {CLAIM_ENV: claim})
                    code = child.returncode
                except subprocess.TimeoutExpired:
                    code = "worker_wall_timeout"
                elapsed = monotonic() - begin
            wall += elapsed
            journal_row(records, event="worker_exit", stage=stage.id, exit=code,
                        worker_wall_s=elapsed, aggregate_worker_wall_s=wall)
            result = dict(passed=False, failures=["journal missing"], summary=None, metrics={})
            archive_name = raw_hash = None
            if raw.is_file():
                try:
                    archive_path, raw_hash = archive(raw)
                    archive_name = archive_path.name
                    result = inspect(archive_path, reference, stage)
                except (ValueError, OSError, KeyError, ArithmeticError) as exc:
                    result = dict(passed=False, failures=[f"evidence_readback: {exc}"], summary=None, metrics={})
            passed = bool(code == 0 and result["passed"] and wall <= AGGREGATE_WALL_S
                          and wall - consumed <= CONTINUATION_WALL_S and elapsed <= limit)
            journal_row(records, event="outcome", stage=stage.id, passed=passed, journal=archive_name,
                        uncompressed_sha256=raw_hash, result=result)
            print(f"{stage.id}: {'PASS' if passed else 'STOP'} ({elapsed:.2f} worker s)", flush=True)
            if not passed:
                journal_row(records, event="stop", reason="stage_gate", stage=stage.id, aggregate_worker_wall_s=wall)
                return 2
        journal_row(records, event="complete", aggregate_worker_wall_s=wall)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    qual = sub.add_parser("qualify")
    qual.add_argument("output", type=Path)
    run = sub.add_parser("continue-campaign")
    run.add_argument("output", type=Path)
    run.add_argument("reviewed_revision")
    child = sub.add_parser("_worker")
    child.add_argument("stage")
    child.add_argument("journal", type=Path)
    args = parser.parse_args()
    if args.mode == "qualify":
        checks = certify()
        with args.output.open("x") as file:
            json.dump(checks, file, indent=2, allow_nan=False)
            file.write("\n")
        return 0
    if args.mode == "_worker":
        worker(args.stage, args.journal)
        return 0
    # Use the ordinary Workbench lease inode. No modifications to its state are needed here.
    lock_path = RESULTS / ".worker.lock"
    if not lock_path.exists():
        RESULTS.mkdir(parents=True, exist_ok=True)
        lock_path.touch(exist_ok=True)
    with lock_path.open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return campaign(args.output, args.reviewed_revision)


if __name__ == "__main__":
    raise SystemExit(main())
