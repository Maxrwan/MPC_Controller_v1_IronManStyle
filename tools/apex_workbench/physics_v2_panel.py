"""Additive Workbench preset: configuration and retained evidence, no execution."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = "Physics V2"


def snapshot(root=ROOT):
    """Pure preparation/read path; importing this panel starts no numerical work."""
    from scripts.physics_refinement_v2.execution_plan import load_plan

    root = Path(root)
    plan = load_plan(root)
    vehicle = json.loads((root / "configs/vehicles/physics_refinement_v2.json").read_text())
    return plan, vehicle


def render():
    import streamlit as st

    plan, vehicle = snapshot()
    st.title("Physics Refinement V2")
    st.caption("Experimental synthetic preset · WORK_COMPLETE_PENDING_REVIEW")
    st.warning(plan["execution_gate"])
    st.selectbox("Model preset", ["Physics Refinement V2 · Experimental"], key="physics_v2_preset")
    cases = {case["id"]: case for case in plan["cases"]}
    selected = st.selectbox(
        "Prepared case",
        list(cases),
        format_func=lambda key: cases[key]["label"],
        key="physics_v2_case",
    )
    st.write(
        "The mathematical direction is accepted for continued development. "
        "Scientific freeze is pending."
    )
    st.table(plan["foundations"])
    st.subheader("Shared physical initial state")
    initial = plan["common_initial"]
    st.table(
        [
            dict(channel=name, value=value, unit=unit)
            for name, value, unit in zip(
                initial["state_order"], initial["state"], initial["state_units"], strict=True
            )
        ]
    )
    st.caption("Both reference choices use this same Planning-derived state at s_abs=0 m.")
    with st.expander("Prepared controller and case"):
        st.json(dict(controller=plan["controller"], case=cases[selected]))
    with st.expander("Synthetic vehicle parameters and provenance"):
        st.json(vehicle)
    st.button("Run prepared case", disabled=True, key="physics_v2_run")
    st.caption("Historical V1 presets and evidence remain in their existing workspace.")
    record_path = ROOT / "docs/physics_refinement_v2/validation_record.json"
    if record_path.is_file():
        record = json.loads(record_path.read_text())
        st.subheader("Retained evidence from reviewed candidate")
        st.caption(
            "Earlier bounded windows and the preserved failed startup. "
            "Replacement laps remain pending."
        )
        st.table(
            [
                dict(
                    case=name,
                    stop=row["stop_reason"],
                    solver_failures=row["solver_failures"],
                    planner_misses=row["planner_misses"],
                    tracker_misses=row["codriver_misses"],
                )
                for name, row in record["cases"].items()
            ]
        )
        st.write(
            "The original full-lap attempt stopped before motion "
            "on a numerical initial-progress rejection."
        )
    with st.expander("Wheel-force and body-force diagnostics"):
        st.caption(
            "Wheel Fx/Fy differ from projected body forces. "
            "a_cmd remains net body tire force divided by mass."
        )
        st.image(str(ROOT / "docs/physics_refinement_v2/model_comparison.png"))
