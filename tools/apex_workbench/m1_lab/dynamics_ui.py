"""Inspect recorded axle or wheel telemetry at a native event."""

from math import cos, pi, sin

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from .higher_fidelity.readback import moment_parts

WHEELS = ("Front left", "Front right", "Rear left", "Rear right")
COLORS = ("#77dbc0", "#eeb184", "#abbaff", "#e59adc")


def wheel_rows(stage, steer_rad):
    rows = []
    for i, label in enumerate(WHEELS):
        angle = steer_rad[i]
        fx, fy = stage["fx"][i], stage["fy"][i]
        rows.append(
            {
                "Wheel": label,
                "Fx tire [N]": fx,
                "Fy tire [N]": fy,
                "Fx body [N]": fx * cos(angle) - fy * sin(angle),
                "Fy body [N]": fx * sin(angle) + fy * cos(angle),
                "Normal load [N]": stage["fz"][i],
                "Grip utilization [1]": stage["utilization"][i],
                "Geometric slip angle [rad]": stage["alpha"][i],
                "Relaxed slip angle [rad]": stage["alpha_lag"][i],
                "Longitudinal slip ratio [1]": stage["kappa"][i],
                "Steering angle [rad]": angle,
                "Saturated": bool(stage["saturated"][i]),
            }
        )
    return rows


def ellipses(stage):
    fig = make_subplots(rows=2, cols=2, subplot_titles=WHEELS, vertical_spacing=0.15)
    theta = [i * pi / 40 for i in range(81)]
    limit = max(*stage["fx_max"], *stage["fy_max"]) * 1.1
    for i, color in enumerate(COLORS):
        row, col = i // 2 + 1, i % 2 + 1
        fig.add_scatter(
            x=[stage["fx_max"][i] * cos(a) for a in theta],
            y=[stage["fy_max"][i] * sin(a) for a in theta],
            mode="lines",
            line=dict(color=color),
            hoverinfo="skip",
            row=row,
            col=col,
        )
        fig.add_scatter(
            x=[stage["fx"][i]],
            y=[stage["fy"][i]],
            mode="markers",
            marker=dict(color=color, size=9),
            row=row,
            col=col,
        )
        axis = "x" if i == 0 else f"x{i + 1}"
        fig.update_xaxes(
            title_text="Tire Fx [N]", range=[-limit, limit], constrain="domain", row=row, col=col
        )
        fig.update_yaxes(
            title_text="Tire Fy [N]",
            range=[-limit, limit],
            scaleanchor=axis,
            constrain="domain",
            row=row,
            col=col,
        )
    fig.update_layout(
        template="plotly_dark", height=510, showlegend=False, margin=dict(l=40, r=40, t=35, b=40)
    )
    return fig


def force_map(rows, parameters):
    fig = go.Figure()
    lf, lr = (parameters[key] for key in ("lf_m", "lr_m"))
    tf, tr = (parameters[key] / 2 for key in ("front_track_m", "rear_track_m"))
    contacts = [(lf, tf), (lf, -tf), (-lr, tr), (-lr, -tr)]
    # Each arrow uses the same display conversion from force to plotted length.
    vector_scale = (
        0.45
        * (lf + lr)
        / max(
            1.0,
            *(abs(row[key]) for row in rows for key in ("Fx body [N]", "Fy body [N]")),
        )
    )
    xx, yy = zip(*contacts, strict=True)
    fig.add_scatter(
        x=xx,
        y=yy,
        mode="markers+text",
        text=("FL", "FR", "RL", "RR"),
        textposition="top center",
        marker=dict(color=list(COLORS), size=8),
        hoverinfo="text",
    )
    for (x, y), row, color in zip(contacts, rows, COLORS, strict=True):
        end_x, end_y = x + row["Fx body [N]"] * vector_scale, y + row["Fy body [N]"] * vector_scale
        fig.add_scatter(
            x=[x, end_x], y=[y, end_y], mode="markers", marker=dict(opacity=0), hoverinfo="skip"
        )
        fig.add_annotation(
            x=end_x,
            y=end_y,
            ax=x,
            ay=y,
            axref="x",
            ayref="y",
            text="",
            showarrow=True,
            arrowhead=3,
            arrowwidth=2,
            arrowcolor=color,
        )
    fig.update_layout(
        template="plotly_dark",
        height=365,
        showlegend=False,
        xaxis_title="Body x forward [m]",
        yaxis_title="Body y left [m]",
        yaxis_scaleanchor="x",
        margin=dict(l=40, r=35, t=15, b=45),
    )
    return fig


def distribution(rows):
    fields = ("Fx body [N]", "Fy body [N]", "Normal load [N]")
    return [
        {"Group": label, **{field: sum(rows[i][field] for i in indices) for field in fields}}
        for label, indices in (
            ("Front", (0, 1)),
            ("Rear", (2, 3)),
            ("Left", (0, 2)),
            ("Right", (1, 3)),
        )
    ]


def render(record, selected, key):
    """Read only through the viewer's native event cursor."""
    if not record.states:
        return
    index = selected.get("event_index") if isinstance(selected, dict) else None
    if not isinstance(index, int) or not 0 <= index < len(record.events):
        index = len(record.events) - 1
    event = record.events[index]
    state = record.states[event["state"]] if event["state"] >= 0 else {}
    if not state:
        return
    panel = st.expander("Vehicle dynamics", key=f"{key}-dynamics", on_change="rerun")
    if not panel.open:
        return
    with panel:
        sample = record.dynamics_at(index)
        if sample is None:
            grip = state.get("grip") or {}
            if not grip:
                st.caption("Plant force telemetry is unavailable at this event.")
                return
            st.caption(f"Native bicycle state at {state['time']:.6f} s")
            st.dataframe(
                [
                    {
                        "Axle": side.title(),
                        "Fx [N]": grip.get(f"{side}_fx_n"),
                        "Fy [N]": grip.get(f"{side}_fy_n"),
                        "Slip angle [rad]": grip.get(f"{side}_slip_rad"),
                        "Normal load [N]": grip.get(f"{side}_fz_n"),
                        "Static load [N]": grip.get(f"{side}_static_fz_n"),
                        "Combined utilization [1]": grip.get(side),
                    }
                    for side in ("front", "rear")
                ],
                hide_index=True,
            )
            if grip.get("body_fx_n") is not None:
                st.caption(
                    f"Requested body Fx {grip['requested_body_fx_n']:.4f} N · "
                    f"Realized body Fx {grip['body_fx_n']:.4f} N · "
                    f"Yaw moment {grip['yaw_moment_nm']:.4f} N·m"
                )
            return
        stage = sample["stage"]
        params = record.plant_parameters
        rows = wheel_rows(stage, sample["steer_rad"])
        st.caption(f"Recorded SlipX endpoint at {sample['t'] / 1e9:.6f} s · FL, FR, RL, RR")
        metrics = st.columns(4)
        target = sample["requested_body_force_n"]
        metrics[0].metric("Requested body Fx [N]", f"{target:.4f}")
        metrics[1].metric("Realized body Fx [N]", f"{stage['body_fx']:.4f}")
        metrics[2].metric("Recorded yaw moment [N·m]", f"{stage['yaw_moment']:.4f}")
        metrics[3].metric("Recorded yaw acceleration [rad/s²]", f"{stage['dr']:.4f}")
        st.dataframe(rows, hide_index=True)
        forces, grip, balance = st.tabs(
            ["Body-frame forces", "Tire grip", "Load and yaw balance"],
            key=f"{key}-dynamics-tab",
            on_change="rerun",
        )
        if forces.open and params:
            with forces:
                st.caption(
                    "Contact positions use the loaded geometry. Arrow lengths share a display scale."
                )
                st.plotly_chart(force_map(rows, params), key=f"{key}-force-map")
        if grip.open:
            with grip:
                st.caption(
                    "Each ellipse uses that contact’s recorded longitudinal and lateral force limits."
                )
                st.plotly_chart(ellipses(stage), key=f"{key}-ellipses")
        if balance.open:
            with balance:
                st.dataframe(distribution(rows), hide_index=True)
                if params:
                    yaw = moment_parts(stage, params)
                    total = sum(yaw)
                    inertia = params["yaw_inertia_kg_m2"]
                    normal = sum(stage["fz"])
                    front_static_fraction = params["lr_m"] / (params["lf_m"] + params["lr_m"])
                    st.caption(
                        f"Front load shift versus static axle share "
                        f"{sum(stage['fz'][:2]) - normal * front_static_fraction:+.4f} N · "
                        f"Left load shift versus static side share {sum(stage['fz'][::2]) - normal / 2:+.4f} N"
                    )
                    st.dataframe(
                        [
                            {
                                "Body-frame contribution": name,
                                "Yaw moment [N·m]": value,
                                "Yaw acceleration [rad/s²]": value / inertia,
                            }
                            for name, value in zip(
                                (
                                    "Front x·Fy",
                                    "Rear x·Fy",
                                    "Left −y·Fx",
                                    "Right −y·Fx",
                                    "Reconstructed total",
                                ),
                                (*yaw, total),
                                strict=True,
                            )
                        ],
                        hide_index=True,
                    )
