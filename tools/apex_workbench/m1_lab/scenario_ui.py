"""Editable scenario snapshots for the unified laboratory."""

import hashlib
import json
from math import isfinite

import streamlit as st

from . import experiment_ui, unified_configuration
from .weights import baseline

PLANTS = {
    "V2": "V2 bicycle",
    "C2-FINAL": "C2-FINAL · open AWD synthetic reference",
    "C2-OPEN": "C2-OPEN · open AWD differential isolation",
    "C2-SPOOL": "C2-SPOOL · historically unsuccessful locked AWD stress case",
}
REFERENCES = {"gamma-1": "HF-FINAL matched gamma-1", "frozen-m1": "Frozen M1 Planning reference"}
INITIAL = ("vx [m/s]", "vy [m/s]", "r [rad/s]", "eψ [rad]", "Unwrapped s [m]", "ey [m]")
SCHEMA = "apex-workbench/wb-w1-scenario/1"


def encode(scenario, configuration, seconds, start_paused):
    value = dict(
        schema=SCHEMA,
        plant_and_execution=scenario,
        controller=configuration,
        simulated_seconds=seconds,
        start_paused=start_paused,
    )
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return value | {"sha256": hashlib.sha256(payload).hexdigest()}


def decode(contents):
    value = json.loads(contents)
    keys = {
        "schema",
        "plant_and_execution",
        "controller",
        "simulated_seconds",
        "start_paused",
        "sha256",
    }
    if not isinstance(value, dict) or value.keys() != keys or value["schema"] != SCHEMA:
        raise ValueError("Unrecognized Workbench scenario format.")
    seconds, paused = value["simulated_seconds"], value["start_paused"]
    if type(seconds) not in (float, int) or not isfinite(seconds) or not 0.25 <= seconds <= 40:
        raise ValueError("Scenario duration must be between 0.25 and 40 simulated seconds.")
    if type(paused) is not bool:
        raise ValueError("Scenario start-paused setting must be a Boolean.")
    settings, controller = value["plant_and_execution"], value["controller"]
    if not isinstance(settings, dict) or not isinstance(controller, dict):
        raise ValueError("Scenario must include plant and controller settings.")
    expected = baseline()
    groups = expected.keys()
    if controller.keys() not in (groups, groups | {"treatments"}) or any(
        not isinstance(controller[group], dict)
        or controller[group].keys() != expected[group].keys()
        for group in ("nmpc", "tvlqr")
    ):
        raise ValueError("Scenario requires complete NMPC and TVLQR parameter groups.")
    if value["sha256"] != encode(settings, controller, seconds, paused)["sha256"]:
        raise ValueError("Scenario checksum does not match its settings.")
    unified_configuration.validate_scenario(settings, controller)
    return value


def render(disabled):
    state = st.session_state
    with st.expander("Save or reopen a scenario"):
        upload = st.file_uploader(
            "Scenario JSON", type="json", disabled=disabled, key="scenario-upload"
        )
        if st.button("Reopen scenario", disabled=disabled or upload is None):
            try:
                state["wb-w1-snapshot"] = decode(upload.getvalue())
                state["wb-w1-generation"] = state.get("wb-w1-generation", 0) + 1
            except (ValueError, KeyError, TypeError, RuntimeError, ImportError) as error:
                st.error(f"Scenario could not be reopened. {error}")
        if st.button("Restore Workbench defaults", disabled=disabled):
            state.pop("wb-w1-snapshot", None)
            state["wb-w1-generation"] = state.get("wb-w1-generation", 0) + 1
        export = st.empty()

    loaded = state.get("wb-w1-snapshot", {})
    saved = loaded.get("plant_and_execution", {})
    generation = state.get("wb-w1-generation", 0)
    left, right = st.columns(2)
    plant = left.selectbox(
        "Simulated plant",
        PLANTS,
        format_func=PLANTS.get,
        index=list(PLANTS).index(saved.get("plant_id", "V2")),
        key=f"plant-{generation}",
        disabled=disabled,
    )
    refs = list(REFERENCES) if plant == "V2" else ["gamma-1"]
    default_ref = (
        saved.get("reference_id", "gamma-1") if saved.get("plant_id", "V2") == plant else "gamma-1"
    )
    reference = right.selectbox(
        "Planning reference",
        refs,
        format_func=REFERENCES.get,
        index=refs.index(default_ref),
        key=f"reference-{generation}-{plant}",
        disabled=disabled,
    )
    if plant == "C2-SPOOL":
        st.warning(
            "C2-SPOOL historically stopped at activation. It is available as a synthetic stress case."
        )
    parameters = {}
    invalid = None
    with st.expander("Simulated plant parameters"):
        st.caption(
            "Edits apply at the next experiment boundary. C2 runs use the pinned SlipX Mode A force interface."
        )
        reset = f"plant-reset-{generation}-{plant}"
        if st.button("Restore selected plant preset", key=f"{reset}-button", disabled=disabled):
            state[reset] = state.get(reset, 0) + 1
        revision = state.get(reset, 0)
        try:
            fields = unified_configuration.plant_preset(plant)
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            fields = {}
            invalid = str(error)
            st.error(invalid)
        defaults = (
            saved.get("plant_overrides", {})
            if saved.get("plant_id") == plant and revision == 0
            else {}
        )
        columns = st.columns(2)
        for i, (name, field) in enumerate(fields.items()):
            col = columns[i % 2]
            title = field["label"] + (f" [{field['unit']}]" if field.get("unit") else "")
            normal = field["value"]
            value = defaults.get(name, normal)
            widget = f"{reset}-{revision}-{name}"
            if field.get("readonly"):
                if name != "wheelbase":
                    col.caption(f"{title} · {normal}")
                continue
            if "choices" in field:
                choices = list(field["choices"])
                value = col.selectbox(
                    title,
                    choices,
                    choices.index(value),
                    key=widget,
                    help=field.get("help"),
                    disabled=disabled,
                )
            else:
                value = col.number_input(
                    title,
                    value=float(value),
                    key=widget,
                    format="%.7g",
                    help=field.get("help"),
                    disabled=disabled,
                )
            if value != normal:
                parameters[name] = value
        if "wheelbase" in fields:
            distances = [parameters.get(name, fields[name]["value"]) for name in ("lf", "lr")]
            st.caption(f"Effective wheelbase {sum(distances):.6g} m")
        if parameters:
            st.caption("Edited preset · exploratory configuration")
    with st.expander("Initial state"):
        initial = saved.get("initial_state")
        custom = st.checkbox(
            "Set canonical initial state",
            value=initial is not None,
            key=f"initial-override-{generation}",
            disabled=disabled,
        )
        if custom:
            cols = st.columns(3)
            initial = [
                cols[i % 3].number_input(
                    label,
                    value=float(value),
                    format="%.7g",
                    key=f"initial-{generation}-{i}",
                    disabled=disabled,
                )
                for i, (label, value) in enumerate(
                    zip(INITIAL, initial or [1.0, 0, 0, 0, 0, 0], strict=True)
                )
            ]
        else:
            initial = None
            st.caption("Use the selected reference’s deterministic initial condition.")
    configuration, note, bad_controller = experiment_ui.settings(
        disabled, loaded.get("controller"), generation
    )
    left, right = st.columns(2)
    seconds = left.number_input(
        "Simulation time limit [s]",
        0.25,
        40.0,
        float(loaded.get("simulated_seconds", 2.0)),
        step=0.25,
        key=f"duration-{generation}",
        disabled=disabled,
    )
    paused = right.checkbox(
        "Start paused",
        value=loaded.get("start_paused", False),
        key=f"paused-{generation}",
        disabled=disabled,
    )
    diagnostics = right.checkbox(
        "Capture supplementary objective and tracker diagnostics",
        value=saved.get("diagnostics", False),
        key=f"diagnostics-{generation}",
        disabled=disabled,
        help="Captures post-solve expression and TVLQR details.",
    )
    scenario = dict(
        plant_id=plant,
        plant_overrides=parameters,
        reference_id=reference,
        initial_state=initial,
        diagnostics=diagnostics,
    )
    if invalid is None and bad_controller is None:
        try:
            unified_configuration.validate_scenario(scenario, configuration)
        except (ImportError, OSError, RuntimeError, ValueError) as error:
            invalid = str(error)
            st.error(invalid)
    snapshot = None
    if invalid is None and bad_controller is None:
        snapshot = encode(scenario, configuration, seconds, paused)
        export.download_button(
            "Save scenario JSON",
            json.dumps(snapshot, indent=2) + "\n",
            file_name=f"apex-{plant.lower()}-{snapshot['sha256'][:12]}.json",
            mime="application/json",
            disabled=disabled,
        )
    return scenario, configuration, note, seconds, paused, snapshot
