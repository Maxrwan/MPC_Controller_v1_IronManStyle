"""Stream HF-FINAL journals, check phase gates and render retained comparisons."""

import argparse
from collections import Counter
from dataclasses import dataclass, field
import gzip
import json
from math import cos, sin
from pathlib import Path

import numpy as np

from apex.control.m1 import profile
from apex.coordinates.frenet import frenet_to_global

from ..plant import FORCE_TOL_N, MODE_A, NS
from ..w3.runner import ROOT, source_inputs

CLEARANCE = 0.08
PEAK_LATERAL = 0.25
PEAK_HEADING = 0.35
SPEED_FLOOR = 1.0
HISTORICAL = ROOT / "docs/workbench_m1_lab/hf_w3_experiment_c"
LABELS = {
    "C1-retained": "C1 retained",
    "C2-SPOOL-retained": "C2-SPOOL retained",
    "1-open-smoke": "C2-OPEN smoke",
    "2-final-smoke": "C2-FINAL smoke",
    "3-final-section": "C2-FINAL section",
    "4-final-lap": "C2-FINAL lap",
    "5-v2-lap": "V2 paired lap",
}
COLORS = dict(zip(LABELS, ("tab:blue", "tab:gray", "tab:green", "tab:orange",
                           "tab:purple", "tab:red", "tab:cyan")))


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        for line in stream:
            yield json.loads(line)


def wrap(angle):
    return (angle + np.pi) % (2 * np.pi) - np.pi


def moment_parts(stage, parameters):
    """Body-frame yaw terms in order front/rear xFy and left/right −yFx."""
    steer = stage["steer"]
    c, s = cos(steer), sin(steer)
    a, b, c_rear, d = stage["fx"]
    e, f, g, h = stage["fy"]
    front_left_x, front_right_x = a * c - e * s, b * c - f * s
    front_y, rear_y = (a + b) * s + (e + f) * c, g + h
    left = -(parameters["front_track_m"] * front_left_x + parameters["rear_track_m"] * c_rear) / 2
    right = (parameters["front_track_m"] * front_right_x + parameters["rear_track_m"] * d) / 2
    return (parameters["lf_m"] * front_y, -parameters["lr_m"] * rear_y, left, right)


def unique(items):
    return list(dict.fromkeys(items))


def plain_range(values):
    return [float(min(values)), float(max(values))] if len(values) else None


def time_stats(values):
    if not values:
        return None
    return dict(count=len(values), sum_s=float(sum(values)), mean_s=float(np.mean(values)),
                p95_s=float(np.percentile(values, 95)), maximum_s=float(max(values)))


@dataclass
class Journal:
    reference: object
    counts: Counter = field(default_factory=Counter)
    statuses: Counter = field(default_factory=Counter)
    failures: list = field(default_factory=list)
    states: list = field(default_factory=list)
    intervals: list = field(default_factory=list)
    preflight: list = field(default_factory=list)
    stitches: list = field(default_factory=list)
    activations: dict = field(default_factory=dict)
    releases: dict = field(default_factory=dict)
    prepared: dict = field(default_factory=dict)
    receipts: list = field(default_factory=list)
    proposals: dict = field(default_factory=dict)
    solve_times: list = field(default_factory=list)
    prepare_times: list = field(default_factory=list)
    plant_times: list = field(default_factory=list)
    iterations: list = field(default_factory=list)
    final: dict = field(default_factory=dict)
    timing_initial: dict = field(default_factory=dict)
    parameters: dict = field(default_factory=dict)
    stop: dict = field(default_factory=dict)
    finish: dict = field(default_factory=dict)
    moment_defect: float = 0.
    force_defect: float = 0.
    yaw_rate_defect: float = 0.
    maximum_stage_grip: float = 0.
    minimum_stage_load: float = float("inf")
    maximum_stage_load: float = 0.
    maximum_slip_gap: float = 0.
    saturated_wheel_samples: int = 0
    inverse_evaluations: int = 0
    stage_count: int = 0
    moment_impulse: np.ndarray = field(default_factory=lambda: np.zeros(4))
    last_event: str | None = None

    def append(self, row):
        e = row["event"]
        self.last_event = e
        self.counts[e] += 1
        if e == "state":
            self.states.append(row)
        elif e == "initial":
            self.timing_initial = row
        elif e == "slipx_initial":
            self.parameters = row["parameters"]
        elif e == "slipx_interval":
            self._slipx_interval(row)
        elif e == "slipx_latch_preflight":
            self.preflight.append(row)
        elif e == "plant_interval_cost":
            self.plant_times.append(row["integration_ns"] / NS)
        elif e == "release":
            self.releases[row["plan"]] = row
        elif e == "prepared":
            self.prepared[row["plan"]] = row
        elif e == "proposal":
            self.proposals[row["t"]] = row
        elif e == "application":
            self.receipts.append(row)
        elif e == "activation":
            self.activations[row["plan"]] = row
        elif e == "stitch_check":
            self.stitches.append(row)
        elif e == "optimizer_inspection":
            data = row.get("observation") or {}
            self.prepare_times.append(row["preparation_wall_s"])
            self.statuses[data.get("status", "unavailable")] += 1
            if data.get("success") is not True:
                self.failures.append("optimizer unsuccessful or unavailable")
            if data.get("solve_wall_s") is not None:
                self.solve_times.append(data["solve_wall_s"])
            if data.get("iterations") is not None:
                self.iterations.append(data["iterations"])
        elif e == "summary":
            self.final = row
        elif e in ("run_failed", "authority_stop", "slipx_interval_rejected"):
            self.stop[e] = {key: row[key] for key in
                            ("t", "reason", "handoff", "remaining_reserve_s", "pending_plan_id") if key in row}
        elif e == "finish":
            self.finish = row

    def _slipx_interval(self, row):
        target, steer = row["requested_body_force_n"], row["command"][0]
        previous = self.intervals[-1]["end_ns"] if self.intervals else 0
        if previous != row["start_ns"] or row["mode"] != MODE_A or not self.parameters:
            self.failures.append("invalid or incomplete Mode A interval coverage")
        if abs(target - self.parameters["mass_kg"] * row["command"][1]) > 1e-12:
            self.failures.append("body force target differs from exact native acceleration")
        self.plant_times.append(row["wall_s"])
        self.inverse_evaluations += row["inverse_evaluations"]
        inertia = self.parameters["yaw_inertia_kg_m2"]
        force_defect, moment_defect, rate_defect = 0., 0., 0.
        interval_evals = 0
        substep_time = previous
        for step in row["substeps"]:
            if step["start_ns"] != substep_time or not 0 < step["duration_ns"] <= 1_000_000:
                self.failures.append("invalid 1 ms substep timing")
            substep_time += step["duration_ns"]
            stages = step["stages"]
            if [stage["fraction"] for stage in stages] != [0., 0.5, 0.5, 1., 1.]:
                self.failures.append("missing or disordered RK4 diagnostic stages")
            dt = step["duration_ns"] / NS
            parts = []
            for stage in stages:
                if stage["status"] != "ok" or stage["steer"] != steer:
                    self.failures.append("stage status or steering hold mismatch")
                yaw = moment_parts(stage, self.parameters)
                parts.append(yaw)
                total_yaw = sum(yaw)
                moment_defect = max(moment_defect, abs(total_yaw - stage["yaw_moment"]))
                rate_defect = max(rate_defect, abs(total_yaw / inertia - stage["dr"]))
                force_defect = max(force_defect, abs(stage["body_fx"] - target))
                self.maximum_stage_grip = max(self.maximum_stage_grip, *stage["utilization"])
                self.minimum_stage_load = min(self.minimum_stage_load, *stage["fz"])
                self.maximum_stage_load = max(self.maximum_stage_load, *stage["fz"])
                self.maximum_slip_gap = max(self.maximum_slip_gap,
                                            *(abs(a - b) for a, b in zip(stage["alpha"], stage["alpha_lag"])))
                self.saturated_wheel_samples += sum(stage["saturated"])
                interval_evals += stage["evaluations"]
            self.stage_count += len(stages)
            self.moment_impulse += np.array([sum(weight * p for weight, p in zip((1, 2, 2, 1), axis))
                                            for axis in zip(*parts)]) * (dt / (6 * inertia))
        if substep_time != row["end_ns"] or interval_evals != row["inverse_evaluations"]:
            self.failures.append("substep coverage or inverse evaluation count mismatch")
        if abs(force_defect - row["max_residual_n"]) > 1e-12:
            self.failures.append("force residual summary differs from stages")
        self.force_defect = max(self.force_defect, force_defect)
        self.moment_defect = max(self.moment_defect, moment_defect)
        self.yaw_rate_defect = max(self.yaw_rate_defect, rate_defect)
        self.intervals.append(dict(start_ns=row["start_ns"], end_ns=row["end_ns"], command=row["command"],
                                   stage=stages[-1], parts=parts[-1], requested_force_n=target))

    def data(self):
        rows = self.states
        if self.finish and rows and self.finish["crossing_ns"] > rows[-1]["t"]:
            # A clipped logical crossing can lie inside the last plant interval.
            start, finish = rows[-1], self.finish
            fraction = (finish["crossing_ns"] - start["t"]) / (finish["endpoint_ns"] - start["t"])
            left = np.array(start["x"])
            delta = np.array(finish["endpoint_x"]) - left
            delta[3] = wrap(delta[3])
            rows = [*rows, dict(t=finish["crossing_ns"], x=(left + delta * fraction).tolist(),
                                clearance=finish["clearance"], utilization=finish["utilization"], u=start["u"])]
        if not rows:
            return None
        t = np.array([row["t"] / NS for row in rows])
        x = np.array([row["x"] for row in rows])
        target = np.array([[r[k] for k in ("e_y_ref_m", "e_psi_ref_rad", "v_ref_mps")]
                           for r in (self.reference.sample(s) for s in x[:, 4])])
        error = x[:, [5, 3, 0]] - target
        error[:, 1] = wrap(error[:, 1])
        return dict(t=t, x=x, target=target, error=error, rows=rows)

    def readback(self, verify_stitches):
        last_u = self.timing_initial.get("native", [0., 0.])
        last_time = 0
        travel, increment, application_map = [], [], {}
        for row in self.receipts:
            t, receipt = row["t"], row["receipt"]
            latched = receipt["native_latched"]
            u = [latched["delta"], latched["a_cmd"]]
            travel.append(profile.UPPER[0] - abs(u[0]))
            increment.append(profile.PHYSICAL_RATE * (t - last_time) / NS - abs(u[0] - last_u[0]))
            proposal = self.proposals.get(receipt["proposal_id"])
            if (receipt["disposition"] != "exact_native_latch" or t <= last_time
                    or abs(receipt["application_time"] - t / NS) > 1e-12 or not proposal
                    or t != proposal["t"] + round(NS * profile.APPLICATION_DELAY)
                    or any(x < lo or x > hi for x, lo, hi in zip(u, profile.LOWER, profile.UPPER))):
                self.failures.append("invalid native application receipt")
            if proposal and proposal["command"] != u:
                self.failures.append("receipt differs from proposal")
            application_map[t] = u
            last_u, last_time = u, t
        if increment and min(increment) < -1e-10:
            self.failures.append("native steering increment limit exceeded")
        if self.intervals:
            current = self.timing_initial.get("native", [0., 0.])
            preflight = {entry["t"]: entry for entry in self.preflight}
            used = set()
            for row in self.intervals:
                t = row["start_ns"]
                if t in application_map:
                    current = application_map[t]
                    checked = preflight.get(t)
                    if not checked or checked["native"] != current or abs(checked["residual_n"]) > FORCE_TOL_N:
                        self.failures.append("unbound or invalid SlipX latch preflight")
                    used.add(t)
                if current != row["command"]:
                    self.failures.append("Mode A interval does not use last exact-native receipt")
            if self.final and set(application_map) != used:
                self.failures.append("application receipt without held Mode A interval")
            if self.force_defect > FORCE_TOL_N or self.moment_defect > 1e-10 or self.yaw_rate_defect > 1e-8:
                self.failures.append("force realization or reconstructed yaw balance exceeds tolerance")
            if self.maximum_stage_grip > 1 + 1e-9 or self.minimum_stage_load <= 0:
                self.failures.append("invalid individual wheel load or grip budget")
            if self.states:
                closure = float(sum(self.moment_impulse) + self.states[0]["x"][2]
                                - self.intervals[-1]["stage"]["motion"][2])
                if abs(closure) > 1e-8:
                    self.failures.append("RK4 phase-accumulated yaw does not close to poststep truth")
        if verify_stitches:
            self._verify_stitches()
        return dict(steering_travel_margin_rad=min(travel, default=None),
                    steering_increment_margin_rad=min(increment, default=None))

    def _verify_stitches(self):
        by_time = {row["t"]: row for row in self.states}
        accepted_plans = set()
        for check in self.stitches:
            plan = check["plan"]
            t = check["t"]
            est_t = check.get("estimate_t")
            prepared = self.prepared.get(plan)
            release = self.releases.get(plan)
            if not prepared or not release or t != release["stitch"] or t not in by_time:
                self.failures.append("unbound stitch diagnostic")
                continue
            if est_t is not None and est_t != t - t % profile.TRACKER_NS:
                self.failures.append("stitch diagnostic does not use latest retained estimate")
            nominal = np.array(prepared["states"][0])
            logged_nominal = check.get("nominal_state")
            if logged_nominal is not None and not np.allclose(nominal, logged_nominal, rtol=0, atol=1e-9):
                self.failures.append("stitch nominal diagnostic differs from retained packet")
            available = True
            for stamp, key in ((t, "actual_error"), (est_t, "estimate_error")):
                recorded = check.get(key)
                if recorded is None or stamp not in by_time:
                    available = False
                    continue
                error = np.array(by_time[stamp]["x"]) - nominal
                error[3] = wrap(error[3])
                if not np.allclose(error, recorded, rtol=0, atol=1e-9):
                    self.failures.append("stitch residual differs from retained state and packet")
            if check["accepted"]:
                if not available:
                    self.failures.append("accepted stitch missing sampled or exact residual")
                if plan in accepted_plans or plan not in self.activations or self.activations[plan]["t"] != t:
                    self.failures.append("stitch diagnostic has inconsistent accepted activation")
                if available and np.any(np.abs(check["estimate_error"]) > np.array(profile.CONTINUITY) + 1e-10):
                    self.failures.append("accepted stitch exceeds frozen sampled continuity bound")
                accepted_plans.add(plan)
        if accepted_plans != set(self.activations):
            self.failures.append("activation missing a sampled and exact-time stitch diagnostic")


def load(path, reference):
    journal = Journal(reference)
    try:
        for row in read_rows(path):
            journal.append(row)
    except (EOFError, gzip.BadGzipFile, json.JSONDecodeError, OSError) as error:
        journal.failures.append(f"journal stream incomplete: {error}")
    return journal


def _basic_metrics(journal, data):
    base = dict(events=dict(journal.counts), optimizer_status=dict(journal.statuses),
                optimizer_iteration_range=plain_range(journal.iterations),
                optimizer_wall=time_stats(journal.solve_times),
                preparation_wall=time_stats(journal.prepare_times),
                plant_interval_wall=time_stats(journal.plant_times),
                latch_preflight_wall=time_stats([row["model_wall_s"] for row in journal.preflight
                                                 if "model_wall_s" in row]),
                activation_count=len(journal.activations), applied_count=len(journal.receipts),
                last_event=journal.last_event, stop=journal.stop, spatial_finish=journal.finish or None,
                effective_slipx=journal.parameters or None)
    if journal.stitches:
        base["activated_plans"] = sorted(journal.activations)
        for name, key in (("sampled", "estimate_error"), ("exact", "actual_error")):
            residuals = [c[key] for c in journal.stitches if c.get(key) is not None]
            base[f"stitch_{name}_peak_abs"] = np.max(np.abs(residuals), axis=0).tolist() if residuals else None
        base["stitch_checks"] = len(journal.stitches)
    if journal.intervals:
        base["slipx"] = dict(force_residual_peak_n=journal.force_defect,
                              inverse_evaluations=journal.inverse_evaluations,
                              individual_grip_peak=journal.maximum_stage_grip,
                              normal_load_range_n=[journal.minimum_stage_load, journal.maximum_stage_load],
                              max_geometric_relaxed_slip_gap_rad=journal.maximum_slip_gap,
                              saturated_wheel_evaluations=journal.saturated_wheel_samples,
                              diagnostic_stages=journal.stage_count,
                              max_balance_defect_nm=journal.moment_defect,
                              max_yaw_derivative_defect_radps2=journal.yaw_rate_defect,
                              yaw_rate_integral_radps=journal.moment_impulse.tolist(),
                              yaw_term_order=["front lateral", "rear lateral", "left longitudinal", "right longitudinal"])
    if data is None:
        return base
    t, x, error = (data[k] for k in ("t", "x", "error"))
    support = t[-1] - t[0]
    error_rms = np.sqrt(np.trapezoid(error**2, t, axis=0) / support).tolist() if support > 0 else None
    native_end = journal.finish.get("endpoint_x", x[-1])
    endpoint_target = journal.reference.sample(native_end[4])
    native_end_error = [native_end[5] - endpoint_target["e_y_ref_m"],
                        wrap(native_end[3] - endpoint_target["e_psi_ref_rad"]),
                        native_end[0] - endpoint_target["v_ref_mps"]]
    peak_error = np.maximum(np.max(abs(error), axis=0), np.abs(native_end_error)).tolist()
    base.update(end_s=float(t[-1]), progress_m=float(x[-1][4]), min_vx_mps=float(min(np.min(x[:, 0]), native_end[0])),
                min_clearance_m=min(r["clearance"] for r in data["rows"]),
                peak_native_grip_indicator=max(r["utilization"] for r in data["rows"]),
                rms_error=error_rms, peak_error=peak_error)
    sampled = [i for i, row in enumerate(data["rows"]) if row.get("active_nominal") is not None]
    if sampled:
        nominal = np.array([data["rows"][i]["active_nominal"] for i in sampled])
        residual = x[sampled] - nominal
        residual[:, 3] = wrap(residual[:, 3])
        data["prediction"] = dict(t=t[sampled], nominal=nominal, truth=x[sampled])
        base["active_prediction_at_state_events"] = dict(
            samples=len(sampled), rms_truth_minus_nominal=np.sqrt(np.mean(residual**2, axis=0)).tolist(),
            peak_abs_truth_minus_nominal=np.max(abs(residual), axis=0).tolist())
    measured, predicted, times = [], [], []
    for plan, packet in journal.prepared.items():
        if plan not in journal.activations:
            continue
        stitch = journal.releases[plan]["stitch"] / NS
        newer = min((r["t"] / NS for p, r in journal.activations.items() if p > plan), default=float("inf"))
        for i, node in enumerate(packet["states"]):
            when = stitch + i * profile.NODE_PERIOD
            if t[0] <= when <= t[-1] and when < newer - 1e-10:
                measured.append(np.array([np.interp(when, t, channel) for channel in x.T]))
                predicted.append(np.asarray(node))
                times.append(when)
    if times:
        residual = np.array(measured) - np.array(predicted)
        residual[:, 3] = wrap(residual[:, 3])
        data.setdefault("prediction", dict(t=np.array(times), nominal=np.array(predicted), truth=np.array(measured)))
        base["committed_active_node_prediction"] = dict(samples=len(times),
            rms_truth_minus_nominal=np.sqrt(np.mean(residual**2, axis=0)).tolist(),
            peak_abs_truth_minus_nominal=np.max(abs(residual), axis=0).tolist())
    return base


def _field(stage, key):
    return stage[key] if isinstance(stage, dict) else getattr(stage, key)


def inspect(path, reference, stage):
    """Read a single fresh stage and return a prospective quality-gate verdict."""
    journal = load(Path(path), reference)
    data = journal.data()
    metrics = _basic_metrics(journal, data)
    metrics.update(journal.readback(verify_stitches=True))
    failures = list(journal.failures)
    if journal.stop:
        failures.extend(journal.stop)
    if not journal.final or data is None:
        failures.append("no completed worker summary")
    else:
        target = _field(stage, "progress_m")
        duration = _field(stage, "duration_s")
        if target is None and (journal.finish or metrics["end_s"] != duration):
            failures.append("smoke did not complete the scheduled duration")
        if target is not None and (not journal.final.get("endpoint_reached") or not journal.finish
                                   or metrics["progress_m"] < target - 1e-6
                                   or metrics["end_s"] > duration):
            failures.append("spatial endpoint did not complete within the simulated budget")
        if metrics["min_vx_mps"] < SPEED_FLOOR:
            failures.append("qualified speed floor")
        if metrics["min_clearance_m"] < CLEARANCE:
            failures.append("minimum track clearance")
        if metrics["peak_error"][0] > PEAK_LATERAL or metrics["peak_error"][1] > PEAK_HEADING:
            failures.append("peak tracking bound")
        if 2 not in journal.activations or not any(p > 2 for p in journal.activations):
            failures.append("plan 2 activation and subsequent renewal not established")
        if not journal.receipts or journal.final["applications"] != len(journal.receipts):
            failures.append("incomplete exact-native application evidence")
        if journal.final["activations"] != len(journal.activations):
            failures.append("incomplete activation evidence")
        if journal.counts["optimizer_inspection"] != len(journal.releases):
            failures.append("optimizer readback count differs from request count")
        stage_id = _field(stage, "id")
        if stage_id != "5-v2-lap" and not journal.intervals:
            failures.append("missing SlipX force stages")
    return dict(passed=not failures, failures=unique(failures), summary=journal.final or None, metrics=metrics)


def _overlap(first, second, by_progress):
    grid_column = lambda data: data["x"][:, 4] if by_progress else data["t"]
    support = (grid_column(first), grid_column(second))
    low, high = max(arr[0] for arr in support), min(arr[-1] for arr in support)
    if high <= low:
        return None
    grid = np.linspace(low, high, 1001)
    columns = []
    for data, axis in zip((first, second), support):
        combined = np.column_stack((data["error"], data["x"]))
        columns.append(np.array([np.interp(grid, axis, v) for v in combined.T]))
    left, right = columns
    difference = left[3:] - right[3:]
    difference[3] = wrap(difference[3])
    return dict(start=float(low), finish=float(high),
                first_error_rms=np.sqrt(np.trapezoid(left[:3]**2, grid, axis=1) / (high - low)).tolist(),
                second_error_rms=np.sqrt(np.trapezoid(right[:3]**2, grid, axis=1) / (high - low)).tolist(),
                rms_actual_state_delta=np.sqrt(np.trapezoid(difference**2, grid, axis=1) / (high - low)).tolist(),
                peak_abs_actual_state_delta=np.max(abs(difference), axis=1).tolist())


def _finish_plot(fig, axes, path):
    for ax in axes.flat:
        ax.grid(alpha=.22)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(frameon=False, fontsize=8)
    fig.savefig(path, dpi=160)


def _tracking_plot(plt, output, data, keys, ref, file, title, common=False):
    entries = [key for key in keys if key in data]
    if not entries:
        return
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), layout="constrained")
    last = min(data[k]["t"][-1] for k in entries) if common else float("inf")
    for key in entries:
        series = data[key]
        indices = np.flatnonzero(series["t"] <= last + 1e-12)
        indices = indices[::max(1, len(indices) // 2000)]
        if len(indices) and not np.isclose(series["t"][indices[-1]], min(last, series["t"][-1]), atol=1e-5):
            end = np.flatnonzero(series["t"] <= last + 1e-12)[-1]
            if indices[-1] != end:
                indices = np.r_[indices, end]
        t, x, target, error = (series[name][indices] for name in ("t", "x", "target", "error"))
        color, label = COLORS[key], LABELS[key]
        axes[0, 0].plot(t, x[:, 0], color=color, label=label)
        axes[0, 0].plot(t, target[:, 2], "--", color=color, alpha=.6, lw=.8)
        axes[0, 1].plot(t, error[:, 0], color=color)
        axes[1, 0].plot(t, error[:, 1], color=color)
        clearance = [series["rows"][i]["clearance"] for i in indices]
        axes[1, 1].plot(t, clearance, color=color)
        world = [frenet_to_global(ref.track, row[4], row[5], row[3]) for row in x]
        axes[0, 2].plot([p.x for p in world], [p.y for p in world], color=color)
        ref_world = [frenet_to_global(ref.track, row[4], r[0], r[1]) for row, r in zip(x, target)]
        axes[0, 2].plot([p.x for p in ref_world], [p.y for p in ref_world], "--", color=color, alpha=.5, lw=.8)
        axes[1, 2].plot(x[:, 4], error[:, 2], color=color)
    for ax, ylabel in zip(axes.flat, ("Speed [m/s]", "Lateral error [m]", "World Y [m]",
                                     "Heading error [rad]", "Clearance [m]", "Speed error [m/s]")):
        ax.set(xlabel="Simulated time [s]", ylabel=ylabel)
    axes[0, 2].set(xlabel="World X [m]", aspect="equal")
    axes[1, 2].set(xlabel="Unwrapped progress [m]")
    axes[1, 1].axhline(CLEARANCE, color="k", lw=.8)
    fig.suptitle(title)
    _finish_plot(fig, axes, output / file)
    plt.close(fig)


def _dynamics_plot(plt, output, journal, data, key):
    if not journal.intervals or not data:
        return
    available = len(journal.intervals)
    entries = journal.intervals[::max(1, available // 2800)]
    if entries[-1] is not journal.intervals[-1]:
        entries.append(journal.intervals[-1])
    rows = [entry["stage"] for entry in entries]
    t = np.array([entry["end_ns"] / NS for entry in entries])
    fig, axes = plt.subplots(3, 3, figsize=(14, 9), layout="constrained")
    ax = axes.flat
    ax[0].plot(data["t"], data["x"][:, 2], color="black", lw=1, label="Truth")
    if "prediction" in data:
        prediction = data["prediction"]
        ax[0].scatter(prediction["t"], prediction["nominal"][:, 2], s=4,
                      color="tab:orange", label="Active nominal node")
    if journal.stitches:
        tx = [row["t"] / NS for row in journal.stitches]
        for key_name, label, style in (("estimate_error", "Sampled", "-"), ("actual_error", "Exact time", "--")):
            yaw = [row[key_name][2] if row.get(key_name) is not None else np.nan for row in journal.stitches]
            ax[1].plot(tx, yaw, style, label=label)
        for limit in (profile.CONTINUITY[2], -profile.CONTINUITY[2]):
            ax[1].axhline(limit, color="black", alpha=.45, lw=.8)
    else:
        rows_for_plot = list(journal.activations.values())
        ax[1].plot([r["t"] / NS for r in rows_for_plot], [r["actual_error"][2] for r in rows_for_plot],
                   "+", label="Exact time")
    parts = np.array([entry["parts"] for entry in entries])
    for i, label in enumerate(("Front lateral", "Rear lateral", "Left longitudinal", "Right longitudinal")):
        ax[2].plot(t, parts[:, i], lw=.9, label=label)
    for wheel, color, i in zip(("FL", "FR", "RL", "RR"), ("tab:blue", "tab:orange", "tab:green", "tab:red"), range(4)):
        for panel, channel in zip((3, 4, 5, 6), ("fx", "fy", "fz", "utilization")):
            ax[panel].plot(t, [row[channel][i] for row in rows], color=color, lw=.8, label=wheel)
        ax[7].plot(t, [row["alpha"][i] - row["alpha_lag"][i] for row in rows], color=color, lw=.8)
    ax[8].plot(t, [entry["requested_force_n"] for entry in entries], label="Requested")
    ax[8].plot(t, [row["body_fx"] for row in rows], "--", lw=.8, label="Realized")
    for panel, ylabel in zip(axes.flat, ("Yaw rate [rad/s]", "Stitch yaw residual [rad/s]", "Yaw moment [N·m]",
                                       "Wheel Fx [N]", "Wheel Fy [N]", "Wheel load [N]", "Wheel grip utilization",
                                       "Geometric − relaxed slip [rad]", "Net body Fx [N]")):
        panel.set(xlabel="Simulated time [s]", ylabel=ylabel)
    fig.suptitle(LABELS[key] + " · vehicle dynamics and authority")
    _finish_plot(fig, axes, output / (key + "-dynamics.png"))
    plt.close(fig)


def _command_plot(plt, output, journal, key):
    if not journal.receipts or not journal.proposals:
        return
    fig, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained")
    native = journal.receipts
    proposals = list(journal.proposals.values())
    pn = np.array([r["t"] / NS for r in proposals])
    nominal = np.array([r["nominal"] for r in proposals])
    applied = np.array([[r["receipt"]["native_latched"][name] for name in ("delta", "a_cmd")] for r in native])
    applied_time = [r["t"] / NS for r in native]
    for i, units in enumerate(("rad", "m/s²")):
        axes[i, 0].plot(pn, nominal[:, i], label="NMPC nominal")
        axes[i, 0].step(applied_time, applied[:, i], where="post", label="Native applied")
        inspected = [(r["t"] / NS, r["tracker"]["desired"][i]) for r in proposals
                     if r.get("tracker") and r["tracker"].get("desired")]
        if inspected:
            time, value = zip(*inspected)
            axes[i, 0].plot(time, value, ":", lw=.9, label="TVLQR desired")
            mask = [j for j, r in enumerate(proposals) if r.get("tracker") and r["tracker"].get("desired")]
            correction = np.array([proposals[j]["tracker"]["desired"][i] -
                                   proposals[j]["tracker"]["nominal"][i] for j in mask])
            axes[i, 1].plot(time, correction)
        axes[i, 0].set(xlabel="Simulated time [s]", ylabel=units)
        axes[i, 1].set(xlabel="Simulated time [s]", ylabel=f"Desired minus nominal [{units}]")
    fig.suptitle(LABELS[key] + " · nominal, feedback and applied commands")
    _finish_plot(fig, axes, output / (key + "-commands.png"))
    plt.close(fig)


def render(campaign, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ref = source_inputs()
    output.mkdir(parents=True, exist_ok=True)
    files = {"C1-retained": HISTORICAL / "1_C1_3s.jsonl.gz",
             "C2-SPOOL-retained": HISTORICAL / "2_C2_3s.jsonl.gz"}
    for key in list(LABELS)[2:]:
        for suffix in (".jsonl.gz", ".jsonl"):
            candidate = campaign / (key + suffix)
            if candidate.exists():
                files[key] = candidate
                break
    metrics, data = {}, {}
    for key, file in files.items():
        journal = load(file, ref)
        series = journal.data()
        metrics[key] = _basic_metrics(journal, series)
        metrics[key].update(journal.readback(verify_stitches=not key.endswith("-retained")))
        metrics[key]["evidence_flags"] = unique(journal.failures)
        if series:
            data[key] = series
        if not key.endswith("-retained") and series:
            _dynamics_plot(plt, output, journal, series, key)
            _command_plot(plt, output, journal, key)
    pairs = (("C2-SPOOL-retained", "1-open-smoke"), ("C1-retained", "1-open-smoke"),
             ("C1-retained", "2-final-smoke"), ("1-open-smoke", "2-final-smoke"),
             ("4-final-lap", "5-v2-lap"))
    comparisons = {}
    for former, latter in pairs:
        if former in data and latter in data:
            comparisons[f"{former}__{latter}"] = dict(
                common_time_s=_overlap(data[former], data[latter], False),
                common_progress_m=_overlap(data[former], data[latter], True))
    _tracking_plot(plt, output, data, list(LABELS)[:4], ref, "common-reset.png",
                   "Differential isolation · common observed interval", common=True)
    _tracking_plot(plt, output, data, ("C1-retained", "1-open-smoke", "2-final-smoke"), ref,
                   "smokes.png", "Rolling 3 s smokes and retained bicycle control", common=True)
    _tracking_plot(plt, output, data, ("3-final-section",), ref, "section.png", "Representative track section")
    _tracking_plot(plt, output, data, ("4-final-lap", "5-v2-lap"), ref, "laps.png", "Full-lap attempts")
    (output / "analysis.json").write_text(json.dumps(dict(traces=metrics, comparisons=comparisons),
                                                     indent=2, allow_nan=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.campaign, args.output)


if __name__ == "__main__":
    main()
