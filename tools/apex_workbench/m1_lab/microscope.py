"""Read-only NMPC decision and constraint panels for genuine run data."""

import plotly.graph_objects as go
import streamlit as st

from .inspection import INPUTS, REFERENCE, STATES

SLACK = ("Left slack [m]", "Right slack [m]")


def constraint_rows(k, observation):
    values = observation["constraints"]
    start = 54 + 41*k
    names = ["Left corridor residual [m]", "Right corridor residual [m]",
             "Node speed [m/s]", "Node Frenet denominator [1]"]
    if k < 8:
        names += ["Steering increment [rad]", "Front axle load [N]", "Rear axle load [N]",
                  "Front longitudinal domain [1]", "Rear longitudinal domain [1]"]
        for stage in range(16):
            names.extend((f"RK4 stage {stage+1} speed [m/s]", f"RK4 stage {stage+1} denominator [1]"))
    indexes = [*range(6*k, 6*(k+1)), *range(start, start+len(names))]
    names = [*(f"{'Anchor' if k == 0 else 'Shooting'} residual {name}" for name in STATES), *names]
    raw = observation["optimized"]
    rows = []
    for row, name in zip(indexes, names, strict=True):
        rows.append(bound_row(name, values[row], observation["constraint_lower"][row],
                              observation["constraint_upper"][row]))
    for shift, label, decisions in ((6*k, STATES, raw[0][k]), (70+2*k, SLACK, raw[2][k])):
        for index, (name, value) in enumerate(zip(label, decisions, strict=True), shift):
            rows.append(bound_row(f"Decision {name}", value, observation["decision_lower"][index],
                                  observation["decision_upper"][index]))
    if k < 8:
        for index, (name, value) in enumerate(zip(INPUTS, raw[1][k], strict=True), 54+2*k):
            rows.append(bound_row(f"Decision {name}", value, observation["decision_lower"][index],
                                  observation["decision_upper"][index]))
    return rows


def bound_row(name, value, lower, upper):
    candidate = ([value-lower] if lower is not None else []) + ([upper-value] if upper is not None else [])
    equality = lower is not None and lower == upper
    return dict(
        Row=name, Value=value, Lower=lower, Upper=upper,
        **{"Margin to nearest bound": min(candidate) if candidate and not equality else None,
           "Equality residual": value-lower if equality else None},
    )


def vectors(labels, x0, raw, admitted):
    return [
        {"Channel": name, "Initial guess": guess, "Optimized": solution, "Admitted": owned}
        for name, guess, solution, owned in zip(labels, x0, raw, admitted, strict=True)
    ]


def panel(record, feedback, key):
    if not record.optimizer:
        st.caption("Original solver inputs and iteration counts are unavailable in this recording. "
                   "New scratch runs capture them.")
        return
    with st.expander("NMPC solution details", expanded=True):
        options = list(record.optimizer)
        pick = feedback if isinstance(feedback, dict) else {}
        clicked = pick.get("inspection") if pick.get("epoch") else None
        clicked = clicked if isinstance(clicked, dict) else {}
        preferred = clicked.get("packet")
        picked = st.selectbox("Solver attempt", options, index=options.index(preferred) if preferred in options else 0,
                              key=f"{key}-solve-{preferred}", format_func=lambda i: f"Plan {i}")
        row = record.optimizer[picked]
        obs = row["observation"] or {}
        st.caption(f"Plan {picked} · {obs.get('status') or 'No solve'} · "
                   f"Preparation {row['preparation_wall_s']*1000:.2f} ms · "
                   f"{row['preparation_disposition'] or 'Packet prepared'}")
        if not obs or "unavailable" in obs:
            st.info(obs.get("unavailable", "No native optimizer call was captured."))
            return
        solver_s = obs["solve_wall_s"]
        solve_text = f"{solver_s*1000:.2f} ms" if solver_s is not None else "unavailable"
        st.caption(f"IPOPT iterations {obs['iterations']} · Solve {solve_text} · "
                   f"{'Shifted warm start' if obs['warm_start'] else 'Cold start'}")
        if obs.get("objective_native") is not None:
            st.caption(f"Native optimizer objective {obs['objective_native']:.9g}")
        clicked_node = clicked.get("node", 0) if preferred == picked else 0
        k = st.slider("Prediction node", 0, 8, clicked_node, key=f"{key}-node-{picked}-{clicked_node}")
        st.caption(f"Source reference progress {obs['reference_progress_m'][k]:.5f} m · "
                   + ("terminal node" if k == 8 else f"control interval {k}"))
        reference, decision, objective, constraints = st.tabs(
            ["Original reference", "State and command", "Objective accounting", "Constraints"],
            key=f"{key}-inspection-tabs", on_change="rerun",
        )
        reference.dataframe([dict(Parameter=name, Value=value) for name, value in
                             zip(REFERENCE, obs["reference"][k], strict=True)], hide_index=True)
        with reference.expander("Anchor, previous input and terminal matrix"):
            st.json({"anchor [canonical SI]": obs["anchor"], "previous native input": obs["previous"],
                     "terminal P": obs["terminal_matrix"]})
        with decision:
            guess = obs["guess"]
            if "optimized" not in obs:
                st.info("The solver returned a decision. Inspect admitted nodes on the track. "
                        "Enable supplementary capture to inspect the raw decision."
                        if obs.get("decision_returned") else "The raw optimized decision is unavailable.")
                st.dataframe(vectors(STATES, guess[0][k], [None]*6, [None]*6), hide_index=True)
            else:
                raw = obs["optimized"]
                admitted = obs.get("admitted")
                if admitted is not None:
                    state, u, slack = admitted[0][k], admitted[1][k] if k < 8 else [], admitted[2][k]
                else:
                    state, u, slack = [None]*6, [None]*2, [None]*2
                rows = vectors(STATES, guess[0][k], raw[0][k], state)
                if k < 8:
                    rows += vectors(INPUTS, guess[1][k], raw[1][k], u)
                rows += vectors(SLACK, guess[2][k], raw[2][k], slack)
                st.dataframe(rows, hide_index=True)
                st.json(dict(zip((STATES[0], STATES[1], STATES[2], STATES[3], STATES[5]),
                                 obs["stages"][k]["error"], strict=True)), expanded=False)
        with objective:
            st.caption("Post-solve evaluation of the original expressions at the raw optimized decision. "
                       "IPOPT’s iterations are a separate native count.")
            if "components" in obs:
                st.dataframe([
                    {"Term": term, "Selected node or interval": obs["stages"][k]["terms"].get(term),
                     "All nodes or intervals": value}
                    for term, value in obs["components"].items()
                ], hide_index=True)
                st.caption(f"IPOPT objective {obs['objective_native']:.9g} · "
                           f"Recomputed objective {obs['objective_recomputed']:.9g}")
                with st.expander("All nine objective stages"):
                    st.dataframe([dict(Node=i, **entry["terms"]) for i, entry in enumerate(obs["stages"])],
                                 hide_index=True)
            else:
                st.info("Supplementary expression accounting was disabled." if obs.get("detail_level") == "native"
                        else "Post-solve accounting is unavailable for this attempt.")
        with constraints:
            if "constraints" in obs:
                st.caption("M1 uses direct multiple shooting with eight 100 ms prediction intervals, "
                           "each with four 25 ms RK4 integration substeps. RK4 stage-speed and "
                           "Frenet-denominator constraints are existing model-domain guards. "
                           "Control nodes are the interval boundaries. "
                           "Margins use each row’s stated units. A negative margin is a violated bound.")
                st.dataframe(constraint_rows(k, obs), hide_index=True)
            else:
                st.info("Evaluated constraints are unavailable for this attempt.")


def evolution(record, key):
    """Plot native state against its causal active-trajectory sample."""
    if not any(row.get("active_nominal") is not None for row in record.states):
        return
    panel = st.expander("Active prediction versus actual state", key=f"{key}-evolution", on_change="rerun")
    if not panel.open:
        return
    channels = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
    with panel:
        index = st.selectbox("State channel", range(len(STATES)), format_func=lambda i: STATES[i],
                             key=f"{key}-evolution-state")
        time, actual, nominal = [], [], []
        for state in record.states:
            if state["jump_before"]:
                time.append(state["time"])
                actual.append(None)
                nominal.append(None)
            time.append(state["time"])
            actual.append(state[channels[index]])
            prediction = state.get("active_nominal")
            nominal.append(prediction[index] if prediction is not None else None)
        chart = go.Figure()
        chart.add_scatter(x=time, y=actual, name="Native plant truth", mode="lines",
                          line=dict(color="#efaf82"))
        chart.add_scatter(x=time, y=nominal, name="Active trajectory at the same native time", mode="lines",
                          line=dict(color="#83ded2", dash="dash"))
        chart.update_layout(template="plotly_dark", xaxis_title="Simulated time [s]", yaxis_title=STATES[index],
                            hovermode="x unified", height=340, margin=dict(l=35, r=20, t=10, b=50))
        st.plotly_chart(chart, key=f"{key}-evolution-figure")
        st.caption("Samples use each event’s active trajectory. Gaps mark absent trajectory authority or state kicks.")
