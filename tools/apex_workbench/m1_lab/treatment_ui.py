"""Workbench controls for the validated synthetic treatment registry."""

import streamlit as st

from .treatments import (
    CHANNELS,
    DISTURBANCE_MODES,
    PHYSICAL,
    PHYSICS_MODES,
    PRESETS,
    TIMING_MODES,
    baseline_values,
    defaults,
    pi_source,
    settings,
    vehicle,
)


def summary(configuration):
    base = baseline_values()
    treatment = settings(configuration)
    changed = [f"{name} {base[name]:g} → {value:g}" for name, value in treatment["physics"]["values"].items()
               if base[name] != value]
    items = [f"{treatment['physics']['mode']} · {', '.join(changed)}"] if changed else []
    disturbance = treatment["disturbance"]
    if disturbance["mode"] != DISTURBANCE_MODES[0]:
        token = "s" if disturbance["trigger"] == "time" else "m"
        suffix = f", seed {disturbance['seed']}" if disturbance["mode"] == DISTURBANCE_MODES[3] else ""
        duration = f", duration {disturbance['duration_s']:g} s" if disturbance.get("duration_s") else ""
        items.append(f"{disturbance['mode']} · {disturbance['channel']} {disturbance['magnitude']:+g} "
                     f"{CHANNELS[disturbance['channel']][1]} at {disturbance['at']:g} {token}{duration}{suffix}")
    timing = treatment["timing"]
    if timing["mode"] != TIMING_MODES[0]:
        suffix = f" · {', '.join(f'{v:g}' for v in timing['ms'])} ms" if "ms" in timing else ""
        items.append(timing["mode"] + suffix)
    return items


def edit(disabled, saved=None, namespace="m3"):
    controls = defaults()
    if saved:
        controls.update(saved)
    reset_key, preset_key, clear_key = (f"{namespace}-{suffix}" for suffix in ("reset", "preset", "clear"))
    with st.expander("Vehicle, disturbances and timing", expanded=True):
        preset, reset = st.columns([3, 1])
        name = preset.selectbox("Exploratory preset", ["Custom", *PRESETS], key=preset_key+"-widget", disabled=disabled)
        revision = st.session_state.get(reset_key, 0)
        if reset.button("Reset treatments to M1", disabled=disabled):
            revision += 1
            st.session_state[reset_key] = revision
            st.session_state[clear_key] = name
        # A different preset provides defaults in a fresh control namespace.
        if name != st.session_state.get(preset_key):
            st.session_state[preset_key] = name
            st.session_state.pop(clear_key, None)
            revision += 1
            st.session_state[reset_key] = revision
        if name != st.session_state.get(clear_key):
            controls |= PRESETS.get(name, {})
        else:
            controls = defaults()
        key = f"{namespace}-m3-{revision}"
        physical, disturbance, timing = st.tabs(
            ["Model and plant", "Disturbance", "Preparation timing"], key="m3-treatment-tabs", on_change="rerun"
        )
        with physical:
            prior = controls["physics"]
            mode = st.radio("Physical variation", PHYSICS_MODES, index=PHYSICS_MODES.index(prior["mode"]),
                            key=f"{key}-physical-mode", disabled=disabled)
            st.caption("The shared track and offline Planning reference stay fixed. V2 recomputes axle loads, "
                       "load transfer and the tire shape factor. Controller edits also rebuild the NLP, "
                       "terminal design, startup predictor, TVLQR Jacobians and eligibility.")
            base = baseline_values()
            registry = vehicle()[2]["parameters"]
            col = st.columns(2)
            changes = {}
            for i, (field, meaning) in enumerate(PHYSICAL.items()):
                entry = registry[field]
                low, high = entry["range"]
                value = col[i % 2].number_input(
                    f"{field} [{entry['unit']}]", min_value=float(low), max_value=float(high),
                    value=float(prior["values"].get(field, base[field])), step=0.001 if base[field] < 1 else 0.1,
                    format="%.5f", help=f"{meaning} Frozen M1 default {base[field]:g}.",
                    key=f"{key}-{field}", disabled=disabled,
                )
                if value != base[field]:
                    changes[field] = value
            controls["physics"] = {"mode": mode, "values": changes}
        with disturbance:
            prior = controls["disturbance"]
            kind = st.radio("Disturbance", DISTURBANCE_MODES, index=DISTURBANCE_MODES.index(prior["mode"]),
                            key=f"{key}-disturbance-mode", disabled=disabled)
            if kind != DISTURBANCE_MODES[0]:
                choices = list(CHANNELS)
                channel = st.selectbox("Canonical state channel", choices,
                    index=choices.index(prior.get("channel", "e_y")), key=f"{key}-channel", disabled=disabled)
                _, unit, bound = CHANNELS[channel]
                noise = kind == DISTURBANCE_MODES[3]
                direct = kind == DISTURBANCE_MODES[1]
                amplitude = st.number_input(
                    f"{'Noise σ' if noise else 'Signed offset'} [{unit}]",
                    min_value=0.0 if noise else -bound, max_value=bound,
                    value=float(prior.get("magnitude", 0.04)), step=0.01, format="%.5f",
                    key=f"{key}-{channel}-amplitude-{kind}", disabled=disabled,
                )
                trigger = st.radio("Trigger", ["time", "progress"], horizontal=True, index=int(prior.get("trigger") == "progress"), key=f"{key}-trigger",
                                   disabled=disabled, format_func=lambda k: ("Simulated time" if k=="time" else
                                                                              "Unwrapped progress"))
                at = st.number_input("Trigger time [s]" if trigger == "time" else "Trigger progress [m]",
                    min_value=0.0, max_value=40.0 if trigger == "time" else 1000.0,
                    value=float(prior.get("at", 0.7)), step=0.01, format="%.4f",
                    key=f"{key}-{trigger}-threshold", disabled=disabled)
                spec = dict(mode=kind, channel=channel, magnitude=amplitude, trigger=trigger, at=at)
                if direct:
                    st.caption("A one-shot state kick changes plant state before native gates and sampling. "
                               "This treatment does not model a force or moment.")
                else:
                    spec["duration_s"] = st.number_input("Observation duration [s] · zero gives one sample",
                        0.0, 5.0, float(prior.get("duration_s", 0.0)), step=0.05, key=f"{key}-duration", disabled=disabled)
                    st.caption("Observation treatments alter the feedback sample only. "
                               "Triggering uses the first eligible native 100 Hz sample.")
                if noise:
                    spec["seed"] = st.number_input("Random seed", 0, 2**32-1, prior.get("seed", 1),
                                                   key=f"{key}-seed", disabled=disabled)
                    st.caption("Independent seeded Gaussian draws are clipped to ±3σ.")
                if trigger == "progress":
                    st.caption("Triggers at the first eligible native sample or event at or above the requested progress.")
                controls["disturbance"] = spec
            else:
                controls["disturbance"] = {"mode": kind}
        with timing:
            prior = controls["timing"]
            kind = st.radio("Logical availability", TIMING_MODES, index=TIMING_MODES.index(prior["mode"]),
                            key=f"{key}-timing-mode", disabled=disabled)
            controls["timing"] = {"mode": kind}
            if kind == TIMING_MODES[1]:
                duration = st.number_input("Synthetic preparation [ms]", 1.0, 500.0,
                    float(prior.get("ms", [155])[0]), step=1.0, key=f"{key}-timing-ms", disabled=disabled)
                controls["timing"]["ms"] = [duration]
            if kind == TIMING_MODES[2]:
                values = st.text_input("Ordered preparation durations [ms], separated by commas",
                    ", ".join(str(v) for v in prior.get("ms", [143, 155, 140])), max_chars=2200, key=f"{key}-timing-sequence", disabled=disabled)
                try:
                    controls["timing"]["ms"] = [float(value.strip()) for value in values.split(",")]
                except ValueError:
                    controls["timing"]["ms"] = []
                st.caption("The first value applies at startup. The sequence continues in order and cycles when exhausted.")
            if kind == TIMING_MODES[3]:
                data = pi_source()["provenance"]
                st.caption(f"{data['samples']} ordered Pi preparation-readiness records from {data['member']}. "
                           "Uses M1’s 143 ms startup fixture. Recurring samples are reused only if exhausted.")
            st.caption("Logical availability controls visibility only. The host solver wall clock is measured separately. "
                       "ASAP release and the frozen 100 Hz TVLQR schedule remain in force.")
    return controls
