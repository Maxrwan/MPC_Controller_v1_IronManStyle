"""Validated laboratory controls and optional notes."""

import json

import streamlit as st

from . import treatment_ui
from .weights import COST_LABELS, DESIGN_LABELS, EXPERIMENT, EXACT, baseline, parse


def settings(disabled, saved=None, generation=0):
    saved = saved or baseline()
    namespace = f"scenario-{generation}"
    mode = st.radio("Controller mode", [EXACT, EXPERIMENT], horizontal=True, disabled=disabled, index=int(saved["mode"] == EXPERIMENT),
                    key=f"{namespace}-mode", format_func=lambda mode: "Experimental" if mode == EXPERIMENT else mode)
    configuration = baseline(mode)
    if mode == EXPERIMENT:
        configuration["treatments"] = treatment_ui.edit(disabled, saved.get("treatments"), namespace)
        with st.expander("Experimental weights"):
            weight_key = f"{namespace}-weight-generation"
            generation = st.session_state.get(weight_key, 0)
            if st.button("Reset to M1 weights", disabled=disabled):
                generation += 1
                st.session_state[weight_key] = generation
            left, right = st.columns(2)
            with left:
                st.markdown("**NMPC objective multipliers [1]**")
                for key, label in COST_LABELS.items():
                    normal = configuration["nmpc"][key]
                    configuration["nmpc"][key] = st.number_input(
                        label, min_value=0.0 if key in ("terminal", "alpha_vy", "alpha_r") else 0.001,
                        max_value=100.0, value=float(saved["nmpc"][key] if generation == 0 else normal), step=0.1, format="%.4f",
                        help=f"Frozen M1 default {normal:g}. Multiplies the named objective component.",
                        key=f"{namespace}-nmpc-{key}-{generation}", disabled=disabled,
                    )
            with right:
                st.markdown("**TVLQR design scales**")
                for key, label in DESIGN_LABELS.items():
                    normal = configuration["tvlqr"][key]
                    configuration["tvlqr"][key] = st.number_input(
                        label, min_value=0.001, max_value=100.0, value=float(saved["tvlqr"][key] if generation == 0 else normal),
                        step=0.05, format="%.4f",
                        help=f"Frozen M1 default {normal:g}. The design weight is the inverse square of this scale.",
                        key=f"{namespace}-tvlqr-{key}-{generation}", disabled=disabled,
                    )
                _, design = parse({k: v for k, v in configuration.items() if k != "treatments"})
                q, r = design.weights()
                st.caption(f"Q diagonal {', '.join(f'{value:g}' for value in q.diagonal())} · "
                           f"R {r[0, 0]:g}. Order is lateral position, heading, lateral velocity, yaw rate.")
            st.caption("This mode builds an isolated local IPOPT problem and TVLQR gain schedule. "
                       "The run remains experimental after resetting to the M1 defaults.")
    invalid = None
    if mode == EXPERIMENT:
        try:
            parse(configuration)
            items = treatment_ui.summary(configuration)
            nominal = baseline()
            for group in ("nmpc", "tvlqr"):
                items += [f"{group.upper()} {key} {nominal[group][key]:g} → {v:g}"
                          for key, v in configuration[group].items() if nominal[group][key] != v]
            st.caption("Differences from exact M1 · " + (" · ".join(items) if items else "Baseline values"))
        except ValueError as error:
            invalid = str(error)
            st.error(invalid)
    with st.expander("Optional note for the next run"):
        hypothesis = st.text_input("Hypothesis or expected behavior", disabled=disabled, max_chars=800)
        changed = st.text_input("Changed parameter", disabled=disabled, max_chars=400)
    return configuration, {"hypothesis": hypothesis, "changed_parameter": changed}, invalid


def note_editor(folder, request):
    path = folder / "note.json"
    original = request.get("note", {})
    if path.is_file():
        original = json.loads(path.read_text())
    with st.expander("Experiment note"):
        with st.form(f"note-{folder.name}"):
            fields = {
                "hypothesis": st.text_area("Hypothesis or expected behavior", original.get("hypothesis", ""), max_chars=800),
                "changed_parameter": st.text_input("Changed parameter", original.get("changed_parameter", ""), max_chars=400),
                "observed": st.text_area("Observed result", original.get("observed", ""), max_chars=1200),
                "interpretation": st.text_area("Engineer’s interpretation", original.get("interpretation", ""), max_chars=1200),
            }
            if st.form_submit_button("Save note"):
                temporary = path.with_suffix(".tmp")
                temporary.write_text(json.dumps(fields, indent=2) + "\n")
                temporary.replace(path)
                st.success("Experiment note saved.")
