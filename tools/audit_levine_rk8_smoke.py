"""Optimizer-free acceptance readback of the one authorized Levine RK4×8 run."""

import argparse
import json
import sys
from pathlib import Path


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.startswith("{")]


def unpack(field):
    return np.frombuffer(bytes.fromhex(field["f64le"]), dtype="<f8").reshape(field["shape"])


def same(left, right):
    np.testing.assert_array_equal(left, right)


def plant_readback(
    ticks,
    samples,
    apps,
    track,
    params,
    tire,
    problem,
    origin,
    hold,
    order,
    *,
    exploratory,
    warnings,
):
    """Replay only the retained native input and time grid, with no controller."""
    model = DynamicBicycleV2(params, track, tire_physics=tire)
    screen = (
        NumericalDiagnostics(problem.model) if exploratory else NumericalNeighborhood(problem.model)
    )
    probes = []
    x = np.array([samples[origin]["state"][key] for key in order])
    held = [hold["native_latched"][key] for key in ("delta", "a_cmd")]
    acts = {row["time_ns"]: row["receipt"]["native_latched"] for row in apps}
    clearance, utilization = [], []

    def warn(scope, values):
        if values:
            probes.append(
                dict(
                    event="numerical_warning",
                    time_ns=now,
                    severity="warning",
                    scope=scope,
                    values=values,
                    state=x.tolist(),
                )
            )

    def observe(scope):
        g = track.sample(x[4])
        if exploratory:
            warn(scope, screen.observe(scope, x, held, g.curvature))
        else:
            screen.observe(x, held, g.curvature)
        clearance.append(min(g.left_width - x[5], g.right_width + x[5]))
        d = model.diagnostics(x, held)
        utilization.append(max(d.front_combined_utilization, d.rear_combined_utilization))

    now = origin
    for tick in ticks:
        target = tick["time_ns"]
        if target > now:
            before, dt = x, (target - now) / 1e9
            x = model.step(before, held, dt)
            now = target
            if exploratory:
                warn("plant_integration", screen.plant_step(model, before, held, dt, x))
        observe("plant_boundary")
        if now in acts:
            held = [acts[now][key] for key in ("delta", "a_cmd")]
            observe("native_latch")
        if now in samples:
            same(x, [samples[now]["state"][key] for key in order])
    assert min(clearance) > 0 and max(utilization) <= 1 + 1e-9
    if warnings is not None:
        assert probes == warnings
    return dict(
        diagnostics=screen.summary(),
        min_cg_clearance_m=min(clearance),
        max_grip_utilization=max(utilization),
        terminal_state=x.tolist(),
    )


def audit(run, sdk):
    trace = records(run / "smoke/journal.jsonl")
    worker = records(run / "smoke/worker.log")
    ledger = json.loads((run / "launcher.json").read_text())
    assert ledger["outer_wall_s"] <= 75.0
    manifest = json.loads((sdk / "composition.json").read_text())
    track, reference, _ = admit_reference()
    assets = sdk / "_apex_sdk/assets"
    params, tire, _, _ = load_configuration(assets / "vehicle.json")
    problem = make_problem(params, tire)
    assert graph_identity(problem) == manifest["prediction"]
    model_step = ActuationPredictor(problem.model, track).step
    terminal = TerminalSchedule(params)
    origin = 10_000_000
    exploratory = any(row["event"] == "exploratory_configuration" for row in trace)
    diagnostic = NumericalDiagnostics(problem.model, prediction=True) if exploratory else None
    retained_plan7 = None
    terms = {"vx", "vy", "r", "e_psi", "s_abs", "e_y"}
    state_order = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
    ground_truth = {
        row["time_ns"]: row["feedback"] for row in trace if row["event"] == "ground_truth"
    }
    initial_hold = [row["report"] for row in trace if row["event"] == "startup_hold"]
    if initial_hold:
        assert len(initial_hold) == 1 and initial_hold[0]["time_ns"] == origin
    plans = {}
    packets = {}
    rejected_admitted = {}
    dispatch = {row["plan_id"]: row for row in worker if row["event"] == "dispatch"}
    for row in worker:
        if row["event"] != "prepare_result":
            continue
        request = row["request"]
        plan = request["plan_id"]
        assert plan == row["plan_id"] and plan not in plans
        assert request["release_ns"] == dispatch[plan]["release_ns"]
        assert request["stitch_ns"] == dispatch[plan]["stitch_ns"]
        assert request["predecessor"] == dispatch[plan]["predecessor"]
        assert request["origin_ns"] == origin
        sample_id, stamp = request["estimate_key"]
        feedback = ground_truth[stamp]
        assert feedback["sample_id"] == sample_id
        assert set(feedback["state"]) == terms
        same(request["source_state"], [feedback["state"][key] for key in state_order])
        if plan == 1:
            hold = initial_hold[0]["native_latched"]
            same(request["previous"], [hold["delta"], hold["a_cmd"]])
            assert request["warm_seed_le"] is None and request["first_bound"] is None
        else:
            predecessor = request["predecessor"]
            assert predecessor == plan - 1
            assert request["warm_seed_le"] == plans[predecessor]["admitted_seed_le"]
            target_time = (request["stitch_ns"] - origin) / 1e9
            timeline = Timeline((packets[predecessor],))
            anchor, previous, _ = timeline.anchor(target_time)
            prior = preceding_step(timeline, target_time, 0.1)
            same(anchor, request["anchor"])
            same(previous, request["previous"])
            assert prior.knot_s == request["predecessor_knot"]
            assert 0.9 * prior.elapsed_s == request["first_bound"]
        optimizer = row["optimizer"]
        preview = make_preview(
            track, params, reference, request["anchor"][4], 8, 0.1, racing_reference=reference
        )
        if optimizer is not None:
            anchor = np.asarray(request["anchor"])
            previous = np.asarray(request["previous"])
            param = problem.parameter_vector(
                anchor, previous, preview, terminal.matrix(preview.values[3, -1])
            )
            same(param, unpack(optimizer["parameters"]))
            if plan == 1:
                seed = problem.cold_start(anchor, previous, preview)
            else:
                old = bytes.fromhex(request["warm_seed_le"])
                seed = shift_solution(*problem.unpack(np.frombuffer(old, dtype="<f8")), anchor)
            same(problem.pack(*seed), unpack(optimizer["initial"]))
            assert optimizer["options"] == {**DEFAULT_OPTIONS, "ipopt.warm_start_init_point": "yes"}
            assert 0 <= optimizer["statistics"]["iterations"] <= 100
            with steering_bounds(problem, request["first_bound"]):
                for name in ("lbx", "ubx", "lbg", "ubg"):
                    same(getattr(problem, name), unpack(optimizer[name]))
                if row["packet_valid"]:
                    assert optimizer["success"] and row["admission"]["accepted"]
                    assert row["warm_start"] is (plan > 1)
                    raw = unpack(optimizer["native_result"]["x"])
                    valid, result = admit_optimizer_output(problem, raw, param, anchor, preview)
                    assert result["accepted"]
                    same(valid, np.frombuffer(bytes.fromhex(row["admitted_seed_le"]), dtype="<f8"))
                    state, command, slack = problem.unpack(valid)
                    assert np.max(slack) <= 1e-6
                    times = unpack(row["packet_timestamps"])
                    assert round(times[0] * 1e9) + origin == request["stitch_ns"]
                    gain_times = unpack(row["gain_times"])
                    packet = TrajectoryPacket(
                        plan,
                        0.0,
                        0.0,
                        times[0],
                        0.0,
                        times,
                        state.T,
                        command.T,
                        request["source_state"],
                        anchor,
                        optimizer["status"],
                        0.0,
                        0.0,
                        gain_times=gain_times,
                        gains=unpack(row["gain_values"]),
                        curvatures=unpack(row["packet_curvatures"]),
                    )
                    packets[plan] = dense(packet, model_step, DENSE_STEP_S, 6.0)
                    if exploratory:
                        assert (
                            read_prediction(diagnostic, problem, packets[plan])
                            == row["numerical_diagnostics"]
                        )
                    else:
                        nominal = NumericalNeighborhood(problem.model).prediction(
                            problem, packets[plan]
                        )
                        assert nominal == row["neighborhood"]
                elif row["admission"] and row["admission"]["accepted"]:
                    raw = unpack(optimizer["native_result"]["x"])
                    z, verified = admit_optimizer_output(problem, raw, param, anchor, preview)
                    assert optimizer["success"] and verified["accepted"]
                    state, command, slack = problem.unpack(z)
                    assert np.max(slack) <= 1e-6
                    stages = [
                        np.asarray(problem.transition(x, u, k)[1])
                        for x, u, k in zip(state.T[:-1], command.T, preview.values[0])
                    ]
                    first_breach = None
                    screen = NumericalNeighborhood(problem.model)
                    for interval, stage in enumerate(stages):
                        for index, x in enumerate(stage.T):
                            try:
                                screen.observe(x, command.T[interval], preview.values[0, interval])
                            except ValueError as error:
                                reason = (
                                    f"PREPARATION_FAILED: interval {interval}, "
                                    f"stage {index}: {error}"
                                )
                                assert reason == row["reason"]
                                first_breach = dict(
                                    interval=interval, stage=index, state=x.tolist(), reason=reason
                                )
                                break
                        if first_breach is not None:
                            break
                    assert first_breach is not None
                    if plan == 7:
                        times = (
                            (request["release_ns"] - origin) / 1e9
                            + (request["stitch_ns"] - request["release_ns"]) / 1e9
                            + np.arange(9) * 0.1
                        )
                        gain_times = np.arange(times[0], times[-1] - 1e-9, 0.01)
                        packet = TrajectoryPacket(
                            plan,
                            0.0,
                            0.0,
                            times[0],
                            0.0,
                            times,
                            state.T,
                            command.T,
                            request["source_state"],
                            anchor,
                            optimizer["status"],
                            0.0,
                            0.0,
                            gain_times=gain_times,
                            gains=np.zeros((len(gain_times), 4)),
                            curvatures=preview.values[0],
                        )
                        retained_plan7 = read_prediction(
                            NumericalDiagnostics(problem.model, prediction=True),
                            problem,
                            dense(packet, model_step, DENSE_STEP_S, 6.0),
                        )
                    rejected_admitted[plan] = dict(
                        first_breach=first_breach,
                        minimum_prediction_stage_vx_mps=min(float(g[0].min()) for g in stages),
                        frozen_admission_recomputed=True,
                        ipopt_iterations=optimizer["statistics"]["iterations"],
                        primal_infeasibility=optimizer["statistics"]["primal_infeasibility"],
                    )
        else:
            assert not row["packet_valid"]
        plans[plan] = row
    ipc = [row for row in trace if row["event"] == "ipc"]
    ticks = [row for row in ipc if row["op"] == "tick"]
    assert [row["reply"]["seq"] for row in ipc] == list(range(len(ipc)))
    assert len({row["reply"]["epoch"] for row in ipc}) <= 1
    for current, following in zip(ticks, ticks[1:]):
        t, end = current["time_ns"], following["time_ns"]
        due = current["reply"]["next_ns"]
        assert 0 < end - t <= 5_000_000
        assert due is None or end <= due
    activations = [row for row in trace if row["event"] == "activation_observed"]
    assert [row["plan_id"] for row in activations] == list(range(1, len(activations) + 1))
    for row in activations:
        event = plans[row["plan_id"]]
        assert event["packet_valid"] and event["stitch_ns"] == row["time_ns"]
        assert (
            ticks
            and next(r["reply"]["active_plan_id"] for r in ticks if r["time_ns"] == row["time_ns"])
            == row["plan_id"]
        )
    permits = [row for row in ipc if row["op"] == "permit" and "error" not in row["reply"]]
    acks = [row for row in ipc if row["op"] == "receipt" and "error" not in row["reply"]]
    apps = [row for row in trace if row["event"] == "native_applied"]
    offers = {
        row["time_ns"]: row["reply"]["proposal"] for row in ticks if "proposal" in row["reply"]
    }
    slew = 0.0
    previous_delta, previous_time = 0.0, origin
    for i, (permit, ack, app) in enumerate(zip(permits, acks, apps), 1):
        t, shown, latch = permit["time_ns"], permit["reply"], app["receipt"]
        assert t == ack["time_ns"] == app["time_ns"] == round(latch["application_time"] * 1e9)
        assert latch["disposition"] == "exact_native_latch"
        assert all(
            latch[k] == shown[k]
            for k in ("schema", "session", "endpoint_id", "application_id", "proposal_id")
        )
        assert latch["application_id"] == i and latch["native_latched"] == shown["command"]
        proposal = offers[shown["proposal_id"]]
        assert shown["proposal_id"] + 5_000_000 == t < proposal["valid_until_ns"]
        delta, a_cmd = latch["native_latched"]["delta"], latch["native_latched"]["a_cmd"]
        assert -0.4 <= delta <= 0.4 and -3 <= a_cmd <= 2
        slew = max(slew, abs(delta - previous_delta) / ((t - previous_time) / 1e9))
        previous_delta, previous_time = delta, t
    assert slew <= 1 + 1e-9
    summaries = [row for row in trace if row["event"] == "summary"]
    result = "failed_contained"
    if ledger["exit_code"] == 0:
        assert (
            len(summaries) == 1 and len(activations) >= 3 and len(permits) == len(acks) == len(apps)
        )
        assert ticks[-1]["time_ns"] - origin == 5_000_000_000
        assert len(ground_truth) == 501
        assert len(apps) == summaries[0]["native_receipts"] > 0
        assert not any(row["reply"]["halted"] for row in ticks)
        assert summaries[0]["min_centerline_clearance_m"] > 0
        assert summaries[0]["max_axle_utilization"] <= 1 + 1e-9
        if exploratory:
            assert summaries[0]["result"] == "exploratory_completed"
            assert summaries[0]["numerical_qualification"] == "not_assessed"
            assert all(row["packet_valid"] for row in plans.values())
        else:
            assert summaries[0]["neighborhood"]["max_fast_substep_gain"] < 1
        assert len(offers) - len(apps) - summaries[0]["cancelled"] in (0, 1)
        result = "exploratory_completed" if exploratory else "pass"
    assert len(permits) == len(acks) == len(apps)
    cancellations = [row for row in trace if row["event"] == "selection_expired"]
    if rejected_admitted:
        stopped = [row for row in trace if row["event"] == "containment"]
        assert len(stopped) == 1 and ticks[-1]["reply"]["halted"]
        assert max(row["time_ns"] for row in apps) < stopped[0]["time_ns"]
        assert len(offers) == len(apps) + len(cancellations) + 1
    observed = [entry["metrics"] for entry in trace if entry["event"] == "ground_truth"]
    tracking = {}
    for key in ("lateral_error_m", "heading_error_rad", "speed_error_mps"):
        series = np.array([row[key] for row in observed])
        if series.size:
            tracking[key] = dict(
                rms=float(np.sqrt(np.mean(series**2))), peak_abs=float(np.max(abs(series)))
            )
    stats = [row["optimizer"]["statistics"] for row in plans.values() if row["optimizer"]]
    optimizer_wall = [
        row["optimizer"]["optimizer_wall_s"] for row in plans.values() if row["optimizer"]
    ]
    preparation_wall = [row["wall_s"] for row in plans.values()]
    plant_warnings = [row for row in trace if row["event"] == "numerical_warning"]
    return dict(
        result=result,
        retained_plan7=retained_plan7,
        prediction_diagnostics={
            plan: row["numerical_diagnostics"]["summary"]
            for plan, row in plans.items()
            if (row.get("numerical_diagnostics") or {}).get("summary")
        },
        warning_episodes=list(
            warning_episodes(plans, plant_warnings, activations, apps, ticks, origin)
        ),
        plant_boundary_readback=plant_readback(
            ticks,
            ground_truth,
            apps,
            track,
            params,
            tire,
            problem,
            origin,
            initial_hold[0],
            state_order,
            exploratory=exploratory or retained_plan7 is not None,
            warnings=plant_warnings if exploratory else None,
        )
        if ticks and ground_truth and initial_hold
        else None,
        ledger=ledger,
        last_simulation_ns=ticks[-1]["time_ns"] if ticks else None,
        captured_requests=len(plans),
        pending_dispatches=sorted(set(dispatch) - set(plans)),
        valid_packets=len(packets),
        exact_activations=len(activations),
        offers=len(offers),
        receipts=len(apps),
        cancelled=len(cancellations),
        sample_tracking=tracking,
        min_sampled_cg_clearance_m=min((r["sampled_clearance_m"] for r in observed), default=None),
        max_sampled_grip_utilization=max((r["grip_utilization"] for r in observed), default=None),
        sampled_plant_vx_range_mps=[
            min(row["state"]["vx"] for row in ground_truth.values()),
            max(row["state"]["vx"] for row in ground_truth.values()),
        ]
        if ground_truth
        else None,
        rejected_admitted=rejected_admitted,
        max_slew_radps=slew,
        truth_samples=len(ground_truth),
        max_ipopt_iterations=max((row["iterations"] for row in stats), default=None),
        optimizer_wall_s_min_median_max=spread(optimizer_wall),
        preparation_wall_s_min_median_max=spread(preparation_wall),
        prediction_diagnostic_wall_s_min_median_max=spread(
            [
                row["numerical_diagnostics_wall_s"]
                for row in plans.values()
                if row.get("numerical_diagnostics_wall_s") is not None
            ]
        ),
        optimizer_wall_s_total=sum(optimizer_wall),
        preparation_wall_s_total=sum(preparation_wall),
        final_prepare_statuses={k: row["reason"] for k, row in plans.items()},
        summary=summaries[0] if summaries else None,
        containment=[row for row in trace if row["event"] == "containment"],
    )


def read_prediction(screen, problem, packet):
    samples = [packet.sample(time) for time in packet.gain_times]
    return screen.prediction(problem, packet, samples)


def warning_episodes(plans, plant, activations, apps, ticks, origin):
    """Report sampled warning spans and continued observed operation."""
    rows = []
    for plan, row in plans.items():
        diagnostics = row.get("numerical_diagnostics") or {}
        rows.extend(
            dict(item, plan_id=plan, time_ns=origin + item["time_from_origin_ns"])
            for item in diagnostics.get("warnings", ())
        )
    rows.extend(plant)
    groups = {}
    for row in rows:
        for name, value in row["values"].items():
            key = (row.get("plan_id"), row["scope"], name, row["severity"])
            groups.setdefault(key, []).append((row["time_ns"], value))
    final_tick = ticks[-1]["time_ns"] if ticks else None
    active_intervals = {}
    for i, row in enumerate(activations):
        end = activations[i + 1]["time_ns"] if i + 1 < len(activations) else final_tick
        active_intervals[row["plan_id"]] = (row["time_ns"], end)
    for (plan, scope, metric, severity), points in groups.items():
        points.sort(key=lambda point: point[0])
        # Split by gaps beyond the sampling cadence of this scope.
        gap = 100_000_000 if scope == "shooting" else 10_000_000
        start = 0
        for i in range(1, len(points) + 1):
            if i < len(points) and points[i][0] - points[i - 1][0] <= gap:
                continue
            subset = points[start:i]
            values = [value for _, value in subset if value is not None]
            first, last = subset[0][0], subset[-1][0]
            start = i
            authority = active_intervals.get(plan)
            yield dict(
                plan_id=plan,
                sampled_on="predicted_path" if plan is not None else "observed_plant",
                plan_active_ns=authority,
                predicted_samples_during_plan_authority=sum(
                    authority is not None and authority[0] <= time < authority[1]
                    for time, _ in subset
                )
                if plan is not None
                else None,
                scope=scope,
                metric=metric,
                severity=severity,
                first_ns=first,
                last_ns=last,
                sampled_span_ns=last - first,
                samples=len(subset),
                unavailable_samples=len(subset) - len(values),
                peak=max(values, default=None),
                next_activation_ns=next(
                    (r["time_ns"] for r in activations if r["time_ns"] > last), None
                ),
                native_receipts_after=sum(r["time_ns"] > last for r in apps),
                run_last_tick_ns=final_tick,
            )


def spread(times):
    return [min(times), float(np.median(times)), max(times)] if times else None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--run", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(args.sdk))
    from apex_sim import _set_single_thread

    _set_single_thread()
    import numpy as np
    from _apex_sdk._vendor.fixture_plant import DynamicBicycleV2
    from _apex_sdk.composition import admit_reference, graph_identity, make_problem
    from _apex_sdk.exploratory import NumericalDiagnostics
    from _apex_sdk.preparation import DENSE_STEP_S, steering_bounds
    from _apex_sdk.qualification import NumericalNeighborhood

    from apex.control.m1.nominal import Timeline, dense, preceding_step
    from apex.control.mpc.admission import admit_optimizer_output
    from apex.control.mpc.cost import TerminalSchedule
    from apex.control.mpc.preview import make_preview
    from apex.control.mpc.warm_start import shift_solution
    from apex.control.trajectory.packet import TrajectoryPacket
    from apex.control.trajectory.prediction import ActuationPredictor
    from apex.optimization.solvers.ipopt import DEFAULT_OPTIONS
    from apex.physics_v2.config import load_configuration

    print(json.dumps(audit(args.run, args.sdk), indent=2, sort_keys=True, allow_nan=False))
