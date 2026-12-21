"""System Identification workspace and manual worker controls."""

import json
from time import monotonic

import streamlit as st

from .. import jobs as racing
from . import data, estimate, jobs, maneuvers, model, panels

DEMOS = ("Noise-free axle stiffness", "Low-slip grip and shape", "Noisy held-out validation")


def read(path):
    return json.loads(path.read_text()) if path.is_file() else None


def values(label, initial, key, disabled):
    result = {}
    with st.expander(label):
        columns = st.columns(2)
        for index, (name, (lo, hi, unit, help_text)) in enumerate(model.PARAMETERS.items()):
            result[name] = columns[index % 2].number_input(
                f"{name} [{unit}]", float(lo), float(hi), float(initial[name]),
                step=0.001 if initial[name] < 2 else 0.5, format="%.5f", help=help_text,
                key=f"{key}-{name}", disabled=disabled,
            )
    return result


def maneuver_editor(role, defaults, key, disabled):
    specs = []
    with st.expander(f"{role.title()} maneuvers", expanded=role == "training"):
        count = st.number_input(f"Number of {role} maneuvers", 1, 4, len(defaults),
                                key=f"{key}-{role}-count", disabled=disabled)
        for i in range(count):
            base = defaults[i] if i < len(defaults) else maneuvers.make(maneuvers.TEMPLATES[1], 2.5+i/5)
            left, middle, right = st.columns([2, 1, 1])
            token = f"{key}-{role}-{i}"
            kind = left.selectbox(f"{role.title()} {i+1} excitation", maneuvers.TEMPLATES,
                                  index=maneuvers.TEMPLATES.index(base["kind"]), key=token, disabled=disabled)
            vx = middle.number_input("Initial vx [m/s]", 0.5, 6., float(base["speed"]),
                                     key=f"{token}-vx", disabled=disabled)
            time = right.number_input("Duration [s]", 0.4, 10., float(base["duration"]), step=0.2,
                                      key=f"{token}-duration", disabled=disabled)
            left, right = st.columns(2)
            steer = left.number_input("Steering amplitude [rad]", -0.4, 0.4, float(base["steering"]),
                                      step=0.01, format="%.4f", key=f"{token}-steer", disabled=disabled)
            accel = right.number_input("Accel/brake magnitude [m/s²]", 0., 2., float(base["longitudinal"]),
                                       step=0.05, key=f"{token}-accel", disabled=disabled)
            specs.append(maneuvers.make(kind, vx, time, steer, accel))
    return specs


def import_editor(disabled):
    st.caption("Upload one CSV and one versioned metadata JSON for each whole maneuver. "
               "Required inputs are calibrated applied road-wheel steering and body-x tire force per mass. "
               "Missing optional values can stay blank. Unresolved calibration or hold coverage makes fitting unavailable.")
    example = data.metadata("Independent test", "training", source="Replace with source identifier",
                            calibration="Replace with calibration identity", initial=[2.,0.,0.,0.,0.,0.])
    example["input_history_complete"] = False
    st.download_button("Download observation metadata template", json.dumps(example, indent=2),
                       "observation-metadata.json", mime="application/json", on_click="ignore")
    group = {"training": [], "validation": []}
    valid = True
    for role in group:
        with st.expander(f"{role.title()} CSV inputs", expanded=True):
            count = st.number_input(f"Number of {role} recordings", 1, 4, 1, key=f"sid-{role}-import-count")
            for i in range(count):
                a, b = st.columns(2)
                csv = a.file_uploader(f"{role.title()} {i+1} observation CSV", type="csv",
                                      key=f"sid-{role}-{i}-csv", disabled=disabled)
                meta = b.file_uploader(f"{role.title()} {i+1} metadata JSON", type="json",
                                       key=f"sid-{role}-{i}-meta", disabled=disabled)
                if csv is None or meta is None:
                    valid = False
                    continue
                try:
                    if csv.size > 2_000_000 or meta.size > 24_000:
                        raise ValueError("Upload exceeds the per-maneuver data or metadata budget")
                    declaration = json.loads(meta.getvalue())
                    if not isinstance(declaration, dict) or declaration.get("role") != role:
                        raise ValueError(f"Metadata must declare role {role}")
                    record = data.load_csv(csv.getvalue().decode("utf-8-sig"), declaration)
                    group[role].append(record)
                    st.caption(f"{record['meta']['maneuver']} · {len(record['time_s'])} rows · "
                               f"{record['time_s'][-1]:.3f} s · {record['sha256'][:12]}")
                except (ValueError, TypeError, AttributeError) as error:
                    valid = False
                    st.error(f"Import unavailable · {error}")
    return group if valid else None


def setup(disabled):
    st.caption("Start with independently known mass, geometry, CG height and yaw inertia. "
               "Small-slip steering informs stiffness. Friction and shape need stronger lateral and combined excitation. "
               "Use a separate full maneuver for validation.")
    source = st.radio("Observation source", ["Synthetic", "Imported"], horizontal=True, disabled=disabled)
    demo = st.selectbox("Synthetic starting case", DEMOS, disabled=disabled) if source == "Synthetic" else DEMOS[0]
    seed = maneuvers.demonstration(demo)
    key = f"sid:{source}:{demo}"
    answer = {"source": source}
    if source == "Synthetic":
        answer["truth"] = values("Synthetic truth configuration", seed["truth"], f"{key}-truth", disabled)
        answer["maneuvers"] = {role: maneuver_editor(role, seed["maneuvers"][role], key, disabled)
                                for role in ("training", "validation")}
        with st.expander("Observation imperfections"):
            initial = seed["noise"]
            noisy = st.number_input("Noise σ multiplier", 0., 3., float(initial["sigma_scale"]), step=0.05,
                                    key=f"{key}-noise", disabled=disabled)
            random_seed = st.number_input("Seed", 0, 2**32-1, initial["seed"], key=f"{key}-seed", disabled=disabled)
            channel = st.selectbox("Bias channel", list(data.FIT_CHANNELS), key=f"{key}-channel", disabled=disabled)
            bias = st.number_input(f"Signed bias [{data.FIT_CHANNELS[channel]}]", -2., 2., 0., step=0.01,
                                   key=f"{key}-bias-{channel}", disabled=disabled)
            answer["noise"] = dict(sigma_scale=noisy, seed=random_seed, bias=bias, bias_channel=channel)
    else:
        answer["recordings"] = import_editor(disabled)
    initial = values("Candidate initial and fixed parameters", seed["fit"]["initial"], f"{key}-candidate", disabled)
    selected = st.multiselect("Adjustable parameters · all others stay fixed", list(model.ADJUSTABLE),
                              default=seed["fit"]["selected"], max_selections=4, key=f"{key}-fit", disabled=disabled)
    channels = st.multiselect("Fitted observations", list(data.FIT_CHANNELS), default=seed["fit"]["channels"],
                              key=f"{key}-responses", disabled=disabled)
    if "body_ax" in channels:
        st.caption("V2 body-x CG acceleration follows the normalized applied input by construction. "
                   "Its residual checks input consistency and carries little tire-parameter information.")
    bounds, sigma = {}, {}
    with st.expander("Fitting bounds and observation uncertainty"):
        for name in selected:
            lo, hi, unit, _ = model.ADJUSTABLE[name]
            a, b = st.columns(2)
            lower = a.number_input(f"{name} lower [{unit}]", float(lo), float(hi), float(lo),
                                   format="%.5f", key=f"{key}-{name}-low", disabled=disabled)
            upper = b.number_input(f"{name} upper [{unit}]", float(lo), float(hi), float(hi),
                                   format="%.5f", key=f"{key}-{name}-high", disabled=disabled)
            bounds[name] = [lower, upper]
        for name in channels:
            sigma[name] = st.number_input(f"{name} residual scale [{data.FIT_CHANNELS[name]}]",
                                          0.00001, 10., data.SIGMA[name], format="%.5f",
                                          key=f"{key}-{name}-sigma", disabled=disabled)
    answer["fit"] = dict(initial=initial, selected=selected, bounds=bounds, channels=channels, sigma=sigma)
    answer["note"] = st.text_input("Optional case note", max_chars=500, key=f"{key}-note", disabled=disabled)
    try:
        estimate.validate(answer["fit"])
        if source == "Imported":
            if answer["recordings"] is None:
                return None
            data.bundle(answer["recordings"]["training"], answer["recordings"]["validation"], channels)
        else:
            for group in answer["maneuvers"].values():
                for spec in group:
                    maneuvers.schedule(spec)
    except ValueError as error:
        st.warning(str(error))
        return None
    return answer


def active(task):
    return task is not None and task[1].poll() is None


@st.cache_data(max_entries=12, show_spinner=False)
def completed(path):
    return read(path/"report.json"), read(path/"synthetic_diagnostic.json")


def render(shared):
    st.subheader("System Identification")
    st.caption("Offline V2 output-error fitting with fixed applied-input histories. "
               "SCRATCH runs can be saved as RETAINED. QUALIFIED needs its own review and acceptance protocol.")

    polling = active(shared.get("sid_task")) or active(shared.get("task"))

    @st.fragment(run_every=1.0 if polling else None)
    def laboratory():
        running = shared.get("sid_task")
        racing_active = active(shared.get("task"))
        busy = active(running)
        if polling and not (busy or racing_active):
            st.rerun()
        if racing_active:
            st.info("A racing scratch worker is active. Wait for it to stop before starting identification.")
        page = st.segmented_control("Identification workflow", ["Configure case", "Inspect runs"], default="Configure case")
        if page == "Configure case":
            specification = setup(busy or racing_active)
            if st.button("Start offline identification", type="primary",
                         disabled=busy or racing_active or specification is None):
                with shared["lock"]:
                    if not active(shared.get("task")) and not active(shared.get("sid_task")):
                        try:
                            shared["sid_task"] = running = jobs.start(specification)
                        except (OSError, ValueError) as error:
                            st.error(str(error))
                    busy = active(shared.get("sid_task"))
                if busy:
                    st.rerun()
        if busy:
            folder, _, launched = running
            progress = read(folder/"progress.json") or {}
            st.info(f"{progress.get('activity', 'Starting isolated SID worker')} · {monotonic()-launched:.1f} wall s")
            if st.button("Cancel identification"):
                racing.action(folder, "cancel")
        if page != "Inspect runs":
            return
        candidates = sorted((p for p in jobs.SID_RESULTS.iterdir() if p.is_dir() and not p.is_symlink()),
                            reverse=True) if jobs.SID_RESULTS.is_dir() else []
        if not candidates:
            st.info("A finished or interrupted SID case will appear here.")
            return
        def label(path):
            payload = read(path/"request.json") or {}
            request = payload.get("request", {})
            status = read(path/"status.json") or {}
            note = request.get("note") or request.get("source", "SID case")
            return f'{path.name} · {note} · {status.get("disposition", "Pending")}'
        folder = st.selectbox("SID recording", candidates, format_func=label)
        if busy and running[0] == folder:
            return
        status = read(folder/"status.json")
        if status:
            st.caption(f"{status['disposition']} · {status['worker_wall_s']:.2f} worker wall s")
        report, truth = completed(folder)
        if report is None:
            st.warning((status or {}).get("reason") or (status or {}).get("disposition", "No completed report"))
            if status and status.get("failure"):
                st.json(status["failure"])
                st.caption("Retained synthetic prefix is available as V2 diagnostic output. It was not fitted.")
            if (folder/"synthetic_diagnostic.json").is_file():
                st.download_button("Download synthetic diagnostic prefix",
                                   (folder/"synthetic_diagnostic.json").read_bytes(), "sid-partial.json")
            if (folder/"worker.log").is_file():
                with st.expander("Worker log"):
                    st.code((folder/"worker.log").read_text(errors="replace")[-3000:])
            return
        manifest = folder/"retained.json"
        st.caption("RETAINED" if manifest.is_file() else "SCRATCH")
        candidate = panels.fit_view(report, truth)
        info = json.dumps(candidate, indent=2, allow_nan=False)
        if st.button("Save as retained", disabled=manifest.is_file()):
            (folder/"candidate.json").write_text(info)
            manifest.write_text(json.dumps(dict(evidence="RETAINED", dataset=report["dataset_sha256"],
                                                artifacts=["request.json","observations.json","fit.json",
                                                           "report.json","candidate.json"]), indent=2))
            st.rerun(scope="fragment")
        st.download_button("Export experimental candidate", info, "apex-sid-candidate.json",
                           "application/json", on_click="ignore")

    laboratory()
