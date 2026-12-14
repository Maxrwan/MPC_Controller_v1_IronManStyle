"""Read the source-bound sustained journals. No IPOPT or closed-loop calls."""

from collections import Counter

import numpy as np
from physics_refinement_v2.evidence import atomic_json
from task007d.forensics import packet_from_record

from apex.control.trajectory.tracker import LATERAL, TVLQR
from apex.models.errors import ModelValidationError
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.reference import reference_state
from apex.state import STATE_NAMES
from experiments.a1.runtime import inputs
from experiments.a1_pi.benchmark import distribution

from .campaign import history, read
from .contract import APPLY, DELAY, HISTORICAL_PROGRESS, NOMINAL, OUT, TRACKER, diagnostic
from .linear import (
    SCALE,
    U_SCALE,
    central_difference,
    controllability,
    full_feedback,
    gain_grid,
    riccati,
    transition,
    wrapped_error,
)

TOL = 1e-8
HORIZONS = (1, 5, 10, 20)
CHANNELS = list(STATE_NAMES)


def rms(values):
    return np.sqrt(np.mean(np.square(values), axis=0))


def state_row(row, prefix=""):
    return np.array([row[prefix + name] for name in CHANNELS])


def array_summary(array):
    return dict(rms=rms(array), absolute_max=np.max(np.abs(array), axis=0))


def gain_index(times, nominal_time):
    return int(
        np.clip(np.searchsorted(times, nominal_time + 1e-10, side="right") - 1, 0, len(times) - 1)
    )


def timeline(rows, handoffs, journal):
    packets = {row["plan_id"]: row for row in rows.get("packets", [])}
    completion = {event["plan_id"]: event for event in handoffs if event["accepted"]}
    initial = packets.get(0)
    if initial is None or not rows.get("states") or rows["states"][0]["plan_id"] != 0:
        return []
    records = {
        r["payload"]["event"]["plan_id"]: r["payload"].get("candidate")
        for r in journal["records"]
        if r["kind"] == "handoff"
    }
    entries = [(0.0, packet_from_record(initial), 0.0, None)]
    for pid, event in completion.items():
        packet = packet_from_record(packets[pid])
        encoded = records.get(pid) or {}
        mapping = encoded.get("alignment")
        if packets[pid].get("experimental_mode") and mapping is None:
            raise ValueError(
                f"CT-READ-ALIGN-01: accepted clipped packet {pid} missing original mapping"
            )
        offset = 0.0 if mapping is None else mapping["retiming_offset_s"]
        entries.append((event["time"], packet, offset, event))
    return sorted(entries, key=lambda value: value[0])


def metrics_at_events(entries, rows, tvlqr, plant, model, case):
    controls = rows.get("controls", [])
    control_times = np.array([row["time"] for row in controls])
    history_rows, jumps, local, anchors, diagnostics = [], [], [], [], []
    max_gain, max_symmetry, max_identity, min_eigenvalue = 0.0, 0.0, 0.0, np.inf
    preceding = None
    n_applied = len(controls)
    lower = np.array(
        [-plant.parameters.maximum_steering_angle, -plant.parameters.maximum_braking_deceleration]
    )
    upper = np.array(
        [plant.parameters.maximum_steering_angle, plant.parameters.maximum_acceleration]
    )
    speed_kp = 1.0
    sat = np.zeros(2, dtype=int)
    steer_rate_clamp = app_rate_clamp = 0
    previous_applied = np.array(
        [
            rows["plans"][0]["prepositioned_control"],
            *[[row["delta"], row["a_cmd"]] for row in controls],
        ]
    )
    for idx, row in enumerate(controls):
        desired = np.array(
            [
                row["nominal_delta"] + row["delta_correction"],
                row["nominal_a_cmd"] + row["acceleration_correction"],
            ]
        )
        requested = np.array([row["requested_delta"], row["requested_a_cmd"]])
        applied = np.array([row["delta"], row["a_cmd"]])
        bounded = np.clip(desired, lower, upper)
        sat += np.abs(bounded - desired) > TOL
        steer_rate_clamp += abs(bounded[0] - requested[0]) > TOL
        app_rate_clamp += abs(applied[0] - requested[0]) > TOL
    step = model.rk4(TRACKER, 2)
    anchor_bins = set()

    def valid(state, command, curvature):
        if state[4] < 0:
            return False  # Canonical absolute progress forbids a two-sided start stencil.
        if not (np.all(command > lower + 1e-6) and np.all(command < upper - 1e-6)):
            return False
        if np.max(np.abs(np.asarray(model.longitudinal_domain(command)))) >= 1 - 1e-6:
            return False
        _, substates = step(state, command, curvature)
        for rk in np.asarray(substates).T:
            z = np.asarray(model.domain(rk, curvature)).ravel()
            if not (
                np.isfinite(rk).all()
                and np.isfinite(z).all()
                and rk[4] >= 0
                and z[0] > 0.5 + 1e-5
                and z[1] > 0.01 + 1e-5
            ):
                return False
            try:
                report = plant.diagnostics(rk, command)
            except ModelValidationError:
                return False
            if max(report.front_combined_utilization, report.rear_combined_utilization) >= 1 - 1e-6:
                return False
        return True

    for i, (accepted, packet, offset, event) in enumerate(entries):
        ending = entries[i + 1][0] if i + 1 < len(entries) else rows["states"][-1]["time"] + 1e-10
        times, aa, bb, tuples = gain_grid(tvlqr, packet)
        al, bl = aa[:, LATERAL][:, :, LATERAL], bb[:, LATERAL, :1]
        p, gains, residuals = riccati(al, bl, tvlqr.q, tvlqr.r)
        n = min(len(times), len(packet.gain_times))
        stored_indices = np.searchsorted(times, packet.gain_times[:n] + 1e-10, side="right") - 1
        error_gain = float(np.max(np.abs(packet.gains[:n] - gains[stored_indices, 0, :])))
        defined_grid = len(times) == len(packet.gain_times) and np.allclose(
            times, packet.gain_times, rtol=0, atol=1e-9
        )
        allowed = defined_grid and error_gain <= 1e-8 and residuals["max_bellman_residual"] <= 1e-8
        if not allowed:
            item = diagnostic(
                "CT-RIC-01",
                "offline gain-grid reconstruction",
                "stored gain identity and Riccati residual",
                dict(same_grid=True, gain_max=1e-8, bellman_max=1e-8),
                dict(same_grid=defined_grid, gain=error_gain, **residuals),
                case=case,
                time=accepted,
                packet=packet.plan_id,
                operation="evaluate candidate energy",
                disposition="censored for this packet",
            )
            diagnostics.append(item)
            preceding = None
            continue
        max_gain = max(max_gain, error_gain)
        max_symmetry = max(max_symmetry, residuals["max_symmetry_residual"])
        max_identity = max(max_identity, residuals["max_bellman_residual"])
        min_eigenvalue = min(min_eigenvalue, residuals["min_eigenvalue"])
        full = aa - bb @ full_feedback(gains, speed_kp)
        lateral = al - bl @ gains

        if event is not None and preceding is not None:
            old, old_offset, old_times, old_p = preceding
            t = accepted
            actual = np.array(event["physical_state"])
            old_nom, old_input, old_gain = old.sample(t - old_offset)
            new_nom, new_input, new_gain = packet.sample(t - offset)
            e0, e1 = wrapped_error(actual, old_nom), wrapped_error(actual, new_nom)
            z0, z1 = e0[LATERAL], e1[LATERAL]
            p0, p1 = old_p[gain_index(old_times, t - old_offset)], p[gain_index(times, t - offset)]
            energy0, energy1 = float(z0 @ p0 @ z0), float(z1 @ p1 @ z1)
            middle = float(z1 @ p0 @ z1)
            desired_change = (
                new_input
                - old_input
                + np.array(
                    [
                        -new_gain @ z1 + old_gain @ z0,
                        -speed_kp * (e1[0] - e0[0]),
                    ]
                )
            )
            applied_row = next(
                (
                    c
                    for c in controls[np.searchsorted(control_times, accepted - 1e-10) :]
                    if c["plan_id"] == packet.plan_id
                ),
                None,
            )
            applied_jump = None
            if applied_row is not None:
                # Distinguish the first actual command after authority replacement.
                idx = np.searchsorted(control_times, applied_row["time"] - 1e-10)
                applied_jump = previous_applied[idx + 1] - previous_applied[idx]
            jumps.append(
                dict(
                    time_s=t,
                    progress_m=actual[4],
                    new_packet=packet.plan_id,
                    nominal_state_jump=wrapped_error(new_nom, old_nom),
                    nominal_input_jump=new_input - old_input,
                    nominal_state_jump_norm=np.linalg.norm(wrapped_error(new_nom, old_nom) / SCALE),
                    nominal_input_jump_norm=np.linalg.norm((new_input - old_input) / U_SCALE),
                    desired_command_jump=desired_change,
                    eventual_applied_command_jump=applied_jump,
                    new_command_application_time_s=None
                    if applied_row is None
                    else applied_row["application_time"],
                    q_pre=float(np.dot(e0 / SCALE, e0 / SCALE)),
                    q_post=float(np.dot(e1 / SCALE, e1 / SCALE)),
                    v_pre=energy0,
                    v_post=energy1,
                    v_change_reference=middle - energy0,
                    v_change_riccati=energy1 - middle,
                )
            )
        preceding = (packet, offset, times, p)
        first = np.searchsorted(control_times, accepted - 1e-10)
        last = np.searchsorted(control_times, ending - 1e-10)
        previous_observation = None
        for row in controls[first:last]:
            if row["plan_id"] != packet.plan_id:
                continue
            now = row["time"]
            j = gain_index(times, now - offset)
            e = state_row(row, "error_")
            z = e[LATERAL]
            value = float(z @ p[j] @ z)
            reference_state_at_tick = state_row(row, "reference_")
            state_at_tick = reference_state_at_tick + e
            observation = dict(
                time_s=now,
                progress_m=row["reference_s_abs"] + e[4],
                packet=packet.plan_id,
                v=value,
                q=float(np.dot(e / SCALE, e / SCALE)),
                gain_index=j,
            )
            if previous_observation is not None:
                old_reference, old_matrix, old_value, previous_time = previous_observation
                same_grid = abs(now - previous_time - TRACKER) <= TOL
                if same_grid:
                    physical_error = wrapped_error(state_at_tick, old_reference)[LATERAL]
                    physical_value = float(physical_error @ old_matrix @ physical_error)
                    nominal_value = float(z @ old_matrix @ z)
                    observation.update(
                        physical_delta=physical_value - old_value,
                        reference_delta=nominal_value - physical_value,
                        riccati_delta=value - nominal_value,
                    )
            history_rows.append(observation)
            previous_observation = (reference_state_at_tick, p[j], value, now)
        # The phase uses the original gain-grid knot inside the active packet span.
        usable = np.flatnonzero(
            (times + offset >= accepted - 1e-9) & (times + offset < ending - 1e-9)
        )
        if not len(usable):
            continue
        j = usable[0]
        x, u, curvature = tuples[j]
        result = dict(
            time_s=times[j] + offset,
            progress_m=x[4],
            packet=packet.plan_id,
            idealized_spectral_radius=float(np.max(np.abs(np.linalg.eigvals(full[j])))),
            lateral_spectral_radius=float(np.max(np.abs(np.linalg.eigvals(lateral[j])))),
        )
        for horizon in HORIZONS:
            active_span = (
                j + horizon <= len(full) and times[j] + offset + horizon * TRACKER <= ending + 1e-9
            )
            if active_span:
                _, values, direction = transition(full[j : j + horizon], SCALE)
                _, lv, _ = transition(lateral[j : j + horizon], SCALE[LATERAL])
                result[f"n{horizon}"] = dict(
                    sigma_max=values[0],
                    dominant_normalized_direction=direction,
                    lateral_sigma_max=lv[0],
                )
        local.append(result)
        # One non-replaced anchor per sixth of a lap, plus a distinct failure-region anchor.
        key = (
            "historical_region"
            if abs(x[4] - HISTORICAL_PROGRESS) < 1.0
            else int(x[4] / plant.track.length * 6)
        )
        if key not in anchor_bins:
            anchor_bins.add(key)
            fd = central_difference(step, x, u, curvature, valid)
            if fd is None:
                diagnostics.append(
                    diagnostic(
                        "CT-LIN-CENSOR-01",
                        "derivative stencil",
                        "symmetric physical-domain membership",
                        "valid plus and minus perturbations for every channel and integrator stage",
                        dict(
                            nominal_state=x,
                            nominal_command=u,
                            preview_curvature=curvature,
                            note="origin at s_abs=0"
                            if x[4] == 0
                            else "retained stencil reached a domain margin",
                        ),
                        case=case,
                        time=times[j] + offset,
                        packet=packet.plan_id,
                        operation="report unavailable two-sided derivative",
                        disposition="censored",
                    )
                )

            jade = np.c_[aa[j], bb[j]]
            error = None if fd is None else float(np.max(np.abs(fd - jade)))
            anchors.append(
                dict(
                    group=key,
                    packet=packet.plan_id,
                    time_s=times[j] + offset,
                    state=x,
                    input=u,
                    preview_curvature=curvature,
                    derivative_max_abs_error=error,
                    ad=jade,
                    numerical=fd,
                    stencil_disposition="censored_domain"
                    if fd is None
                    else ("pass" if error < 1e-5 else "failed"),
                    full_controllability=controllability(aa[j], bb[j], SCALE, U_SCALE),
                    lateral_controllability=controllability(
                        al[j], bl[j], SCALE[LATERAL], U_SCALE[:1]
                    ),
                    active_window_end_s=ending,
                )
            )
            if fd is not None and error >= 1e-5:
                diagnostics.append(
                    diagnostic(
                        "CT-LIN-01",
                        "V2 tracker-grid derivative check",
                        "AD/central derivative residual",
                        1e-5,
                        error,
                        unit="mixed SI derivatives",
                        case=case,
                        time=times[j] + offset,
                        packet=packet.plan_id,
                        operation="qualify linear anchor",
                        disposition="derivative verification failure",
                    )
                )
    by_packet = {}
    for observation in history_rows:
        by_packet.setdefault(observation["packet"], []).append(observation)
    for jump in jumps:
        recorded = by_packet.get(jump["new_packet"], [])
        recovery = next(
            (
                row["time_s"] - jump["time_s"]
                for row, successor in zip(recorded, recorded[1:])
                if row["q"] <= jump["q_pre"]
                and successor["q"] <= jump["q_pre"]
                and abs(successor["time_s"] - row["time_s"] - TRACKER) <= TOL
            ),
            None,
        )
        jump["return_to_pre_handoff_q_s"] = recovery
        jump["q_recovery_right_censored"] = recovery is None
    return dict(
        histories=history_rows,
        jumps=jumps,
        finite_time=local,
        derivative_anchors=anchors,
        riccati=dict(
            max_gain_abs_error=max_gain,
            max_symmetry_residual=max_symmetry,
            max_bellman_residual=max_identity,
            min_eigenvalue=None if not np.isfinite(min_eigenvalue) else min_eigenvalue,
        ),
        saturation=dict(
            controls=n_applied,
            input_saturation_counts=sat,
            steering_computation_clamps=steer_rate_clamp,
            steering_application_clamps=app_rate_clamp,
        ),
        diagnostics=diagnostics,
    )


def summarize_case(folder, parameters, reference, track, model, tvlqr, plant):
    rows, handoffs, last, journal = history(folder)
    status = read(folder / "summary.json") if (folder / "summary.json").is_file() else {}
    config = (
        read(folder / "configuration.json") if (folder / "configuration.json").is_file() else {}
    )
    states = rows.get("states", [])
    plans, controls = rows.get("plans", []), rows.get("controls", [])
    inventory = dict(
        case=folder.name,
        status=status.get("outcome", "supervisor_abort"),
        last_confirmed_time_s=last,
        lap_times_s=status.get("lap_times", []),
        source_revision=read(folder / "claim.json")["revision"],
        diagnostics=[r["payload"] for r in journal["records"] if r["kind"] == "diagnostic"],
        raw_reconciliation=read(folder / "reconciliation.json")
        if (folder / "reconciliation.json").is_file()
        else None,
        journal_torn=journal["torn_final_record"],
        claims=dict(
            solver_records=sum(r["kind"] == "original_backend" for r in journal["records"]),
            optimizer_records=sum(r["kind"] == "optimizer_output" for r in journal["records"]),
            failed_preparations=sum(r["kind"] == "failed_preparation" for r in journal["records"]),
        ),
        native_initialization=config.get("native_initialization"),
        graph=config.get("graph_sha256"),
        racing_coverage=False,
    )
    if not states:
        return inventory, None
    last_duration = inventory["lap_times_s"][0] if inventory["lap_times_s"] else last
    t = np.array([row["time"] for row in states])
    x = np.array([state_row(row) for row in states])
    error = wrapped_error(x, np.array([reference_state(reference, parameters, z[4])[0] for z in x]))
    weights = np.maximum(0.0, np.diff(np.r_[t, last_duration]))
    valid_weights = weights.sum() > 0
    utilization = np.array([[row["front_utilization"], row["rear_utilization"]] for row in states])
    commanded = np.array([[row["delta"], row["a_cmd"]] for row in states])
    xy = []
    widths = []
    for state in x:
        g = track.sample(state[4])
        xy.append([g.x - state[5] * np.sin(g.heading), g.y + state[5] * np.cos(g.heading)])
        widths.append(min(g.left_width - state[5], state[5] + g.right_width))
    zone = np.abs(x[:, 4] - HISTORICAL_PROGRESS) <= 1.0
    handoff_counts = Counter(row.get("rejection_kind", "unknown") for row in handoffs)
    rates = dict(
        releases=len(rows.get("releases", [])),
        accepted=sum(row["accepted"] for row in handoffs),
        rejected=sum(not row["accepted"] for row in handoffs),
        missed=len(rows.get("misses", [])),
        fallback=len(rows.get("fallbacks", [])),
        codriver_missed=len(rows.get("codriver_misses", [])),
        urgent=sum(row["urgent"] for row in rows.get("releases", [])),
    )
    delay_errors = [abs(p["physical_delay"] - DELAY) for p in plans if not p["startup"]]
    actuator_errors = [abs(c["application_time"] - c["time"] - APPLY) for c in controls]
    ready = [p["solution_ready_wall_s"] for p in plans if not p["startup"]]
    solver = [
        p["original_backend_invocation"]["wall_s"]
        for p in plans
        if not p["startup"] and p["original_backend_invocation"] is not None
    ]
    iterations = [p["iterations"] for p in plans if p.get("iterations") is not None]
    timeline_data = timeline(rows, handoffs, journal)
    control = (
        metrics_at_events(timeline_data, rows, tvlqr, plant, model, folder.name)
        if timeline_data
        else {}
    )
    clip = [
        sample["wall_s"]
        for r in journal["records"]
        if r["kind"] == "clipping_costs"
        for sample in r["payload"]
    ]
    time_summary = dict(
        startup=None if not plans else plans[0].get("solution_ready_wall_s"),
        ready=distribution(ready, config["simulation"]["planner_dt"]),
        solver=distribution(solver),
        clipping=distribution(clip),
        gains=distribution([p["gain_time"] for p in plans if not p["startup"]]),
        forward_or_state_copy=distribution(
            [
                p["prediction_time"] + p["required_capture"]["wall_s"]
                for p in plans
                if not p["startup"]
            ]
        ),
        tracker=distribution([c["total_time"] for c in controls], TRACKER),
    )
    finite = control.get("finite_time", [])
    singular = {
        str(h): [evt[f"n{h}"]["sigma_max"] for evt in finite if f"n{h}" in evt] for h in HORIZONS
    }
    energies = control.get("histories", [])
    jump = control.get("jumps", [])
    valid_packets = {row["packet"] for row in energies}
    same_authority = [
        (left, right)
        for left, right in zip(energies, energies[1:])
        if left["packet"] == right["packet"]
        and abs(right["time_s"] - left["time_s"] - TRACKER) < TOL
    ]
    analysis_issues = control.get("diagnostics", [])
    for name, limit, observed in (
        ("planner availability", TOL, max(delay_errors, default=0)),
        ("TVLQR application", TOL, max(actuator_errors, default=0)),
        ("acknowledged packet count", 0, abs(len(timeline_data) - rates["accepted"] - 1)),
    ):
        if observed > limit:
            analysis_issues.append(
                diagnostic(
                    "CT-CHRONOLOGY-" + name.replace(" ", "-"),
                    "journal readback",
                    name + " discrepancy",
                    limit,
                    observed,
                    case=folder.name,
                    unit="s or count",
                    operation="verify recorded chronology",
                    disposition="verification_blocker",
                )
            )
    latest_failed_preparation = next(
        (r["payload"] for r in reversed(journal["records"]) if r["kind"] == "failed_preparation"),
        None,
    )
    if latest_failed_preparation is not None:
        failed = latest_failed_preparation
        x_stop = failed["source_state"]
        scope = track.sample(x_stop[4])
        inventory["failed_preparation"] = dict(
            plan_id=failed["plan_id"],
            time_s=failed["release_time"],
            actual_state=x_stop,
            nominal_prediction_origin_state=failed["predicted_state"],
            max_slack_m=failed.get("max_slack"),
            optimizer_status=failed["status"],
            local_track_curvature=scope.curvature,
            reference_left_width_m=scope.left_width,
        )
    inventory.update(
        racing_coverage=True,
        recorded_progress_end_m=float(x[-1, 4]),
        recorded_duration_s=float(last_duration),
        planned_failure_zone=(
            dict(
                samples=int(zone.sum()),
                closest_distance_m=np.min(np.abs(x[:, 4] - HISTORICAL_PROGRESS)),
                mean_speed_mps=np.mean(x[zone, 0]) if zone.any() else None,
                maximum_utilization=np.max(utilization[zone]) if zone.any() else None,
            )
        ),
        mean_vehicle_speed_mps=float(np.average(np.hypot(x[:, 0], x[:, 1]), weights=weights))
        if valid_weights
        else None,
        max_vehicle_speed_mps=float(np.max(np.hypot(x[:, 0], x[:, 1]))),
        reference_tracking_rms=np.sqrt(np.average(error**2, axis=0, weights=weights))
        if valid_weights
        else None,
        nominal_tracking=(
            array_summary(np.array([state_row(row, "error_") for row in controls]))
            if controls
            else None
        ),
        reference_tracking_absolute_max=np.max(np.abs(error), axis=0),
        utilization_max=np.max(utilization, axis=0),
        minimum_width_margin_m=min(widths),
        track_boundary_violations=sum(row["boundary_violation"] for row in states),
        steering_acceleration_min=np.min(commanded, axis=0),
        steering_acceleration_max=np.max(commanded, axis=0),
        correction=(
            array_summary(
                np.array([[c["delta_correction"], c["acceleration_correction"]] for c in controls])
            )
            if controls
            else None
        ),
        saturation=control.get("saturation"),
        counts=rates,
        counts_per_sim_s={k: v / last_duration for k, v in rates.items()}
        if last_duration
        else None,
        handoffs_by_kind=dict(handoff_counts),
        headroom_s=min((r["reserve"] for r in rows.get("reserves", [])), default=None),
        accepted_reserve_s=min((r["reserve"] for r in handoffs if r["accepted"]), default=None),
        solver_outcomes=dict(Counter(p["status"] for p in plans)),
        solver_iterations_mean=(float(np.mean(iterations)) if iterations else None),
        max_slack_m=max(
            (p["max_slack"] for p in plans if p.get("max_slack") is not None), default=None
        ),
        optimizer_admission=dict(Counter(str(p.get("optimizer_stage_success")) for p in plans)),
        timing=time_summary,
        continuity=dict(
            events=len(jump),
            normalized_state_rms=rms([j["nominal_state_jump_norm"] for j in jump])
            if jump
            else None,
            normalized_input_rms=rms([j["nominal_input_jump_norm"] for j in jump])
            if jump
            else None,
            applied=[
                j["eventual_applied_command_jump"]
                for j in jump
                if j["eventual_applied_command_jump"] is not None
            ],
        ),
        riccati=dict(
            **control.get("riccati", {}),
            packets=len(valid_packets),
            verified_schedule_entries=len(timeline_data),
            same_authority_step_pairs=len(same_authority),
            same_authority_v_increase_fraction=(
                sum(right["v"] > left["v"] + TOL for left, right in same_authority)
                / len(same_authority)
                if same_authority
                else None
            ),
            pre_post_events=len(jump),
            v_increasing_handoffs=sum(j["v_post"] > j["v_pre"] + TOL for j in jump),
            q_increasing_handoffs=sum(j["q_post"] > j["q_pre"] + TOL for j in jump),
            q_recoveries_before_next_handoff=sum(not j["q_recovery_right_censored"] for j in jump),
            average_within_authority_energy_delta_components=(
                {
                    name: float(np.mean([entry[name] for entry in energies if name in entry]))
                    for name in ("physical_delta", "reference_delta", "riccati_delta")
                }
                if any("physical_delta" in entry for entry in energies)
                else None
            ),
        ),
        linear=dict(
            horizons={
                h: dict(
                    count=len(v),
                    max=max(v, default=None),
                    amplifying_samples=sum(x > 1 + TOL for x in v),
                )
                for h, v in singular.items()
            },
            derivative_censored=sum(
                a["stencil_disposition"] == "censored_domain"
                for a in control.get("derivative_anchors", [])
            ),
            derivative_pass=sum(
                a["stencil_disposition"] == "pass" for a in control.get("derivative_anchors", [])
            ),
        ),
        chronology=dict(
            max_ready_delay_error_s=max(delay_errors, default=None),
            max_command_delay_error_s=max(actuator_errors, default=None),
        ),
        analysis_diagnostics=analysis_issues,
        return_analysis="insufficient repeated same-section crossings in one-lap study",
    )
    details = dict(
        time_s=t,
        state=x,
        error=error,
        xy=np.array(xy),
        utilization=utilization,
        commands=commanded,
        control=control,
        releases=rows.get("releases", []),
        handoffs=handoffs,
        chronological_controls=[(r["time"], r["application_time"], r["plan_id"]) for r in controls],
        plans=[
            (p["release_time"], p.get("completion_time"), p["status"], p.get("iterations"))
            for p in plans
        ],
        triggers=rows.get("triggers", []),
    )
    return inventory, details


def comparison(base, candidate, profiles, *, jit=False):
    a, b = profiles.get(base), profiles.get(candidate)
    if a is None or b is None:
        return dict(disposition="insufficient coverage")
    lo = max(a["state"][0, 4], b["state"][0, 4])
    hi = min(a["state"][-1, 4], b["state"][-1, 4])
    if hi <= lo:
        return dict(disposition="no common valid progress")
    progress = np.linspace(lo, hi, max(2, int((hi - lo) / 0.05) + 1))

    def at(run, key):
        return np.column_stack(
            [np.interp(progress, run["state"][:, 4], channel) for channel in run[key].T]
        )

    aspatial, bspatial = at(a, "state"), at(b, "state")
    d = wrapped_error(bspatial, aspatial)
    ai = np.searchsorted(a["state"][:, 4], progress, side="right") - 1
    bi = np.searchsorted(b["state"][:, 4], progress, side="right") - 1
    commands = b["commands"][bi] - a["commands"][ai]
    at_error, bt_error = at(a, "error"), at(b, "error")

    # Event chronology is matched only at the same logical time and release type.
    def release_keys(run):
        return {(round(r["time"], 7), r["urgent"]): r["plan_id"] for r in run["releases"]}

    ra, rb = release_keys(a), release_keys(b)
    ma = {p[0]: p[2:] for p in a["plans"]}
    mb = {p[0]: p[2:] for p in b["plans"]}
    ia = {round(key, 7): value for key, value in ma.items()}
    ib = {round(key, 7): value for key, value in mb.items()}
    common = sorted(set(ia) & set(ib))
    ca, cb = a["chronological_controls"], b["chronological_controls"]
    left, right = {round(r[0], 7): r[1:] for r in ca}, {round(r[0], 7): r[1:] for r in cb}
    control_match = set(left) & set(right)
    return dict(
        common_progress_interval_m=[lo, hi],
        samples=len(progress),
        baseline_rms=rms(at_error),
        candidate_rms=rms(bt_error),
        state_difference=array_summary(d),
        command_difference=array_summary(commands),
        matched_release_types=len(ra.keys() & rb.keys()),
        unmatched_release_types=len(ra.keys() ^ rb.keys()),
        matched_plan_time_count=len(common),
        differing_solver_outcomes=sum(ia[key][0] != ib[key][0] for key in common),
        differing_iterations=sum(ia[key][1] != ib[key][1] for key in common),
        matched_command_application_times=len(control_match),
        application_time_differences=sum(
            abs(left[t][0] - right[t][0]) > TOL for t in control_match
        ),
        differently_identified_active_packets=sum(left[t][1] != right[t][1] for t in control_match),
        jit=jit,
    )


def screen(a, b, comparison, jit=False):
    if not a or not b or a["status"] != "lap_completed" or b["status"] != "lap_completed":
        return dict(disposition="inconclusive incomplete nominal comparison")
    lap_change_s = b["lap_times_s"][0] - a["lap_times_s"][0]
    if jit:
        dx = comparison["state_difference"]["rms"]
        gates = dict(
            state_tracking=bool((dx[[5, 3, 0]] <= [0.005, 0.01, 0.05]).all()),
            lap=abs(lap_change_s) <= 0.10,
            matched_solver_success=not comparison["differing_solver_outcomes"],
            no_authority_failure=not b["counts"]["rejected"] and not b["counts"]["fallback"],
        )
    else:
        errors_a = a["reference_tracking_rms"][[5, 3, 0]]
        errors_b = b["reference_tracking_rms"][[5, 3, 0]]
        gates = dict(
            reference_rms=bool(
                ((errors_b - errors_a) <= np.maximum(errors_a * 0.1, [0.005, 0.01, 0.05])).all()
            ),
            lap=lap_change_s <= max(a["lap_times_s"][0] * 0.02, 0.10),
            missed_release_rate=b["counts_per_sim_s"]["missed"]
            <= a["counts_per_sim_s"]["missed"] + 0.05,
            no_authority_failure=not b["counts"]["rejected"] and not b["counts"]["fallback"],
        )
    return dict(
        disposition="met screening limits" if all(gates.values()) else "screen failed",
        gates=gates,
        lap_change_s=lap_change_s,
    )


def recovery(disturbed, baseline):
    trigger = next(
        (
            event
            for event in disturbed["triggers"]
            if event["kind"] == "approved_state_perturbation"
        ),
        None,
    )
    if trigger is None:
        return dict(disposition="no observed injection")
    t0, s0 = trigger["time"], trigger["before"][4]
    td = disturbed["time_s"]
    x = disturbed["state"]
    keep = (td >= t0 - 1e-10) & (td <= t0 + 2) & (x[:, 4] <= baseline["state"][-1, 4])
    times = td[keep]
    if not len(times):
        return dict(disposition="censored", injection=trigger)
    nominal = np.column_stack(
        [np.interp(x[keep, 4], baseline["state"][:, 4], c) for c in baseline["state"].T]
    )
    excess = wrapped_error(x[keep], nominal)
    envelope = (np.abs(excess[:, 5]) <= 0.01) & (np.abs(excess[:, 3]) <= 0.02)
    reached = None
    for i, time in enumerate(times):
        j = np.searchsorted(times, time + 0.30 - 1e-10)
        if j < len(times) and envelope[i : j + 1].all():
            reached = time - t0
            break
    nonzero = excess[:, 5][np.abs(excess[:, 5]) > 1e-4]
    sign_changes = int(np.count_nonzero(np.diff(np.sign(nonzero)))) if len(nonzero) else 0
    return dict(
        disposition="recovered"
        if reached is not None
        else ("censored" if times[-1] - t0 < 1.99 else "not recovered"),
        injection=trigger,
        progress_m=s0,
        recorded_window_s=times[-1] - t0,
        peak_lateral_m=np.max(np.abs(excess[:, 5])),
        peak_heading_rad=np.max(np.abs(excess[:, 3])),
        integrated_absolute_lateral_m_s=np.trapezoid(np.abs(excess[:, 5]), times),
        peak_tire_utilization=np.max(disturbed["utilization"][keep]),
        minimum_tire_utilization_headroom=1 - np.max(disturbed["utilization"][keep]),
        lateral_sign_changes_above_point_one_mm=sign_changes,
        recovery_time_s=reached,
        relative_t=times - t0,
        excess_ey=excess[:, 5],
        excess_heading=excess[:, 3],
        late_handoffs=sum(t0 < event["time"] <= t0 + 2 for event in disturbed["handoffs"]),
    )


def analyze():
    from .figures import render

    parameters, tire, track, source, _, _ = inputs("G2G10")
    from apex.physics_v2.symbolic import SymbolicBicycleV2

    model = SymbolicBicycleV2(parameters, tire)
    tvlqr = TVLQR(model, track)
    plant = DynamicBicycleV2(parameters, track, tire_physics=tire)
    ledger = read(OUT / "ledger.json")
    per_case, profiles, pairs, disturbances = {}, {}, {}, {}
    for claim in ledger["cases"]:
        case = claim["case"]
        try:
            result, data = summarize_case(
                OUT / case, parameters, source, track, model, tvlqr, plant
            )
        except (ValueError, KeyError, IndexError, np.linalg.LinAlgError) as error:
            result = dict(
                status="analysis failure",
                diagnostics=[
                    diagnostic(
                        "CT-ANALYSIS-01",
                        "per-case readback",
                        "source-bound journal, gains and timing reconcile",
                        "qualified input for analysis",
                        str(error),
                        case=case,
                        operation="analyze evidence",
                        disposition="verification_blocker",
                        error=error,
                    )
                ],
            )
            data = None
        per_case[case] = result
        atomic_json(OUT / case / "analysis.json", result)
        if data:
            profiles[case] = data
            atomic_json(OUT / case / "control_theory.json", data["control"])
        print("analysis", case, result["status"], flush=True)
    for method in ("A", "B", "C", "C-JIT"):
        left, right = f"{method}10", f"{method}5"
        pairs[f"{right}_vs_{left}"] = comparison(left, right, profiles)
    for hz in (5, 10):
        for method in ("B", "C", "C-JIT"):
            left, right = f"A{hz}", f"{method}{hz}"
            result = comparison(left, right, profiles)
            result["screen"] = screen(per_case.get(left), per_case.get(right), result)
            pairs[f"{right}_vs_{left}"] = result
        left, right = f"C{hz}", f"C-JIT{hz}"
        result = comparison(left, right, profiles, jit=True)
        result["screen"] = screen(per_case.get(left), per_case.get(right), result, jit=True)
        pairs[f"{right}_vs_{left}"] = result
    for case, profile in profiles.items():
        if case.endswith("-D") and case[:-2] in profiles:
            disturbances[case] = recovery(profile, profiles[case[:-2]])
    summary = dict(
        revision=ledger["revision"],
        scientific_channels=CHANNELS,
        cases=per_case,
        comparisons=pairs,
        disturbances=disturbances,
        omissions=ledger["omissions"],
        nominal_matrix=list(NOMINAL),
        return_analysis="not applicable to one lap",
    )
    atomic_json(OUT / "analysis.json", summary)
    render(OUT, profiles, summary)
