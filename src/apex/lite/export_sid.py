"""Build a Workbench SID import using separately calibrated applied-input observations."""

import argparse
import csv
import json
from math import isfinite
from pathlib import Path

FRAME = "CG; body x forward, y left, yaw CCW; straight Frenet chart"
SEMANTICS = (
    "actual applied equivalent front-road-wheel angle and net tire body-x "
    "force divided by mass; right-continuous ZOH"
)
STATE = dict(vx="vx_mps", vy="vy_mps", r="r_radps", e_psi="e_psi_rad", s_abs="s_abs_m", e_y="e_y_m")
UNITS = dict(delta="rad", a_cmd="m/s^2", vx="m/s", vy="m/s", r="rad/s")


def export(events, measured, start, stop, name, role, calibration, source,
           initial_vy=None):
    """Merge original times and actual measured holds; acknowledgements are never substituted."""
    if not (0 < start < stop <= start + 10_000_000_000):
        raise ValueError("Workbench windows must span up to 10 seconds")
    if not all(isinstance(s, str) and s.strip() for s in (name, calibration, source)):
        raise ValueError("maneuver, source and calibration provenance are required")
    if role not in ("training", "validation"):
        raise ValueError("invalid Workbench dataset role")
    states = {}
    for event in events:
        if event["event"] != "state_estimate" or event.get("valid") is not True:
            continue
        stamp = event["stamp_ns"]
        if start <= stamp <= stop:
            if stamp in states:
                raise ValueError("duplicate estimator time")
            states[stamp] = event
    if start not in states:
        raise ValueError("a valid original estimator sample is required at the window start")
    init = {key: states[start][field] for key, field in STATE.items()}
    if states[start]["flags"] & 16:
        init["vy"] = initial_vy
        if initial_vy is not None:
            calibration += "; calibrated signed initial CG vy supplied independently at start"
    elif initial_vy is not None:
        raise ValueError("independent initial vy requires a kinematic Perception initial row")
    if any(v is None or not isfinite(v) for v in init.values()) or not 0.5 <= init["vx"] <= 6:
        raise ValueError("Workbench fitting requires a complete rolling initial state")
    if not 0 <= init["s_abs"] <= 900:
        raise ValueError("initial progress outside the Workbench straight-chart domain")

    inputs = {}
    previous = None
    for row in measured:
        stamp = int(row["timestamp"])
        item = (float(row["delta"]), float(row["a_cmd"]))
        if previous is not None and stamp <= previous or not all(map(isfinite, item)):
            raise ValueError("calibrated applied-input observations must be finite and ordered")
        previous = stamp
        if start <= stamp <= stop:
            inputs[stamp] = item
    if start not in inputs or stop not in inputs:
        raise ValueError("calibrated actual inputs are required at both window endpoints")
    stamps = sorted(states.keys() | inputs.keys())
    # An observation of state alone cannot establish that the actual input hold was covered.
    input_stamps = tuple(inputs)
    if len(stamps) > 4001 or any(
        b - a > 100_000_000 for a, b in zip(input_stamps, input_stamps[1:])
    ):
        raise ValueError("Workbench row limit exceeded or calibrated input coverage has a gap")
    rows = []
    held = None
    for stamp in stamps:
        held = inputs.get(stamp, held)
        state = states.get(stamp)
        row = dict(timestamp=stamp, delta=held[0], a_cmd=held[1], vx=None, vy=None, r=None)
        if state is not None:
            row.update(vx=state["vx_mps"], r=state["r_radps"])
            if not state["flags"] & 16:
                row["vy"] = state["vy_mps"]
        rows.append(row)
    meta = dict(
        schema="apex.sid.observations/1", maneuver=name, role=role,
        source=source, calibration=calibration, timestamp_unit="ns", frame=FRAME,
        input_semantics=SEMANTICS, input_history_complete=True, initial_state=init, units=UNITS,
    )
    return meta, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("calibrated_inputs", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--start-ns", type=int, required=True)
    parser.add_argument("--stop-ns", type=int, required=True)
    parser.add_argument("--maneuver", required=True)
    parser.add_argument("--role", choices=("training", "validation"), required=True)
    parser.add_argument("--calibration", required=True,
                        help="attest actual signed inputs, common ROS clock and complete ZOH holds")
    parser.add_argument("--initial-vy-mps", type=float,
                        help="independently calibrated signed CG vy at the exact start stamp")
    parser.add_argument("--straight-cg-chart", required=True, action="store_true")
    args = parser.parse_args()
    with args.log.open() as log, args.calibrated_inputs.open(newline="") as measurements:
        applied = csv.DictReader(measurements)
        if applied.fieldnames != ["timestamp", "delta", "a_cmd"]:
            raise ValueError("calibrated input CSV must have timestamp,delta,a_cmd columns")
        meta, rows = export(
            map(json.loads, log), applied, args.start_ns, args.stop_ns, args.maneuver, args.role,
            args.calibration, f"{args.log.name} + {args.calibrated_inputs.name}",
            args.initial_vy_mps,
        )
    args.output_dir.mkdir()
    with (args.output_dir / "observations.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, ["timestamp", *UNITS])
        writer.writeheader()
        writer.writerows(rows)
    (args.output_dir / "metadata.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
