"""Read-only plots over captured predictions, observations and fit diagnostics."""

import json
from math import isfinite

import plotly.graph_objects as go
import streamlit as st

from ...lap import ui_theme
from . import data, execution, model

COLOR = {"observation": "#d6e7d7", "initial": "#efaf82", "fitted": "#83ded2", "truth (derived)": "#cbec76"}


def trace(figure, x, y, label, *, mode="lines"):
    figure.add_trace(go.Scatter(x=x, y=y, mode=mode, name=label,
                                line=dict(color=COLOR.get(label)), marker=dict(size=5)))


def show_chart(figure, x, y):
    figure.update_xaxes(title_text=x)
    figure.update_yaxes(title_text=y)
    ui_theme.chart(figure)


def result_plots(report, truth):
    predictions = report["predictions"]
    option = st.selectbox("Maneuver recording", range(len(predictions)),
                          format_func=lambda i: predictions[i]["record"]["meta"]["maneuver"])
    sample = predictions[option]
    record = sample["record"]
    name = record["meta"]["maneuver"]
    generated = next((r for r in (truth or {}).get("maneuvers", []) if r["name"] == name), None)
    time = record["time_s"]
    kpi = []
    for key in ("initial", "fitted"):
        result = sample[key]
        failure = result["failure"]
        if failure:
            st.warning(f"{key.title()} model stops at {failure['time_s']:.4f} s · {failure['reason']}.")
    if any(sample[key]["failure"] for key in ("initial", "fitted")):
        st.caption(f"Both metrics use the common valid prefix through {sample.get('metric_coverage_s')} s.")
    for key in ("initial", "fitted"):
        result = sample[key]
        for channel, values in result["metrics"].items():
            kpi.append({"Model": key.title(), "Channel": channel, **values})
    if kpi:
        st.dataframe(kpi, hide_index=True)
    if generated:
        exposure = generated["exposure"]
        st.caption(f"Achieved steering {max(abs(r['delta']) for r in exposure):.4f} rad peak · "
                   f"{sum(r['slew_limited'] for r in exposure)} slew-limited updates · "
                   f"{sum(r['magnitude_at_limit'] for r in exposure)} samples at the magnitude limit.")
    with st.expander("Timestamp, frame and input provenance"):
        st.json({"metadata":record["meta"], "dataset_sha256":record["sha256"],
                 "original_first_timestamp":record["original_timestamps"][0],
                 "original_last_timestamp":record["original_timestamps"][-1]})
        csv, meta = st.columns(2)
        csv.download_button("Download applied history and observations CSV", data.csv_text(record),
                            f"sid-maneuver-{option}.csv", "text/csv", on_click="ignore")
        meta.download_button("Download observation metadata JSON", json.dumps(record["meta"], indent=2),
                             f"sid-maneuver-{option}.json", "application/json", on_click="ignore")
    signal, residual, input_view, tire = st.tabs(
        ["CG trajectories", "Output residuals", "Applied inputs", "Slip, force and utilization"],
        key="sid-result-signal-tabs", on_change="rerun",
    )
    with signal:
        if signal.open:
            channel = st.selectbox("Observation or predicted state", list(data.FIT_CHANNELS | data.STATE))
            unit = data.UNITS[channel]
            figure = go.Figure()
            trace(figure, time, [r.get(channel) for r in record["observed"]], "observation", mode="markers")
            for key in ("initial","fitted"):
                rows = sample[key]["rows"]
                trace(figure, time[:len(rows)], [r[channel] for r in rows], key)
            show_chart(figure, "Relative recorded time [s]", f"{channel} [{unit}]")
    with residual:
        if residual.open:
            channel = st.selectbox("Residual channel", list(report["fit"]["sigma"]))
            figure = go.Figure()
            for key in ("initial", "fitted"):
                rows = sample[key]["rows"]
                series = [r[channel]-o[channel] if o.get(channel) is not None else None
                          for r,o in zip(rows, record["observed"])]
                trace(figure, time[:len(rows)], series, key)
            show_chart(figure, "Relative recorded time [s]", f"Predicted minus observed {channel} [{data.UNITS[channel]}]")
    with input_view:
        if input_view.open:
            select = st.radio("Applied channel", list(data.INPUT), horizontal=True)
            axis = list(data.INPUT).index(select)
            fig = go.Figure()
            fig.add_scatter(x=time, y=[c[axis] for c in record["applied"]], name="Recorded applied", line_shape="hv")
            if generated and axis == 0:
                fig.add_scatter(x=time, y=[r["desired_delta"] for r in generated["exposure"]],
                                name="Template request", line_shape="hv")
            show_chart(fig, "Relative recorded time [s]", f"{select} [{data.UNITS[select]}]")
    with tire:
        if tire.open:
            st.caption("Tire channels are model-derived. Imported CG observations do not supply axle forces.")
            axle = st.radio("Axle", ["front", "rear"], horizontal=True)
            plot = st.radio("Tire signal", ["Slip [rad]", "Lateral force versus slip", "Combined utilization [1]"],
                            horizontal=True)
            sources = {key: sample[key]["rows"] for key in ("initial", "fitted")}
            if generated is not None:
                sources["truth (derived)"] = generated["rows"]
            fig = go.Figure()
            coverage = []
            for label, rows in sources.items():
                slips = [r["tire"][f"{axle}_slip"] for r in rows]
                use = [r["tire"][f"{axle}_utilization"] for r in rows]
                if not slips:
                    continue
                coverage.append({"Model":label, "Slip min [rad]":min(slips), "Slip max [rad]":max(slips),
                                 "Peak combined utilization":max(use)})
                if plot == "Lateral force versus slip":
                    trace(fig, slips, [r["tire"][f"{axle}_fy"] for r in rows], label, mode="markers")
                else:
                    trace(fig, time[:len(rows)], slips if plot == "Slip [rad]" else use, label)
            show_chart(fig, "Slip [rad]" if plot == "Lateral force versus slip" else "Relative recorded time [s]",
                       "Wheel-frame lateral force [N]" if plot == "Lateral force versus slip" else plot)
            if coverage:
                st.dataframe(coverage, hide_index=True)


def fit_view(report, truth):
    result = report["fit"]
    st.subheader(f"SID result · {report['disposition']}")
    st.caption(f"{report['evaluations']} counted training residual evaluations · "
               f"Dataset {report['dataset_sha256'][:12]} · "
               "Validation recordings were evaluated after fitting.")
    if not result["converged"]:
        st.warning("The returned parameters are a retained provisional trial. Fitting did not converge.")
    diagnostic = result["diagnostics"]
    statuses = diagnostic["flags"] if diagnostic else {}
    post = report.get("synthetic_recovery") or {}
    comparison = []
    for key in model.PARAMETERS:
        row = {"Parameter":key, "Unit":model.PARAMETERS[key][2],
               "Initial":result["initial"][key], "Candidate":result["fitted"][key],
               "Disposition": statuses.get(key, {}).get("status",
                   "unresolved" if key in result["selected"] else "fixed"),
               "Reasons": "; ".join(statuses.get(key, {}).get("reasons", []))}
        if post:
            row.update(Truth=post[key]["truth"], **{"Candidate minus truth":post[key]["recovery_error"]})
        comparison.append(row)
    st.dataframe(comparison, hide_index=True)
    a, b, c = st.tabs(["Training and validation", "Identifiability", "Optimization history"],
                      key="sid-fit-report-tabs", on_change="rerun")
    with a:
        if a.open:
            result_plots(report, truth)
    with b:
        if b.open:
            if diagnostic is None:
                st.warning("Final local Jacobian unavailable for this disposition.")
            else:
                n = diagnostic["parameters"]
                rank = diagnostic["practical_rank"]
                condition = diagnostic["condition"]
                condition = f"{condition:.3g}" if condition is not None and isfinite(condition) else "unresolved"
                st.caption(f"Numerical rank {diagnostic['numerical_rank']}/{n} · condition {condition} · "
                           f"practical sensitivity count {rank}/{n}")
                st.caption("Residuals are uncertainty-scaled and parameters are normalized by their M1 values. "
                           "The practical cutoff is 0.5 RMS singular sensitivity. This flags weak local effects "
                           "and does not establish structural uniqueness or statistical confidence.")
                if rank < n or any(v["status"] == "unresolved" for v in statuses.values()):
                    st.warning("At least one selected parameter remains unresolved for these maneuvers.")
                selected = result["selected"]
                singular = go.Figure(go.Bar(x=list(range(1, n+1)), y=diagnostic["singular_values"]))
                singular.add_hline(y=diagnostic["threshold"], line_dash="dash")
                show_chart(singular, "Singular direction", "RMS scaled sensitivity")
                by_maneuver = go.Figure(go.Heatmap(
                    x=selected, y=[r["name"] for r in diagnostic["by_maneuver"]],
                    z=[r["rms"] for r in diagnostic["by_maneuver"]], colorscale="Viridis",
                ))
                show_chart(by_maneuver, "Parameter", "Training maneuver")
                if diagnostic["column_cosine"] is not None:
                    figure = go.Figure(go.Heatmap(x=selected, y=selected, z=diagnostic["column_cosine"],
                                                  zmin=-1, zmax=1, colorscale="RdBu"))
                    show_chart(figure, "Sensitivity-column cosine", "Sensitivity-column cosine")
                for key, info in statuses.items():
                    if info["next_excitation"]:
                        st.markdown(f"**{key}** · {info['next_excitation']}")
                with st.expander("Scaled sensitivity Jacobian"):
                    st.dataframe([{key: value for key,value in zip(selected,row,strict=True)}
                                  for row in diagnostic["jacobian"]], hide_index=True)
                st.caption("Column cosine describes sensitivity alignment. Statistical parameter intervals are unavailable.")
    with c:
        if c.open:
            fig = go.Figure()
            trace(fig, [e["evaluation"] for e in result["history"]],
                  [e.get("weighted_rms") for e in result["history"]], "Training evaluations", mode="lines+markers")
            show_chart(fig, "Residual evaluation, including finite-difference probes", "Uncertainty-scaled RMS [1]")
            st.caption("The trace includes solver probes and reports residual calls rather than accepted iterations.")
    return execution.candidate(report)
