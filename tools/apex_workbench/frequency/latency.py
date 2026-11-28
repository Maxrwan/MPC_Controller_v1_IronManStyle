"""Source-bound ordered full-preparation replay; no fabricated Pi measurements."""

import hashlib
import json
import math
import re

MAX_BYTES = 256 * 2**10
SCHEMA = "apex-pi5-preparation-replay/1"
ROW_SCHEMA = "apex-pi5-preparation-replay/2"
ROW_FIELDS = {"duration_field", "repeat_observed", "provenance"}
FIELDS = {
    "schema",
    "capture_id",
    "hardware",
    "measurement",
    "units",
    "source_name",
    "source_sha256",
    "source_json_utf8",
    "values_pointer",
    "skip_startup_entries",
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def loads(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("Replay package exceeds 256 KiB")
    return json.loads(
        raw,
        object_pairs_hook=unique,
        parse_constant=lambda v: (_ for _ in ()).throw(ValueError("Nonfinite JSON: " + v)),
    )


def values(package):
    if type(package) is not dict:
        raise ValueError("Use the versioned Pi5 replay package fields")
    rows = package.get("schema") == ROW_SCHEMA
    if set(package) != (FIELDS | ROW_FIELDS if rows else FIELDS):
        raise ValueError("Use the versioned Pi5 replay package fields")
    if (
        package["schema"] not in (SCHEMA, ROW_SCHEMA)
        or package["hardware"] != "Raspberry Pi 5"
        or package["measurement"] != "complete_preparation_wall"
        or package["units"] != "s"
    ):
        raise ValueError("Pi replay requires complete preparation wall durations in seconds")
    for key in ("capture_id", "source_name"):
        if type(package[key]) is not str or not 0 < len(package[key]) <= 160:
            raise ValueError("Missing bounded Pi capture/source identity")
    raw = package["source_json_utf8"]
    if type(raw) is not str or len(raw.encode()) > MAX_BYTES:
        raise ValueError("Original JSON bytes are required and bounded")
    if hashlib.sha256(raw.encode()).hexdigest() != package["source_sha256"]:
        raise ValueError("Original Pi timing source hash differs")
    pointer = package["values_pointer"]
    if type(pointer) is not str or (pointer != "" and not pointer.startswith("/")):
        raise ValueError("An RFC6901 pointer to the ordered duration array is required")
    node = loads(raw)
    for token in pointer.split("/")[1:]:
        if re.search(r"~(?![01])", token):
            raise ValueError("Invalid RFC6901 escape")
        key = token.replace("~1", "/").replace("~0", "~")
        if type(node) is list:
            if not key.isdigit() or (len(key) > 1 and key.startswith("0")):
                raise ValueError("Invalid array pointer index")
            node = node[int(key)]
        else:
            node = node[key]
    skip = package["skip_startup_entries"]
    if type(node) is not list or type(skip) is not int or not 0 <= skip < len(node):
        raise ValueError("Ordered recurring samples required after explicit startup exclusion")
    if rows:
        if (
            package["duration_field"] != "prepare_wall_s"
            or type(package["repeat_observed"]) is not bool
            or type(package["provenance"]) is not dict
        ):
            raise ValueError(
                "Row replay requires original complete prepare_wall_s and explicit "
                "repetition/provenance"
            )
        if any(
            type(row) is not dict
            or type(row.get("startup")) is not bool
            or type(row.get("plan_id")) is not int
            for row in node
        ):
            raise ValueError("Original plan IDs and startup flags are required")
        if any(row["startup"] is not True for row in node[:skip]) or any(
            row["startup"] is not False for row in node[skip:]
        ):
            raise ValueError(
                "Exclude exactly the original leading startup rows; no recurring rows "
                "may be dropped"
            )
        if any(b["plan_id"] != a["plan_id"] + 1 for a, b in zip(node, node[1:])):
            raise ValueError("Original preparation order/identity has a gap or duplicate")
        node = [row[package["duration_field"]] for row in node]
    if not 1 <= len(node) <= 100_000 or any(
        type(x) not in (int, float) or not math.isfinite(x) or x < 0 for x in node
    ):
        raise ValueError("Preparation durations must be finite, nonnegative SI seconds")
    return tuple(node[skip:])


def identity(package):
    sequence = values(package)
    repeated = package.get("repeat_observed", False)
    rule = (
        (
            "SYNTHETIC cyclic reuse of the observed recurring sequence in original order; "
            "source sample index=(plan_id-1)%recurring_samples. Expanded to the existing "
            "finite 8001-entry availability budget; duplicate cycles are not new measurements."
        )
        if repeated
        else (
            "Original order, one sample per launched recurring preparation; startup excluded, "
            "no wrap/padding; exhaustion stops with retained failure"
        )
    )
    return {k: v for k, v in package.items() if k != "source_json_utf8"} | {
        "recurring_samples": len(sequence),
        "replay_rule": rule,
        "limitations": (
            "User-supplied capture attribution; source hash preserves bytes, "
            "not hardware authenticity. Chronological order retained by launch"
            " index, not a hardware time replay. "
            "Frequency/load/thermal/estimator dependence is unqualified. "
            "Codriver availability remains controlled 0.005 s."
        ),
    }


def compose(parts, selection):
    from dataclasses import replace

    from apex.simulation.diagnostic_timing import DiagnosticTiming

    parts = list(parts)
    parts[4] = replace(parts[4], planner_dt=1 / selection["frequency_hz"])
    if selection["latency_profile"] == "pi5":
        original = parts[5]
        trace = selection["pi5_trace"]
        sequence = values(trace)
        if trace.get("repeat_observed", False):
            count = len(original.codriver)
            sequence = (sequence * ((count + len(sequence) - 1) // len(sequence)))[:count]
        parts[5] = DiagnosticTiming("replay", sequence, original.codriver)
    return tuple(parts)


def snapshot(timing, selection):
    return {
        "mode": timing.mode,
        "planner_pattern_s": list(timing.planner[:4])
        if selection["latency_profile"] == "controlled"
        else None,
        "history_length": len(timing.planner),
        "codriver_delay_s": 0.005,
        "startup": "prelaunch; no imposed replay entry consumed",
        "availability_clock": (
            "imposed simulated availability; actual host preparation/solve "
            "clocks retained separately"
        ),
        "pi5_source": identity(selection["pi5_trace"])
        if selection["latency_profile"] == "pi5"
        else None,
    }


def validate_snapshot(selection, resolved):
    from .configuration import validate

    validate(selection, require_trace=True)
    if (
        resolved.get("experiment") != selection
        or resolved["simulation"]["planner_dt"] != 1 / selection["frequency_hz"]
    ):
        raise ValueError("Effective planner frequency snapshot differs")
    timing = resolved["timing"]
    if timing["codriver_delay_s"] != 0.005 or timing["mode"] != "replay":
        raise ValueError("Experimental latency clock snapshot differs")
    if selection["latency_profile"] == "pi5":
        if (
            timing["pi5_source"] != identity(selection["pi5_trace"])
            or timing["history_length"]
            != (
                8001
                if selection["pi5_trace"].get("repeat_observed", False)
                else len(values(selection["pi5_trace"]))
            )
            or timing["planner_pattern_s"] is not None
        ):
            raise ValueError("Pi preparation replay snapshot differs")
    elif (
        timing["planner_pattern_s"] != [0.035, 0.055, 0.045, 0.025]
        or timing["history_length"] != 8001
        or timing["pi5_source"] is not None
    ):
        raise ValueError("Controlled baseline replay changed")


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from tools.apex_workbench import storage

    parser = argparse.ArgumentParser(
        description="Package original Pi5 complete-preparation observations; no simulation"
    )
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--capture-id", required=True)
    parser.add_argument("--values-pointer", required=True)
    parser.add_argument("--skip-startup-entries", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--duration-field", choices=["prepare_wall_s"])
    parser.add_argument("--repeat-observed", action="store_true")
    args = parser.parse_args()
    original = args.source.read_bytes()
    package = {
        "schema": SCHEMA,
        "capture_id": args.capture_id,
        "hardware": "Raspberry Pi 5",
        "measurement": "complete_preparation_wall",
        "units": "s",
        "source_name": args.source.name,
        "source_sha256": hashlib.sha256(original).hexdigest(),
        "source_json_utf8": original.decode("utf-8"),
        "values_pointer": args.values_pointer,
        "skip_startup_entries": args.skip_startup_entries,
    }
    if args.duration_field:
        package.update(
            schema=ROW_SCHEMA,
            duration_field=args.duration_field,
            repeat_observed=args.repeat_observed,
            provenance={"attribution": "User supplied; inspect original capture provenance"},
        )
    elif args.repeat_observed:
        raise ValueError("Explicit cyclic extension requires a version-2 original row trace")
    values(package)
    if len(json.dumps(package, indent=2).encode()) > MAX_BYTES:
        raise ValueError("Packaged original evidence exceeds 256 KiB")
    storage.write_json(args.output, package, exclusive=True)
    print(str(args.output))
