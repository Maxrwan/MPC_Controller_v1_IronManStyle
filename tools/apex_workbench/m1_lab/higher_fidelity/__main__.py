"""Headless, controller-inactive Workbench entry point for SlipX."""

import argparse
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess

from .cases import CAMPAIGN, CASES
from .plant import EVENT_NS, MODE_A, MODE_B, PlantFailure, SlipXPlant

HERE = Path(__file__).resolve().parent
UPSTREAM_REVISION = "468490f5cf46386ad9fce463336deedd559b6912"


def _write(stream, event, **data):
    stream.write(json.dumps(dict(event=event, **data), allow_nan=False, separators=(",", ":")) + "\n")
    stream.flush()


def run_trace(path, mode, name, max_step_ns):
    case = CASES[name]
    if not 0 < case.end_ns <= 2_000_000_000:
        raise ValueError("Trace exceeds the HF-W1 duration budget")
    track = case.track()
    plant = SlipXPlant(track, mode, max_step_ns=max_step_ns)
    initial = plant.reset(case.state(track), steer=case.steer)
    hashes = {
        key: sha256((plant.reference_path / key).read_bytes()).hexdigest()
        for key in ("car.yaml", "limits.yaml", "dynamics.yaml", "provenance.yaml", "sensors.yaml",
                    "tyres/sponge_carpet.yaml")
    }
    expected_hashes = dict(
        (name.removeprefix("examples/cars/reference_1_10/"), digest)
        for digest, name in (line.split() for line in
                             (HERE / "upstream/reference.sha256").read_text().splitlines())
    )
    if hashes != expected_hashes:
        raise ValueError("Installed reference vehicle identity differs")
    with path.open("xb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as archive:
        with io.TextIOWrapper(archive, encoding="utf-8") as stream:
            _write(stream, "initial", scenario=name, mode=mode, state=initial, steer_rad=case.steer,
                   max_step_ns=max_step_ns, event_ceiling_ns=EVENT_NS, end_ns=case.end_ns,
                   commands=case.commands, track_length=track.length, upstream=UPSTREAM_REVISION,
                   reference_sha256=hashes, patch_sha256=sha256((HERE / "upstream/apex-l2.patch").read_bytes()).hexdigest())
            status = "ok"
            for i, (t, delta, acceleration) in enumerate(case.commands):
                command = (delta, acceleration)
                _write(stream, "scripted_command_hold", t_ns=t, command=command)
                next_command = case.commands[i + 1][0] if i + 1 < len(case.commands) else case.end_ns
                while plant.time_ns < next_command:
                    duration = min(EVENT_NS - plant.time_ns % EVENT_NS, next_command - plant.time_ns)
                    try:
                        event = plant.advance(command, duration)
                    except PlantFailure as error:
                        status = error.reason
                        _write(stream, "rejected_interval", t_ns=plant.time_ns, duration_ns=duration,
                               command=command, requested_body_force_n=plant.parameters.mass * acceleration,
                               status=status, trial_substeps=error.trials, last_committed_truth=plant.truth)
                        break
                    _write(stream, "plant_interval", **event)
                if status != "ok":
                    break
            _write(stream, "final", status=status, time_ns=plant.time_ns, truth=plant.truth)
    return status


def _campaign(output):
    if len(CAMPAIGN) > 20:
        raise ValueError("Campaign exceeds the authorized trace budget")
    output.mkdir()
    ledger = output / "ledger.jsonl"
    with ledger.open("x") as stream:
        _write(stream, "campaign", revision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=HERE, text=True).strip(), trace_limit=20)
        for identity, mode, case, step in CAMPAIGN:
            _write(stream, "consumed", trace=identity, mode=mode, scenario=case, max_step_ns=step)
            try:
                status = run_trace(output / f"{identity}.jsonl.gz", mode, case, step)
            except Exception as error:
                _write(stream, "execution_error", trace=identity, error=str(error))
                raise
            expected = CASES[case].expected
            _write(stream, "outcome", trace=identity, status=status, expected=expected)
            if status != expected:
                return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="operation", required=True)
    run = subcommands.add_parser("run", help="Run one open-loop reference fixture")
    run.add_argument("scenario", choices=CASES)
    run.add_argument("--mode", choices=("A", "B"), required=True)
    run.add_argument("--output", type=Path, required=True)
    run.add_argument("--half-step", action="store_true")
    matrix = subcommands.add_parser("campaign", help="Run the HF-W1 prospective matrix once in a new directory")
    matrix.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.operation == "campaign":
        return _campaign(args.output)
    mode = MODE_A if args.mode == "A" else MODE_B
    if mode == MODE_B and CASES[args.scenario].expected == "force_unavailable":
        parser.error("The force-unavailable fixture is specific to mode A")
    if mode == MODE_A and args.scenario == "straight_stock_limit":
        parser.error("The stock torque-limit fixture is specific to mode B")
    status = run_trace(args.output, mode, args.scenario, 500_000 if args.half_step else 1_000_000)
    print(status)
    return int(status != CASES[args.scenario].expected)


if __name__ == "__main__":
    raise SystemExit(main())
