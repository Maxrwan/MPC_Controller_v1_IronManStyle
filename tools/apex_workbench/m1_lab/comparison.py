"""Compare native clocks or measured progress over shared coverage."""

import bisect
from itertools import pairwise

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import robustness, treatment_ui

SERIES = {
    "Tracking": (
        ("Planning lateral [m]", "states", "error_y"),
        ("Planning heading [rad]", "states", "error_psi"),
        ("Planning speed error [m/s]", "states", "error_vx"),
        ("Active lateral [m]", "proposals", ("tracker_error", 5)),
        ("Active heading [rad]", "proposals", ("tracker_error", 3)),
        ("Active speed error [m/s]", "proposals", ("tracker_error", 0)),
        ("Truth minus active prediction, lateral [m]", "matched_truth", "truth_lateral"),
        ("Truth minus active prediction, speed [m/s]", "matched_truth", "truth_vx"),
    ),
    "Plant and application": (
        ("Longitudinal speed [m/s]", "states", "vx"),
        ("Yaw rate [rad/s]", "states", "r"),
        ("Applied steering [rad]", "applied", "delta"),
        ("Elapsed application slew [rad/s]", "applied", "slew"),
        ("Applied Fx/m [m/s²]", "applied", "a_cmd"),
        ("Front axle combined utilization [1]", "states", "front_utilization"),
        ("Rear axle combined utilization [1]", "states", "rear_utilization"),
        ("Peak wheel combined utilization [1]", "wheels", "peak_utilization"),
    ),
    "Preparation and authority": (
        ("Preparation wall [ms]", "released", "preparation_ms"),
        ("Scheduled logical availability [ms]", "released", "availability_ms"),
        ("Stitch lead from release [ms]", "released", "stitch_ms"),
        ("Remaining reserve at proposal [s]", "proposals", "reserve_s"),
        ("Inequality rows within 10⁻⁶ of a bound [count]", "released", "near"),
        ("Activation lateral truth error [m]", "activations", ("actual_error", 5)),
        ("Activation heading truth error [rad]", "activations", ("actual_error", 3)),
        ("Activation progress truth error [m]", "activations", ("actual_error", 4)),
    ),
}


def near_bounds(observation):
    if not observation or "constraints" not in observation:
        return None
    return sum(
        lo != hi and ((lo is not None and v-lo <= 1e-6) or (hi is not None and hi-v <= 1e-6))
        for v, lo, hi in zip(observation["constraints"], observation["constraint_lower"],
                             observation["constraint_upper"], strict=True)
    )


def capture(record):
    applied = []
    initial = record.initial
    if initial is not None:
        applied.append(dict(time=0, delta=initial["native"][0], a_cmd=initial["native"][1]))
    applied += [dict(row, time=row["application_time"]) for row in record.applications]
    for a, b in pairwise(applied):
        dt = b["time"] - a["time"]
        b["slew"] = (b["delta"]-a["delta"])/dt if dt > 0 else None
    released = [
        dict(time=record.requests[plan]["t"]/1e9,
             preparation_ms=row["preparation_wall_s"]*1000,
             near=near_bounds(record.optimizer.get(plan, {}).get("observation")))
        for plan, row in record.preparations.items()
    ]
    known = {row["time"] for row in released}
    released += [
        dict(time=record.requests[plan]["t"]/1e9, preparation_ms=row["preparation_wall_s"]*1000,
             near=near_bounds(row["observation"]))
        for plan, row in record.optimizer.items() if record.requests[plan]["t"]/1e9 not in known
    ]
    by_time = {request["t"]/1e9: request for request in record.requests.values()}
    for row in released:
        request = by_time[row["time"]]
        delay = request.get("availability_delay_ns")
        row["availability_ms"] = delay / 1e6 if delay is not None else None
        row["stitch_ms"] = (request["stitch"] - request["t"]) / 1e6
    wheels = [dict(time=row["t"]/1e9, peak_utilization=max(row["stage"]["utilization"]))
              for row in record.wheel_samples]
    return dict(states=record.states, wheels=wheels, proposals=record.proposals, activations=record.activations,
                matched_truth=robustness.truth_tracking(record),
                released=sorted(released, key=lambda row: row["time"]), applied=applied)


def progress_at(times, positions, time):
    index = bisect.bisect_left(times, time)
    if index < len(times) and times[index] == time:
        return positions[index]
    if not 0 < index < len(times):
        return None
    f = (time-times[index-1])/(times[index]-times[index-1])
    return positions[index-1] + f*(positions[index]-positions[index-1])


def plot(group, records, axis, domain):
    fig = make_subplots(rows=len(group), cols=1, shared_xaxes=True,
                        subplot_titles=[label for label, _, _ in group])
    for (label, record), color in zip(records, ["#83ded2", "#efaf82"], strict=True):
        captured = capture(record)
        times = [r["time"] for r in record.states]
        positions = [r["s_abs"] for r in record.states]
        for i, (title, source, field) in enumerate(group, 1):
            xs, ys = [], []
            last_time = None
            for row in captured[source]:
                x = row["time"] if axis == "Simulated time [s]" else progress_at(times, positions, row["time"])
                if x is None or not domain[0] <= x <= domain[1]:
                    continue
                if isinstance(field, tuple):
                    vector = row.get(field[0])
                    value = vector[field[1]] if vector is not None else None
                else:
                    value = row.get(field)
                if last_time is not None and source in ("states", "proposals", "matched_truth") and any(
                    last_time < kick <= row["time"] for kick in record.jumps
                ):
                    xs.append(x)
                    ys.append(None)
                xs.append(x)
                ys.append(value)
                last_time = row["time"]
            populated = any(v is not None for v in ys)
            fig.add_trace(go.Scatter(
                x=xs if populated else [None], y=ys if populated else [None],
                name=label if populated else f"{label} · {title} unavailable",
                legendgroup=label, showlegend=i == 1 or not populated, mode="markers"
                if source in ("activations", "released") or field == "slew" else "lines",
                line=dict(color=color, shape="hv" if source == "applied" else "linear"),
                marker=dict(color=color, size=5),
            ), row=i, col=1)
        for event in record.disturbances:
            if event["first"]:
                mark = event["time"] if axis == "Simulated time [s]" else event["progress_m"]
                if domain[0] <= mark <= domain[1]:
                    fig.add_vline(x=mark, line_color=color, line_dash="dot", line_width=1)
    fig.update_layout(template="plotly_dark", height=160*len(group)+100, hovermode="x unified",
                      margin=dict(t=60, l=20, r=25, b=30))
    fig.update_xaxes(range=list(domain), title_text=axis, row=len(group))
    return fig


def view(runs, load):
    if len(runs) < 2:
        st.info("Run two experiments to compare their recorded prefixes.")
        return
    first, second = st.columns(2)
    def format_name(name):
        metadata = runs[name]
        plant = metadata.get("scenario", {}).get("plant_id", "V2")
        return f"{plant} · {metadata['mode']} · {name}"

    a = first.selectbox("First recording", list(runs), format_func=format_name)
    reference = runs[a].get("scenario", {}).get("reference_id", "frozen-m1")
    eligible = [name for name in runs if name != a and
                runs[name].get("scenario", {}).get("reference_id", "frozen-m1") == reference]
    if not eligible:
        st.info("Choose a second recording with the same Planning reference.")
        return
    b = second.selectbox("Second recording", eligible, format_func=format_name)
    records = [(format_name(a), load(a)), (format_name(b), load(b))]
    if any(len(record.states) < 2 for _, record in records):
        st.info("At least two native states are required in each recording.")
        return
    if records[0][1].planning_sha256 != records[1][1].planning_sha256:
        st.warning("The recordings have different bound Planning references.")
        return
    a_config, b_config = runs[a], runs[b]
    changes = []
    for group in ("nmpc", "tvlqr"):
        for key, value in a_config["configuration"][group].items():
            different = b_config["configuration"][group].get(key)
            if value != different:
                changes.append(f"{group.upper()} {key}: {value:g} → {different:g}")
    treatments = treatment_ui.summary(b_config["configuration"])
    st.caption("Treatment differences · " + (" · ".join(changes+treatments) if changes or treatments else "none recorded"))
    unmatched = []
    if a_config["stop_ns"] != b_config["stop_ns"]:
        unmatched.append("different requested durations")
    if a_config["policy"]["backend"] != b_config["policy"]["backend"]:
        unmatched.append("different numerical backends")
    if a_config["policy"]["frozen_revision"] != b_config["policy"]["frozen_revision"]:
        unmatched.append("different frozen release")
    if a_config["policy"]["files"].get("worker.py") != b_config["policy"]["files"].get("worker.py"):
        unmatched.append("different worker revisions")
    if unmatched:
        st.warning("Unmatched conditions · " + ", ".join(unmatched))
    axis = st.radio("Alignment", ["Simulated time [s]", "Unwrapped progress [m]"], horizontal=True)
    field = "time" if axis == "Simulated time [s]" else "s_abs"
    if field == "s_abs" and any(
        any(a[field] > b[field] for a, b in pairwise(record.states)) for _, record in records
    ):
        st.warning("Progress alignment requires nondecreasing recorded progress in both runs.")
        return
    domain = max(r.states[0][field] for _, r in records), min(r.states[-1][field] for _, r in records)
    for name, record in records:
        st.caption(f"{name} · {record.stop} · {record.states[-1]['time']:.3f} s recorded · "
                   f"{record.states[-1]['s_abs']:.3f} m progress")
    if domain[0] >= domain[1]:
        st.warning("No shared recording coverage on that axis.")
        return
    st.caption(f"Shared coverage {domain[0]:.3f}–{domain[1]:.3f} "
               f"{'s' if field == 'time' else 'm'}. Traces stop at shared coverage; missing channels stay unavailable.")
    if any(record.states[-1][field] > domain[1] or record.states[0][field] < domain[0] or
           record.summary is None for _, record in records):
        st.warning("Incomplete or unmatched recording coverage.")
    if field == "s_abs":
        st.caption("Event progress uses interpolation between native plant samples. State values are kept at native samples.")
    with st.expander("Recorded-prefix metrics"):
        st.caption(f"Recovery uses absolute Planning lateral error ≤ {robustness.RECOVERY_BAND_M:.2f} m "
                   f"for at least {robustness.RECOVERY_DWELL_S:.2f} s after a kick or the end of observation treatment. "
                   "The reported time is first band entry, confirmed by the dwell. "
                   "Each metric uses its own recorded prefix.")
        st.dataframe([robustness.metrics(label, record, capture(record)["applied"])
                      for label, record in records], hide_index=True)
    selection = st.segmented_control("Signals", ["Trajectory overlay", *SERIES], default="Tracking")
    if selection == "Trajectory overlay":
        overlay = go.Figure()
        for name, record in records:
            points = [state for state in record.states if domain[0] <= state[field] <= domain[1]]
            xs, ys = [], []
            for state in points:
                if state["jump_before"]:
                    xs.append(None)
                    ys.append(None)
                xs.append(state["x"])
                ys.append(state["y"])
            overlay.add_scatter(x=xs, y=ys, name=name, mode="lines")
        overlay.update_layout(template="plotly_dark", xaxis_title="World X [m]", yaxis_title="World Y [m]",
                              yaxis_scaleanchor="x", height=540)
        st.plotly_chart(overlay, width="stretch")
        st.caption("Actual plant paths over common recorded support.")
        return
    if selection == "Tracking":
        st.caption("Active error uses controller feedback. Truth minus active prediction uses matching "
                   "native sample times and is a closed-loop difference.")
    if selection:
        st.plotly_chart(plot(SERIES[selection], records, axis, domain), width="stretch")
