"""Small controls over the existing V2 workflow; no separate frontend/runtime."""

import copy

import plotly.graph_objects as go
import streamlit as st

from . import configuration, latency


def configure(value, previous):
    old = previous.get("experiment", configuration.defaults())
    selection = configuration.defaults()
    selection["frequency_hz"] = st.selectbox(
        "NMPC Release Frequency (Hz)",
        configuration.FREQUENCIES,
        key="frequency_hz",
        index=configuration.FREQUENCIES.index(old["frequency_hz"]),
        format_func=lambda hz: "10 Hz — Original baseline" if hz == 10 else f"{hz} Hz",
    )
    selection["latency_profile"] = st.selectbox(
        "Computational latency profile",
        ("controlled", "pi5"),
        key="frequency_latency_profile",
        index=0 if old["latency_profile"] == "controlled" else 1,
        format_func=lambda key: (
            "A — Controlled Workbench latency"
            if key == "controlled"
            else "B — Pi5 representative replay (retained trace required)"
        ),
    )
    if selection["latency_profile"] == "pi5":
        from tools.apex_workbench.lap import config

        library = config.OUTPUT / "latency_profiles"
        choices = (
            sorted(p for p in library.glob("*.json") if p.is_file() and not p.is_symlink())
            if library.exists()
            else []
        )
        old_trace = old.get("pi5_trace") or {}
        old_case = old_trace.get("provenance", {}).get("capture_window")
        choice_index = next(
            (i for i, p in enumerate(choices) if old_case and p.stem.endswith(old_case)), 0
        )
        chosen = st.selectbox(
            "Pi5 observation window",
            [*choices, None],
            index=choice_index,
            format_func=lambda p: p.stem if p else "Upload another source-bound trace",
            key="frequency_pi_source",
        )
        if chosen is not None:
            try:
                package = latency.loads(config.safe(chosen).read_bytes())
                latency.values(package)
                st.session_state["frequency_pi5_trace"] = package
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                st.session_state.pop("frequency_pi5_trace", None)
                st.error("Pi5 replay rejected: " + str(error))
        else:
            uploaded = st.file_uploader(
                "Pi5 source-bound replay package",
                type=["json"],
                help=(
                    "Original ordered complete-preparation wall timings and source binding, "
                    "not summary statistics."
                ),
            )
            if uploaded is not None:
                try:
                    package = latency.loads(uploaded.getvalue())
                    latency.values(package)
                    st.session_state["frequency_pi5_trace"] = package
                except (ValueError, KeyError, TypeError, IndexError) as error:
                    st.session_state.pop("frequency_pi5_trace", None)
                    st.error("Pi5 replay rejected: " + str(error))
            else:
                st.session_state.pop("frequency_pi5_trace", None)
        selection["pi5_trace"] = copy.deepcopy(st.session_state.get("frequency_pi5_trace"))
        trace = selection["pi5_trace"]
        if trace is not None and trace["schema"] == latency.ROW_SCHEMA:
            trace["repeat_observed"] = st.checkbox(
                "Repeat observed sequence for this finite experiment",
                value=old_trace.get("repeat_observed", trace["repeat_observed"]),
                key="frequency_repeat",
            )
            st.caption(
                "Repeated cycles are a synthetic extension of short recorded windows, "
                "not additional Pi observations or a measured full-lap latency distribution."
            )
        if selection["pi5_trace"] is None:
            st.warning(
                (
                    "Pi5 timing evidence is pending. Supply the original ordered "
                    "preparation trace to enable this profile; no substitute timings "
                    "are invented."
                )
            )
        else:
            st.caption(
                f"{len(latency.values(selection['pi5_trace']))} source-bound recurring samples · "
                + (
                    "synthetic cyclic extension; original bytes retained."
                    if selection["pi5_trace"].get("repeat_observed", False)
                    else "finite replay; exhaustion is retained as failure."
                )
            )
    else:
        st.caption(
            (
                "Original availability pattern: 35 / 55 / 45 / 25 ms; codriver "
                "availability 5 ms. Actual host computation is recorded "
                "separately."
            )
        )
    st.caption(
        (
            "Release frequency changes genuine scheduling only. N=8, "
            "prediction dt=0.1 s (0.8 s horizon), TVLQR 100 Hz, plant/RK4 and "
            "solver stay fixed. 3 Hz uses off-grid event times without "
            "rounding. Urgent replans remain enabled and can increase actual "
            "preparation frequency."
        )
    )
    value["experiment"] = selection


def caption(value):
    st.info(configuration.description(value["experiment"]) + " · Experimental WORK / unqualified")


def diagnostics(view):
    from .analysis import scheduling

    raw = view["raw"]
    record = scheduling(raw, view["request"]["effective"]["experiment"])
    st.dataframe(
        [
            {
                k: record[k]
                for k in (
                    "nominal_release_hz",
                    "actual_preparation_hz",
                    "accepted_trajectory_hz",
                    "busy_nominal_releases",
                    "urgent_preparations",
                    "accepted_handoffs",
                    "rejected_handoffs",
                )
            }
        ],
        hide_index=True,
    )
    with st.expander("Planner availability and handoff timeline"):
        fig = go.Figure()
        for label, rows, key in (
            ("Preparation release", raw.get("releases", []), "time"),
            (
                "Imposed completion",
                [
                    r
                    for r in raw.get("plans", [])
                    if r.get("startup") is False and r.get("completed") is True
                ],
                "completion_time",
            ),
            (
                "Accepted handoff",
                [r for r in raw.get("handoffs", []) if r.get("accepted") is True],
                "time",
            ),
            ("Busy release miss", raw.get("misses", []), "time"),
        ):
            fig.add_trace(
                go.Scatter(
                    x=[r[key] for r in rows], y=[label] * len(rows), mode="markers", name=label
                )
            )
        fig.update_layout(xaxis_title="Native simulated time [s]", yaxis_title="Recorded event")
        st.plotly_chart(fig, width="stretch")
        st.json(record, expanded=False)
