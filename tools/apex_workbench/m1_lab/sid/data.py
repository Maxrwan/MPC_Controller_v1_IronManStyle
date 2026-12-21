"""Versioned observation contract shared by synthetic and CSV datasets."""

import csv
import io
from decimal import Decimal, InvalidOperation
from math import isfinite

from apex.physics_v2.config import identity

SCHEMA = "apex.sid.observations/1"
FRAME = "CG; body x forward, y left, yaw CCW; straight Frenet chart"
SEMANTICS = "actual applied equivalent front-road-wheel angle and net tire body-x force divided by mass; right-continuous ZOH"
TIME_SCALE = {"s": Decimal("1"), "ms": Decimal("0.001"), "ns": Decimal("0.000000001")}
STATE = dict(vx="m/s", vy="m/s", r="rad/s", e_psi="rad", s_abs="m", e_y="m")
FIT_CHANNELS = dict(vx="m/s", vy="m/s", r="rad/s", body_ax="m/s^2", body_ay="m/s^2")
OPTIONAL = dict(imu_ax="m/s^2", imu_ay="m/s^2", imu_yaw_rate="rad/s",
                wheel_speed_fl="rad/s", wheel_speed_fr="rad/s", wheel_speed_rl="rad/s", wheel_speed_rr="rad/s")
INPUT = dict(delta="rad", a_cmd="m/s^2")
UNITS = STATE | FIT_CHANNELS | OPTIONAL | INPUT
SIGMA = dict(vx=0.03, vy=0.02, r=0.04, body_ax=0.10, body_ay=0.12)
MAX_ROWS = 4001


def number(value, name):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be finite")
    try:
        result = float(value)
    except (ValueError, TypeError) as error:
        raise ValueError(f"{name} must be finite") from error
    if not isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result


def metadata(name, role, *, source, calibration, initial, timestamp_unit="s", channels=FIT_CHANNELS):
    return dict(
        schema=SCHEMA, maneuver=name, role=role, source=source, calibration=calibration,
        timestamp_unit=timestamp_unit, frame=FRAME, input_semantics=SEMANTICS,
        input_history_complete=True, initial_state=dict(zip(STATE, initial, strict=True)),
        units=INPUT | {key: UNITS[key] for key in channels},
    )


def validate(meta, rows):
    if not isinstance(meta, dict) or meta.get("schema") != SCHEMA or meta.get("frame") != FRAME:
        raise ValueError("Incompatible observation schema or CG frame")
    if meta.get("input_semantics") != SEMANTICS or meta.get("input_history_complete") is not True:
        raise ValueError("Fitting unavailable: calibrated native applied-input semantics or hold coverage unresolved")
    if any(not isinstance(meta.get(key), str) or not meta[key].strip()
           for key in ("maneuver", "source", "calibration")) or meta.get("role") not in ("training", "validation"):
        raise ValueError("Maneuver, role, source and calibration metadata are required")
    scale = TIME_SCALE.get(meta.get("timestamp_unit"))
    if scale is None:
        raise ValueError("Timestamp unit must be s, ms or ns")
    units = meta.get("units", {})
    if (not isinstance(units, dict) or any(key not in units for key in INPUT) or not units.keys() <= UNITS.keys()
            or any(UNITS[key] != unit for key, unit in units.items())):
        raise ValueError("Unsupported or missing SI channel units")
    init = meta.get("initial_state", {})
    if not isinstance(init, dict) or init.keys() != STATE.keys():
        raise ValueError("Recorded initial state requires all six canonical SI channels")
    initial = [number(init[key], key) for key in STATE]
    if not 0.5 <= initial[0] <= 6 or not 0 <= initial[4] <= 900:
        raise ValueError("Initial condition is outside the supported straight-chart domain")
    if not 2 <= len(rows) <= MAX_ROWS:
        raise ValueError(f"Maneuver requires 2–{MAX_ROWS} timestamped rows")
    native, relative, applied, observed = [], [], [], []
    first = previous = None
    for row in rows:
        if row.keys() != units.keys() | {"timestamp"}:
            raise ValueError("CSV columns must match declared channels and timestamp")
        stamp = str(row["timestamp"])
        if len(stamp) > 80:
            raise ValueError("Original timestamp exceeds the clock field limit")
        try:
            when = Decimal(stamp)
            if not when.is_finite():
                raise InvalidOperation
        except InvalidOperation as error:
            raise ValueError("Expected finite original timestamp") from error
        if first is None:
            first = when
        if previous is not None and not Decimal(0) < (when-previous)*scale <= Decimal("0.1"):
            raise ValueError("Timestamps must increase with complete holds and no gap greater than 100 ms")
        previous = when
        native.append(stamp)
        relative.append(float((when-first)*scale))
        applied.append([number(row[name], name) for name in INPUT])
        observed.append({key: (None if row[key] is None or row[key] == "" else number(row[key], key))
                         for key in units if key not in INPUT})
    if not 0 < relative[-1] <= 10:
        raise ValueError("Each maneuver must span at most 10 simulated seconds")
    if any(b <= a for a, b in zip(relative, relative[1:])):
        raise ValueError("Relative timestamps cannot be represented distinctly")
    if not any(row.get("vx") is not None for row in observed):
        raise ValueError("At least one longitudinal speed observation is mandatory")
    payload = dict(meta=meta, original_timestamps=native, time_s=relative, initial=initial,
                   applied=applied, observed=observed)
    return dict(payload, sha256=identity(payload))


def load_csv(text, meta):
    if len(text) > 2_000_000:
        raise ValueError("CSV exceeds the 2 MB laboratory input cap")
    if not isinstance(meta, dict) or not isinstance(meta.get("units"), dict):
        raise ValueError("CSV requires a versioned metadata object and a channel-unit map")
    reader = csv.DictReader(io.StringIO(text))
    expected = meta["units"].keys() | {"timestamp"}
    columns = reader.fieldnames or []
    if len(columns) != len(expected) or set(columns) != expected:
        raise ValueError("CSV header must contain timestamp and each declared channel exactly once")
    return validate(meta, list(reader))


def bundle(train, validation, channels):
    if not 1 <= len(train) <= 4 or not 1 <= len(validation) <= 4:
        raise ValueError("Supply 1–4 whole recordings in each group")
    all_rows = train + validation
    if any(r["meta"]["role"] != role for group, role in ((train, "training"), (validation, "validation"))
           for r in group):
        raise ValueError("Training and validation recordings must be assigned before fitting")
    # Metadata relabeling alone must not pass as an independent recording.
    fingerprints = [identity({key: r[key] for key in ("time_s", "initial", "applied")}) for r in all_rows]
    if len(set(fingerprints)) != len(all_rows):
        raise ValueError("Training and held-out maneuvers require distinct applied histories or initialization")
    for data in all_rows:
        for channel in channels:
            if sum(r.get(channel) is not None for r in data["observed"]) < 3:
                raise ValueError(f"{data['meta']['maneuver']}: insufficient observed {channel} samples")
    return dict(training=train, validation=validation, sha256=identity([r["sha256"] for r in all_rows]))


def csv_text(record):
    meta = record["meta"]
    keys = list(meta["units"])
    out = io.StringIO()
    writer = csv.DictWriter(out, ["timestamp", *keys])
    writer.writeheader()
    for timestamp, command, measured in zip(record["original_timestamps"], record["applied"], record["observed"]):
        writer.writerow({"timestamp": timestamp, **dict(zip(INPUT, command, strict=True)), **measured})
    return out.getvalue()
