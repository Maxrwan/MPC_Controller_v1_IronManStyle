"""Interactive playback and matched comparison of archived Workbench experiments."""

import numpy as np
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import archive, microscope, replay

COLORS = {"4-final-lap": "#61d8b5", "5-v2-lap": "#ffa16a"}
TRACK = "Track overlay"
TRACKING = "Tracking and yaw"
COMMANDS = "Native commands"
TIMING = "Controller timing"
SIGNALS = {
    TRACKING: (("Forward speed [m/s]", "vx"), ("Lateral error [m]", "error_y"),
               ("Heading error [rad]", "error_psi"), ("Yaw rate [rad/s]", "r")),
    COMMANDS: (("Native steering [rad]", "delta"), ("Native Fx/m [m/s²]", "a_cmd")),
    TIMING: (("Solver wall [ms]", "solve"), ("Preparation wall [ms]", "preparation")),
}


def _metrics(key, record):
    readback = archive.analysis()["traces"][key]
    summary = record.summary or {}
    rms = summary.get("rms_tracking", readback["rms_error"])
    wheel = readback.get("slipx") or {}
    return {
        "Native endpoint [s]": record.states[-1]["time"],
        "Interpolated lap crossing [s]": summary.get("lap_s"),
        "Lateral RMS [m]": rms[0],
        "Heading RMS [rad]": rms[1],
        "Speed RMS [m/s]": rms[2],
        "Minimum center clearance [m]": readback["min_clearance_m"],
        "Optimizer time sum [s]": readback["optimizer_wall"]["sum_s"],
        "Preparation time sum [s]": readback["preparation_wall"]["sum_s"],
        "Activated packets": readback["activation_count"],
        "Exact-native applications": readback["applied_count"],
        "Peak individual wheel utilization [1]": wheel.get("individual_grip_peak"),
        "Peak bicycle axle utilization [1]": (
            None if wheel else readback["peak_native_grip_indicator"]
        ),
    }


def _metric_table(keys, records):
    metrics = {key: _metrics(key, records[key]) for key in keys}
    table = []
    for name in metrics[keys[0]]:
        row = {"Measurement": name}
        for key in keys:
            value = metrics[key][name]
            row[archive.SOURCES[key].label] = f"{value:.9g}" if value is not None else "Unavailable"
        table.append(row)
    return table


def _show_metrics(keys, records):
    st.table(_metric_table(keys, records))
    st.caption("Lap RMS uses the source worker’s left-event time integral. Where the worker "
               "summary is absent, archive RMS uses the verified sample-aligned readback.")


def _report_archive_error(error):
    st.error(f"Archived evidence could not be opened. {error}")


def render_archive(component, *, dynamics=None):
    st.subheader("Recorded experiments")
    source_picker = st.radio(
        "Replay source", ("Included archives", "Verify and open an archive file"), horizontal=True,
    )
    try:
        if source_picker == "Included archives":
            key = st.selectbox("Archived experiment", list(archive.SOURCES),
                               format_func=lambda item: archive.SOURCES[item].label)
        else:
            uploaded = st.file_uploader("Published gzip journal", type=["gz"])
            if uploaded is None:
                st.caption("Open a published journal for one of the four accepted archive entries.")
                return
            key = archive.source_for_upload(uploaded.getbuffer())
        source = archive.SOURCES[key]
        with st.spinner("Reading retained native observations"):
            record = archive.load(key)
    except (OSError, EOFError, ValueError, KeyError) as error:
        _report_archive_error(error)
        return

    st.caption(source.disposition)
    anchors = {"Beginning": None}
    for i, event in enumerate(record.events):
        if event["kind"] == "activation":
            anchors.setdefault("First activation", i)
        if event["kind"] in ("authority_stop", "run_failed", "finish"):
            anchors.setdefault("Terminal event", i)
    anchors.setdefault("Terminal event", len(record.events) - 1)
    anchor = st.selectbox("Jump to recorded event", list(anchors), key=f"archive-anchor-{key}")
    epoch = f"archive-{key}-{anchor}"
    selected = component(valid=True, payload=record.payload(source.label), epoch=epoch,
                         seek_event=anchors[anchor], key=f"archive-player-{key}")
    if not isinstance(selected, dict) or selected.get("epoch") != epoch:
        selected = {"epoch": epoch}
    if not isinstance(selected.get("event_index"), int):
        initial_event = next(i for i, event in enumerate(record.events) if event["state"] >= 0)
        index = anchors[anchor] if anchors[anchor] is not None else initial_event
        selected = dict(selected, event_index=index)
    if dynamics is not None:
        dynamics(record, selected, epoch)
    microscope.panel(record, selected, epoch)
    microscope.evolution(record, epoch)
    with st.expander("Source and recorded results"):
        files, digest = archive.archive_parts(source)
        st.code("\n".join(str((source.folder / name).relative_to(archive.ROOT)) for name in files))
        st.caption(f"Execution revision `{source.revision}` · Archive SHA-256 `{digest}`")
        st.caption(f"Planning reference SHA-256 `{record.planning_sha256}`")
        _show_metrics((key,), {key: record})
        if record.failure:
            st.json(record.failure)
        st.json(record.summary or {"disposition": record.stop}, expanded=False)


def _support(by_progress):
    metric = "common_progress_m" if by_progress else "common_time_s"
    return archive.analysis()["comparisons"]["__".join(archive.PAIR)][metric]


def _position_axis(record, times, by_progress):
    if not by_progress:
        return np.asarray(times)
    return np.interp(times, [row["time"] for row in record.states],
                     [row["s_abs"] for row in record.states])


def _clip(axis, support):
    return (axis >= support["start"]) & (axis <= support["finish"])


def _track_figure(records, by_progress, support):
    fig = go.Figure()
    _, _, boundaries, planning = replay.geometry(replay.GAMMA_ONE)
    for label, xy, color, dash in (
        ("Left boundary", boundaries["left"], "#6a7c8b", "solid"),
        ("Right boundary", boundaries["right"], "#6a7c8b", "solid"),
        ("Gamma-1 reference", planning, "#bddc82", "dash"),
    ):
        x, y = zip(*xy)
        fig.add_scattergl(x=x, y=y, name=label, mode="lines", line=dict(color=color, dash=dash))
    for key, record in records.items():
        rows = record.states
        signal = np.array([r["s_abs" if by_progress else "time"] for r in rows])
        xy = np.array([(r["x"], r["y"]) for r in rows])[_clip(signal, support)]
        fig.add_scattergl(x=xy[:, 0], y=xy[:, 1], name=archive.SOURCES[key].label,
                          mode="lines", line=dict(color=COLORS[key], width=2))
    fig.update_layout(
        template="plotly_dark", height=540, xaxis_title="World X [m]", yaxis_title="World Y [m]",
    )
    fig.update_yaxes(scaleanchor="x", scaleratio=1)
    return fig


def _series(record, group):
    if group == TRACKING:
        return [r["time"] for r in record.states], {
            name: [r[name] for r in record.states]
            for name in ("vx", "error_y", "error_psi", "r", "target_vx")
        }
    if group == COMMANDS:
        time = [r["application_time"] for r in record.applications]
        return time, {name: [r[name] for r in record.applications] for name in ("delta", "a_cmd")}
    plans = [plan for plan in record.optimizer if plan in record.requests]
    solve = [record.optimizer[plan]["observation"].get("solve_wall_s") for plan in plans]
    return [record.requests[plan]["t"] / replay.NS for plan in plans], {
        "solve": [value * 1000 if value is not None else None for value in solve],
        "preparation": [record.optimizer[plan]["preparation_wall_s"] * 1000 for plan in plans],
    }


def _signal_figure(records, group, by_progress, common):
    signals = SIGNALS[group]
    fig = make_subplots(rows=len(signals), cols=1, shared_xaxes=True, vertical_spacing=.045)
    for key, record in records.items():
        times, columns = _series(record, group)
        axis = _position_axis(record, times, by_progress)
        visible = _clip(axis, common)
        for row, (ylabel, signal) in enumerate(signals, 1):
            shape = "hv" if group == COMMANDS else "linear"
            fig.add_trace(go.Scattergl(
                x=axis[visible], y=np.asarray(columns[signal])[visible],
                name=archive.SOURCES[key].label, legendgroup=key, showlegend=row == 1,
                mode="lines", line=dict(color=COLORS[key], shape=shape),
            ), row=row, col=1)
            if signal == "vx":
                fig.add_trace(go.Scattergl(
                    x=axis[visible], y=np.asarray(columns["target_vx"])[visible],
                    name="Reference speed at sampled progress", legendgroup=key,
                    showlegend=key == archive.PAIR[0],
                    mode="lines", line=dict(color=COLORS[key], dash="dot", width=1),
                ), row=row, col=1)
            fig.update_yaxes(title_text=ylabel, row=row, col=1)
    fig.update_xaxes(title_text="Unwrapped progress [m]" if by_progress else "Native time [s]",
                     row=len(signals), col=1)
    fig.update_layout(template="plotly_dark", height=max(480, 165 * len(signals)))
    return fig


def render_comparison():
    st.subheader("HF-FINAL matched laps")
    st.caption(
        "One deterministic pair with the same gamma-1 reference, reset and frozen controller. "
        "The 0.251 ms crossing difference falls inside one 5 ms native interval."
    )
    same_axis = st.radio("Align on", ("Common time", "Common progress"), horizontal=True)
    groups = st.selectbox("Signals", [TRACK, *SIGNALS])
    by_progress = same_axis == "Common progress"
    try:
        with st.spinner("Opening the two recorded laps"):
            records = {key: archive.load(key) for key in archive.PAIR}
        common = _support(by_progress)
    except (OSError, EOFError, ValueError, KeyError) as error:
        _report_archive_error(error)
        return
    if groups == TRACK:
        fig = _track_figure(records, by_progress, common)
    else:
        fig = _signal_figure(records, groups, by_progress, common)
    st.plotly_chart(fig, key=f"archive-comparison-{groups}")
    if groups == TIMING:
        st.caption("Host wall measurements appear at the corresponding logical request times.")
    units = "m" if by_progress else "s"
    st.caption(f"Published common support {common['start']:.6f}–{common['finish']:.6f} {units}. "
               "Curves show samples on that support.")
    observed = common["rms_actual_state_delta"]
    st.caption(f"Aligned actual-to-actual RMS difference {observed[5]:.6f} m lateral · "
               f"{observed[2]:.6f} rad/s yaw rate.")
    with st.expander("Published performance and separate grip indicators", expanded=True):
        _show_metrics(archive.PAIR, records)
    with st.expander("Committed prediction versus plant truth"):
        for key in archive.PAIR:
            trace = archive.analysis()["traces"][key]["active_prediction_at_state_events"]
            yaw_rms = trace["rms_truth_minus_nominal"][2]
            st.caption(
                f"{archive.SOURCES[key].label} · yaw RMS {yaw_rms:.6f} rad/s "
                f"over {trace['samples']:,} recorded active-prediction samples."
            )
