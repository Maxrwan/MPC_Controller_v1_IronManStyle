"""Derived comparisons over retained native samples and acknowledged commands."""

from math import sqrt

from apex.control.m1 import profile

RECOVERY_BAND_M = 0.05
RECOVERY_DWELL_S = 0.20


def recovery(record):
    trigger = next((r for r in record.disturbances if r["first"]), None)
    spec = (record.initial or {}).get("effective_treatments", {}).get("disturbance", {})
    if trigger is None:
        return None, ("No disturbance configured" if spec.get("mode", "None") == "None"
                      else "Configured disturbance did not trigger in recorded coverage")
    reference = trigger["time"] + spec.get("duration_s", 0)
    start = None
    previous = None
    for row in record.states:
        time = row["time"]
        if time < reference:
            continue
        if abs(row["error_y"]) > RECOVERY_BAND_M:
            start = None
        else:
            if start is None or previous is None or time - previous > 0.005001:
                start = time
            if time - start >= RECOVERY_DWELL_S:
                return start-reference, "Dwell observed"
        previous = time
    return None, "Dwell not demonstrated in recorded coverage"


def truth_tracking(record):
    """Align tracker nominal and plant truth at common feedback timestamps."""
    truth = {row["time"]: row for row in record.states}
    result = []
    for p in record.proposals:
        nominal = (p.get("tracker") or {}).get("nominal_state")
        row = truth.get(p["time"])
        if row is not None and nominal is not None:
            result.append(dict(time=row["time"], truth_vx=row["vx"] - nominal[0],
                               truth_lateral=row["e_y"] - nominal[5]))
    return result


def metrics(label, record, applied):
    dt = [b["time"]-a["time"] for a, b in zip(record.states, record.states[1:])]
    errors = [r["error_y"] for r in record.states]
    seconds = sum(dt)
    rms = sqrt(sum(d * e**2 for e, d in zip(errors, dt)) / seconds) if seconds else None
    confirmed, status = recovery(record)

    def peak(rows, field):
        return max((abs(r[field]) for r in rows if r.get(field) is not None), default=None)

    wheels = getattr(record, "wheel_samples", ())
    held_angle = peak(applied, "delta")
    slew = peak(applied, "slew")
    counts = [r for r in record.events if r["kind"] in ("failure", "authority_stop")]
    deadline = any("OVERDUE" in str(event.get("raw")) for event in counts)
    return {
        "Recording": label, "Disposition": record.stop,
        "Peak Planning lateral [m]": max(map(abs, errors), default=None),
        "Time-weighted RMS Planning lateral [m]": rms,
        "Peak steering / box [1]": held_angle / profile.UPPER[0] if held_angle is not None else None,
        "Peak elapsed slew / limit [1]": slew / profile.PHYSICAL_RATE if slew is not None else None,
        "Peak front axle utilization [1]": peak(record.states, "front_utilization") if not wheels else None,
        "Peak rear axle utilization [1]": peak(record.states, "rear_utilization") if not wheels else None,
        "Peak sampled wheel utilization [1]": max((max(row["stage"]["utilization"]) for row in wheels), default=None),
        "Minimum proposal reserve [s]": min((p["reserve_s"] for p in record.proposals
                                             if p.get("reserve_s") is not None), default=None),
        "Lease cancellations": sum(event["kind"] == "stitch_lease_cancellation" for event in record.events),
        "Deadline rejection observed": deadline,
        "Recovery [s]": confirmed,
        "Recovery evidence": status,
    }
