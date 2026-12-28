"""Unified Workbench for frozen M1 control, experimental plants and replay."""

import json
from threading import Lock
from time import monotonic

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from streamlit.components.v1 import declare_component

from tools.apex_workbench.lap import ui_theme
from tools.apex_workbench.m1_lab import (
    archive_ui,
    comparison,
    dynamics_ui,
    experiment_ui,
    jobs,
    microscope,
    replay,
    scenario_ui,
    unified_jobs,
    viewer_assets,
)
from tools.apex_workbench.m1_lab.sandbox import ASSETS, RESULTS, verify
from tools.apex_workbench.m1_lab.sid import ui as sid_ui
from tools.apex_workbench.m1_lab.weights import baseline

st.set_page_config(page_title="APEX Workbench · Unified laboratory", layout="wide")
ui_theme.install()
ui_theme.header()


@st.cache_resource
def admission():
    return verify()


@st.cache_resource
def replay_assets():
    return viewer_assets.build()


@st.cache_resource
def active_job():
    return {"lock": Lock(), "task": None}


def scratch(folder):
    records = st.session_state.setdefault("m1_records", {})
    if folder not in records:
        if len(records) >= 4:
            records.pop(next(iter(records)))
        records[folder] = replay.Recording(folder.name)
    return records[folder]


def run_requests():
    if not RESULTS.is_dir():
        return {}
    found = {}
    for path in sorted(RESULTS.iterdir(), reverse=True):
        request = path / "request.json"
        if not path.is_dir() or path.is_symlink() or not request.is_file():
            continue
        data = json.loads(request.read_text())
        data.setdefault("configuration", baseline())
        data["mode"] = data["configuration"]["mode"]
        found[path.name] = data
    return found


def load_run(name):
    folder = RESULTS / name
    record = scratch(folder)
    record.tail(folder / "journal.jsonl")
    return record


def figure(recording):
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True)
    for label, rows, x, y, index in (
        ("Planning lateral error [m]", recording.states, "time", "error_y", 1),
        ("Nominal δ [rad]", recording.proposals, "time", "nominal_delta", 2),
        ("Unconstrained desired δ [rad]", recording.proposals, "time", "desired_delta", 2),
        ("Proposed δ [rad]", recording.proposals, "time", "requested_delta", 2),
        ("Applied δ [rad]", recording.applications, "application_time", "delta", 2),
        ("Peak combined utilization of recorded contacts [1]", recording.states, "time", "max_utilization", 3),
    ):
        xv, yv = [], []
        for row in rows:
            if row.get("jump_before") and xv:
                xv.append(row[x])
                yv.append(None)
            xv.append(row[x])
            yv.append(row[y])
        fig.add_trace(go.Scatter(
            name=label, x=xv, y=yv, mode="lines",
            line_shape="hv" if index == 2 else "linear",
        ), row=index, col=1)
    fig.update_layout(template="plotly_dark", height=750, title="Recorded experiment")
    fig.update_xaxes(title_text="Simulated time [s]", row=3)
    return fig


def retain(folder, recording):
    manifest = folder / "retained.json"
    if manifest.exists():
        return
    fig = figure(recording)
    fig.write_html(folder / "plots.html", include_plotlyjs=True)
    manifest.write_text(json.dumps(
        dict(evidence="RETAINED", summary=recording.summary, worker_wall_s=recording.worker_wall_s,
             disposition=recording.stop, journal="journal.jsonl", configuration="request.json",
             plots="plots.html"), indent=2
    ))


try:
    policy = admission()
except (OSError, ValueError) as error:
    st.error(f"M1 installation unavailable. {error}")
    st.stop()

ui_theme.heading("UNIFIED ENGINEERING LABORATORY", "APEX Control 1.0.1")
mode = st.segmented_control(
    "Laboratory", ["Simulation", "Archived experiments", "Compare runs", "M1 histories", "System Identification"],
    default="Simulation", selection_mode="single", required=True,
)
component = declare_component("apex_wb_w1_journal", path=replay_assets().name)
with st.expander("Source, experimental scope and limits"):
    st.markdown(
         "Exact frozen M1 control or an isolated experimental controller session. The independent "
        "plant uses the exact-native simulation interface. Local execution uses the explicit CasADi/IPOPT backend. "
        "Solver wall time, synthetic completion visibility and browser playback use separate clocks. "
        "SCRATCH is disposable. Save a finished run to mark it RETAINED. "
        "QUALIFIED requires a separate reviewed scientific protocol."
    )
    st.json(policy, expanded=False)
    st.caption("SIRL is disabled. Exact M1 settings are fixed. Experimental changes use a separately identified session.")

if mode == "M1 histories":
    source, point = st.columns(2)
    label = source.selectbox("Retained M1 history", list(replay.HISTORIES))
    anchor = point.selectbox("Inspect", ["Beginning", "Startup activation", "Plan 29 stitch"])
    stem = replay.HISTORIES[label]
    with st.spinner("Loading original native observations"):
        record = replay.history(stem)
    index = None
    if anchor != "Beginning":
        index = next(
            i for i, row in enumerate(record.events)
            if (row["kind"] == "activation" and row["active"] == (1 if anchor == "Startup activation" else 29))
            or (anchor == "Plan 29 stitch" and stem == "failed" and row["kind"] == "failure")
        )
        row = record.events[index]["raw"]
        if "actual_error" in row:
            st.caption(
                f"Activation truth minus nominal · progress {row['actual_error'][4]:+.6f} m "
                f"· lateral {row['actual_error'][5]:+.6f} m"
            )
        else:
            st.warning("At 4.390 s, the original run rejected plan 29 on activation state mismatch.")
    component(valid=True, payload=record.payload(label), epoch=f"{stem}-{anchor}", seek_event=index,
              key=f"m1-history-{stem}-{anchor}")
    a, b = st.columns(2)
    a.download_button("Download original journal", (ASSETS / f"{stem}.jsonl.gz").read_bytes(),
                      file_name=f"m1-{stem}.jsonl.gz", mime="application/gzip")
    trace = "corrected-prefix" if stem == "accepted" else "failed-tracking"
    b.download_button("Download startup tracker trace", (ASSETS / f"{trace}.jsonl.gz").read_bytes(),
                      file_name=f"{trace}.jsonl.gz", mime="application/gzip")
elif mode == "System Identification":
    sid_ui.render(active_job())
elif mode == "Archived experiments":
    archive_ui.render_archive(component, dynamics=dynamics_ui.render)
elif mode == "Compare runs":
    source = st.radio("Comparison source", ["HF-FINAL paired laps", "Scratch and retained runs"], horizontal=True)
    if source == "HF-FINAL paired laps":
        archive_ui.render_comparison()
    else:
        comparison.view(run_requests(), load_run)
elif mode == "Simulation":
    @st.fragment(run_every=0.75)
    def live():
        running = active_job()
        task = running.get("task")
        process = task[1] if task else None
        busy = process is not None and process.poll() is None
        sid_active = sid_ui.active(running.get("sid_task"))
        if sid_active:
            st.info("A System Identification worker is active.")
        scenario, configuration, note, seconds, paused, snapshot = scenario_ui.render(busy or sid_active)
        if st.button("Start scratch experiment", type="primary", disabled=busy or sid_active or snapshot is None):
            try:
                with running["lock"]:
                    if not sid_ui.active(running["task"]) and not sid_ui.active(running.get("sid_task")):
                        running["task"] = unified_jobs.start(
                            seconds, configuration, note, scenario=scenario, start_paused=paused,
                        )
                    task = running["task"]
            except (ValueError, OSError, RuntimeError, ImportError) as error:
                st.error(f"Experiment could not start. {error}")
            if task is not None:
                folder, process, _ = task
                busy = process.poll() is None
        if busy:
            folder, _, started = task
            current_action = (folder / "action").read_text().split()
            command = current_action[0]
            pause, resume, step, cancel = st.columns(4)
            if pause.button("Pause worker", disabled=command != "run"):
                jobs.action(folder, "pause")
            if resume.button("Resume worker", disabled=command not in ("pause", "step")):
                jobs.action(folder, "run")
            if step.button("Single simulation step", disabled=command not in ("pause", "step")):
                jobs.action(folder, "step")
            if cancel.button("Stop worker", disabled=command == "cancel"):
                jobs.action(folder, "cancel")
            receipt_path = folder / "boundary.json"
            if receipt_path.is_file():
                receipt = json.loads(receipt_path.read_text())
                if receipt["action"] == current_action:
                    st.caption(f"Scheduler reached {receipt['native_ns']/1e9:.9f} simulated s. "
                               "Samples show the most recent processed boundary.")
            st.caption(f"Worker request {command} · {monotonic()-started:.1f} wall s / 180 s · "
                       "One step permits one scheduler boundary iteration, including any due native events and plant advancement to the next boundary.")
        requests = run_requests()
        candidates = list(requests)
        if not candidates:
            st.info("Start a transient to watch the frozen controller drive the synthetic plant.")
            return
        name = task[0].name if busy else st.selectbox(
            "Scratch and retained runs", candidates,
            format_func=lambda key: (
                f"{'WB-M3 treatment' if requests[key]['configuration'].get('treatments') else requests[key]['mode']}"
                f" · {requests[key].get('scenario', {}).get('plant_id', 'V2')} · {key}"
            ),
        )
        folder = RESULTS / name
        record = load_run(name)
        running_this = busy and folder == task[0]
        if not running_this and folder == (task[0] if task else None) and process.returncode:
            st.error(f"Worker exited with status {process.returncode}. See the worker log.")
        if not record.states:
            st.info("Waiting for the initial plant state." if running_this else "No native state recorded.")
        else:
            saved = (folder / "retained.json").exists()
            with st.expander("Run summary", expanded=not running_this):
                st.json(record.summary or {"disposition": record.stop}, expanded=False)
                if record.worker_wall_s is not None:
                    st.caption(f"Worker wall time {record.worker_wall_s:.2f} s")
            pacing = st.radio(
                "Visualization", ["Follow latest state", "Play at 1× simulated time"],
                horizontal=True, key=f"m1-pacing-{name}",
            ) if running_this else None
            request = requests[name]
            experiment_label = "WB-M3 treatment" if request["configuration"].get("treatments") else request["mode"]
            plant = request.get("scenario", {}).get("plant_id", "V2")
            if request.get("scenario", {}).get("plant_overrides"):
                plant += " · edited preset"
            label = f"{'RETAINED' if saved else 'SCRATCH'} · {plant} · {experiment_label}"
            with st.expander("Recorded configuration and graph identity"):
                st.json({"configuration": request["configuration"], "scenario": request.get("scenario"),
                         "graph_sha256": (record.initial or {}).get("graph_sha256"),
                         "backend": request["policy"]["backend"],
                         "effective_vehicles": (record.initial or {}).get("effective_vehicles"),
                         "plant_register": (record.initial or {}).get("plant_register"),
                         "effective_treatments": (record.initial or {}).get("effective_treatments"),
                         "timing_source": (record.initial or {}).get("timing_source"),
                         "planning_sha256": (record.initial or {}).get("planning_sha256")})
            selected = component(valid=True, payload=record.payload(label), epoch=f"{name}-{saved}-{pacing}",
                      live=running_this and pacing == "Follow latest state",
                      paced=running_this and pacing == "Play at 1× simulated time",
                      key=f"m1-scratch-{name}")
            dynamics_ui.render(record, selected, name)
            if not running_this:
                microscope.panel(record, selected, name)
                microscope.evolution(record, name)
                experiment_ui.note_editor(folder, request)
                if request.get("scenario") and st.button("Reopen this configuration", key=f"{name}-reopen"):
                    st.session_state["wb-w1-snapshot"] = scenario_ui.encode(
                        request["scenario"], request["configuration"], request["stop_ns"]/1e9,
                        request.get("start_paused", False),
                    )
                    st.session_state["wb-w1-generation"] = st.session_state.get("wb-w1-generation", 0) + 1
                    st.rerun(scope="fragment")
            if not running_this and (record.worker_wall_s is not None or
                                     (folder / "journal.jsonl").is_file()):
                if st.button("Save as retained", disabled=saved):
                    retain(folder, record)
                    st.rerun(scope="fragment")
                st.download_button("Download native journal", (folder / "journal.jsonl").read_bytes(),
                                   file_name="m1-journal.jsonl")
                if saved:
                    st.download_button("Download synchronized plots", (folder / "plots.html").read_bytes(),
                                       file_name="m1-plots.html", mime="text/html")
        log = folder / "worker.log"
        if log.exists() and not running_this:
            with st.expander("Worker log"):
                st.code(log.read_text(errors="replace")[-4000:])

    live()
