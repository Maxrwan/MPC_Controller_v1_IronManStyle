"""Offline diagnostics and one-call workers for the retained Levine Plan 5 failure."""

import argparse
import gzip
import hashlib
import importlib.metadata as metadata
import json
import sys
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
EVIDENCE = REPO / "docs/m1_simulation_sdk/verification"
BASIS = REPO / "docs/m1_simulation_sdk/plan5/basis.json"
STATES = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
PREVIEW = ("k_center", "left", "right", "vx", "vy", "r", "delta", "ey", "epsi", "k_ref", "a")
# SI coordinate scales, including unchanged M1 lateral design scales.
SCALE = (1.0, 0.5, 1.0, 0.1, 1.0, 0.1)
ORIGIN = 10_000_000
NS = 1_000_000_000


def write(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def load(path):
    return json.loads(path.read_text())


def read_records(data):
    return [json.loads(row) for row in data.splitlines()]


def archive_inputs():
    raw = gzip.decompress((EVIDENCE / "levine-native-journal.jsonl.gz").read_bytes())
    worker = (EVIDENCE / "levine-native-worker.log").read_bytes()
    expected = load(EVIDENCE / "levine-native-reconciliation.json")["raw_sha256"]
    assert {
        "journal.jsonl": hashlib.sha256(raw).hexdigest(),
        "worker.log": hashlib.sha256(worker).hexdigest(),
    } == expected
    return read_records(raw), read_records(worker)


def preview_at(track, vehicle, reference, anchor):
    return make_preview(track, vehicle, reference, anchor[4], 8, 0.1, racing_reference=reference)


def preview_rows(preview):
    return [
        {"s": float(s), **dict(zip(PREVIEW, v.tolist()))}
        for s, v in zip(preview.progress, preview.values.T)
    ]


def static_problem(vehicle, tire, substeps):
    config = MPCConfig(
        horizon=8,
        dt=0.1,
        substeps=substeps,
        tire_physics=tire,
        costs=CostScales(lateral=2),
        tracker_margin=0.08,
        racing_reference=True,
    )
    return MPCProblem(vehicle, config, prediction_model=SymbolicBicycleV2(vehicle, tire))


def set_steering(problem, first):
    stages = problem.transition.size2_out(1)
    assert (stages, problem.equality_count, len(problem.lbg)) in ((16, 54, 386), (32, 54, 642))
    rows = 58 + np.arange(8) * (9 + 2 * stages)
    if stages == 16:
        assert np.array_equal(rows, steering_rows(problem))
    limits = np.full(8, 0.9 * 0.1)
    limits[0] = first
    problem.lbg[rows], problem.ubg[rows] = -limits, limits
    return rows


def flat(array):
    return np.asarray(array, dtype=float).ravel()


def resid(problem, decision, parameters, steering, preview):
    objective, constraints = problem.evaluate(decision, parameters)
    value = flat(constraints)
    violation = np.maximum.reduce([problem.lbg - value, value - problem.ubg, np.zeros(len(value))])
    bounds = np.maximum.reduce(
        [
            problem.lbx - decision,
            decision - problem.ubx,
            np.zeros(len(decision)),
        ]
    )
    x, u, _ = problem.unpack(decision)
    stages = np.concatenate(
        [
            np.asarray(problem.transition(x[:, k], u[:, k], row[0])[1])
            for k, row in enumerate(preview.values.T[:-1])
        ],
        axis=1,
    )
    domain = np.concatenate(
        [
            (
                1
                - preview.values[0, k]
                * stages[
                    5, k * (4 * problem.config.substeps) : (k + 1) * (4 * problem.config.substeps)
                ]
            )
            for k in range(8)
        ]
    )
    return {
        "objective": float(objective),
        "max_variable": float(bounds.max()),
        "max_constraint": float(violation.max()),
        "worst_row": int(violation.argmax()),
        "max_initial_eq": float(np.max(abs(value[:6]))),
        "max_shooting_eq": float(np.max(abs(value[6:54]))),
        "shooting_abs_max_by_channel": np.max(abs(value[6:54].reshape(8, 6)), axis=0).tolist(),
        "max_inequality": float(violation[54:].max()),
        "delta_first_increment": float(value[steering[0]]),
        "delta_first_violation": float(violation[steering[0]]),
        "stage_vx_min": float(stages[0].min()),
        "stage_denom_min": float(domain.min()),
    }


def equality_condition(problem, decision, parameters):
    z = problem.nlp["x"]
    eq = ca.Function(
        "equality_jacobian", [z, problem.nlp["p"]], [ca.jacobian(problem.nlp["g"][:54], z)]
    )
    state_scale = np.asarray(SCALE)
    columns = np.r_[np.tile(state_scale, 9), np.tile([0.2, 1.0], 8), np.full(18, 0.1)]
    matrix = np.asarray(eq(decision, parameters)) * columns / np.tile(state_scale, 9)[:, None]
    singular = np.linalg.svd(matrix, compute_uv=False)
    return dict(
        sigma_max=float(singular[0]),
        sigma_min=float(singular[-1]),
        cond=float(singular[0] / singular[-1]),
        scope="dimensionless shooting equality block",
    )


def eigen(matrix):
    return [[float(v.real), float(v.imag)] for v in np.linalg.eigvals(matrix)]


def matrices(model):
    x, u, k = ca.SX.sym("x", 6), ca.SX.sym("u", 2), ca.SX.sym("k")
    f = model.derivative(x, u, k)
    cont = ca.Function("continuum", [x, u, k], [ca.jacobian(f, x), ca.jacobian(f, u)])
    maps = {}
    for n in (4, 8, 64, 128):
        z, stages = model.rk4(0.1, n)(x, u, k)
        maps[n] = ca.Function(
            f"grid{n}", [x, u, k], [z, ca.jacobian(z, x), ca.jacobian(z, u), stages]
        )
    return cont, maps


def matrix_error(matrix, reference):
    return float(np.linalg.norm(matrix - reference, 2))


def stability(cont, maps, state, u, k, *, store_matrices=False):
    cont_a, cont_b = [np.asarray(a) for a in cont(state, u, k)]
    modes = np.linalg.eigvals(cont_a)
    lam_fast = modes[np.argmin(modes.real)]
    scale = np.asarray(SCALE)
    control_scale = np.array([0.2, 1.0])
    refined = [np.asarray(a) for a in maps[128](state, u, k)]
    exact_finite = all(np.isfinite(a).all() for a in refined)
    results = dict(
        continuous_fast_re=float(lam_fast.real),
        continuous_modes=eigen(cont_a),
        reference_finite=exact_finite,
        grid={},
    )
    if store_matrices:
        results.update(A=cont_a.tolist(), B=cont_b.tolist())
    for n, func in maps.items():
        x, a, b, stages = [np.asarray(v) for v in func(state, u, k)]
        z = lam_fast * 0.1 / n
        r = abs(1 + z + z * z / 2 + z**3 / 6 + z**4 / 24)
        if not all(np.isfinite(arr).all() for arr in (x, a, b, stages)):
            results["grid"][n] = dict(finite=False, R_fast=float(r))
            continue
        a_s = a * scale / scale[:, None]
        b_s = b * control_scale / scale[:, None]
        row = dict(
            finite=True,
            R_fast=float(r),
            R_fast_interval=float(r**n),
            rho=float(max(abs(np.linalg.eigvals(a)))),
            rho_body=float(max(abs(np.linalg.eigvals(a[:3, :3])))),
            body_modes=eigen(a[:3, :3]),
            sigmaA=float(np.linalg.norm(a_s, 2)),
            sigmaB=float(np.linalg.norm(b_s, 2)),
            stage_vx_min=float(stages[0].min()),
            stage_denom_min=float((1 - k * stages[5]).min()),
        )
        if exact_finite:
            row.update(
                scaled_A_error=matrix_error(a_s, refined[1] * scale / scale[:, None]),
                scaled_B_error=matrix_error(b_s, refined[2] * control_scale / scale[:, None]),
                scaled_end_error=float(np.linalg.norm((x.ravel() - refined[0].ravel()) / scale)),
            )
        if store_matrices:
            row.update(A=a.tolist(), B=b.tolist(), discrete_modes=eigen(a))
        results["grid"][n] = row
    return results


def m1_backend(comparison_site):
    baseline = load(REPO / "docs/m1_consolidation/release/local-dependencies.json")
    manifest = verify_installation()
    comparison = {}
    for name in ("casadi", "numpy", "scipy"):
        dist = metadata.distribution(name)
        d = {
            str(path): hashlib.sha256(Path(path.locate()).read_bytes()).hexdigest()
            for path in dist.files
            if not path.name.endswith(".pyc")
            and not any(part.endswith(".dist-info") for part in path.parts)
            and Path(path.locate()).is_file()
        }
        comparison[name] = dict(
            count=len(d),
            version=dist.version,
            frozen_receipt=baseline[name],
            sdk_wheel=next(
                row
                for row in manifest["environments"]["darwin-arm64"]["wheels"]
                if row["name"] == name
            ),
            sdk_compact_map_sha256=hashlib.sha256(
                json.dumps(d, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
        )
    site = Path(metadata.distribution("casadi").locate_file(""))
    if comparison_site is not None:
        comparison["local_workbench_corroboration"] = {
            name: (comparison_site / name).is_file()
            and digest(comparison_site / name) == digest(site / name)
            for name in manifest["environments"]["darwin-arm64"]["solver_files"]
        }
    return comparison


def offline(result, track, reference, vehicle, tire, comparison_site):
    trace, worker = archive_inputs()
    held_state = [0.0, 0.0]
    samples = {}
    applied = {ORIGIN: held_state}
    tick_ns = []
    for event in trace:
        if event["event"] == "ground_truth":
            source = event["feedback"]["state"]
            samples[event["time_ns"]] = np.array([source[key] for key in STATES])
        elif event["event"] == "native_applied":
            native = event["receipt"]["native_latched"]
            applied[event["time_ns"]] = [native["delta"], native["a_cmd"]]
        elif event["event"] == "ipc" and event["op"] == "tick":
            tick_ns.append(event["time_ns"])

    def hold(time_ns):
        return applied[max(t for t in applied if t <= time_ns)]

    plant = DynamicBicycleV2(vehicle, track, tire_physics=tire)

    def trace_truth_at(time_ns):
        # Use the retained plant state and command events. This is passive
        # sub-tick interpolation, never controller or closed-loop execution.
        now_ns = max(t for t in samples if t <= time_ns)
        state = samples[now_ns].copy()
        times = [t for t in tick_ns if now_ns < t < time_ns] + [time_ns]
        for end in times:
            if end > now_ns:
                state = plant.step(state, hold(now_ns), (end - now_ns) / NS)
                now_ns = end
        return state

    problem = static_problem(vehicle, tire, 4)
    controller = MPCController(vehicle, track, None, problem, reference, racing_reference=reference)
    initial = PreparationWorker(controller).startup_anchor(
        SimpleNamespace(state=samples[ORIGIN], stamp_ns=ORIGIN),
        [SimpleNamespace(stamp_ns=ORIGIN, native=held_state)],
        169461482,
    )
    requests = [row for row in worker if row["event"] == "dispatch"]
    outcome = [row for row in worker if row["event"] == "prepare_result"]
    source_rows = []
    anchors = {"startup": initial.tolist()}
    for i, request in enumerate(requests):
        release, stitch = request["release_ns"], request["stitch_ns"]
        sample_ns = max(t for t in samples if t <= release)
        row = dict(
            plan=i + 1,
            release_ns=release,
            stitch_ns=stitch,
            source_sample_ns=sample_ns,
            source_state=samples[sample_ns].tolist(),
            hold_at_release=hold(release),
            initial_or_proxy_state=(initial if i == 0 else samples[sample_ns]).tolist(),
            proxy_basis="startup predictor from logged inputs"
            if i == 0
            else "logged release observation",
            worker_result=outcome[i]["reason"],
            worker_preparation_s=outcome[i]["wall_s"],
        )
        if i:
            previous_stitch = requests[i - 1]["stitch_ns"]
            knot = previous_stitch + ((stitch - previous_stitch - 1) // 100_000_000) * 100_000_000
            row.update(
                prior_knot_ns=knot,
                stitch_spacing_ns=stitch - previous_stitch,
                first_bound_rad=0.9 * (stitch - knot) / NS,
            )
        row["preview"] = preview_rows(
            preview_at(track, vehicle, reference, row["initial_or_proxy_state"])
        )
        source_rows.append(row)
    historical = load(BASIS)
    candidate = dict(
        anchor=historical["historical_rounded_anchor"],
        previous=historical["historical_rounded_previous"],
        first_bound=source_rows[4]["first_bound_rad"],
    )
    precursor = dict(
        anchor=trace_truth_at(requests[3]["stitch_ns"]).tolist(),
        previous=hold(requests[3]["stitch_ns"]),
        first_bound=source_rows[3]["first_bound_rad"],
    )
    anchors.update(plan4_precursor=precursor, plan5_proxy=candidate)

    base_assets = installed_assets()
    original, original_tire, _, _ = load_configuration(base_assets / profile.VEHICLE)
    cont, maps = matrices(problem.model)
    standard_cont, standard_maps = matrices(SymbolicBicycleV2(original, original_tire))
    sample_states = [("startup_nominal", initial, held_state)]
    sample_states.extend(
        (f"plan{row['plan']}_release_observation", row["source_state"], row["hold_at_release"])
        for row in source_rows
    )
    sample_states.append(("historical_plan5_proxy", candidate["anchor"], candidate["previous"]))
    locally = {}
    for name, x, u in sample_states:
        k = track.sample(x[4]).curvature
        if name == "historical_plan5_proxy":
            k = preview_at(track, vehicle, reference, x).values[0, 0]
        locally[name] = dict(
            k=float(k),
            state=list(x),
            control=u,
            derivative=stability(cont, maps, x, u, k, store_matrices=True),
        )
    # Straight, zero-slip equilibria give known contraction references. Neutral
    # progress and integrator modes are excluded only in the reported fast R.
    grid = {}
    for v in (0.5, 0.55, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0, 1.05, 1.1, 1.2, 1.5, 2.0, 4.0):
        x = [v, 0.0, 0.0, 0.0, 8.0, 0.0]
        grid[v] = dict(
            gym=stability(cont, maps, x, held_state, 0.0),
            frozen_vehicle=stability(standard_cont, standard_maps, x, held_state, 0.0),
        )
    terminal = {}
    a, b = discrete_matrices(vehicle, 1.0, 0.01)
    q, r = DesignScales().weights()
    p = TerminalSchedule(vehicle).matrix(1.0)
    gain = np.linalg.solve(r + b.T @ p @ b, b.T @ p @ a)
    term_scale = np.asarray([0.1, 0.1, 0.5, 1.0])
    terminal = dict(
        matrix=p.tolist(),
        eigenvalues=np.linalg.eigvalsh(p).tolist(),
        cond=float(np.linalg.cond(p)),
        scaled_cond=float(np.linalg.cond(p * term_scale * term_scale[:, None])),
        dare_residual=max(abs((a.T @ p @ a - a.T @ p @ b @ gain + q - p)).sum(axis=1)),
        closed_loop_rho=float(max(abs(np.linalg.eigvals(a - b @ gain)))),
    )
    proxy_preview = preview_at(track, vehicle, reference, candidate["anchor"])
    proxy_roll = flat(
        problem.pack(*problem.cold_start(candidate["anchor"], candidate["previous"], proxy_preview))
    )
    steering = set_steering(problem, candidate["first_bound"])
    vp = problem.parameter_vector(candidate["anchor"], candidate["previous"], proxy_preview, p)
    assert all(np.isfinite(vp))
    write(
        result,
        {
            "source_authority": "SDK retained journal and worker; Plan5 solver arrays unavailable",
            "retained_episodes": source_rows,
            "fixture": anchors,
            "historical_source_delta": (
                np.asarray(source_rows[4]["source_state"])
                - historical["historical_rounded_measurement"]
            ).tolist(),
            "historical_proxy_preview": preview_rows(proxy_preview),
            "historical_proxy_cold_input_residual": resid(
                problem, proxy_roll, vp, steering, proxy_preview
            ),
            "local_linearizations": locally,
            "straight_equilibria": grid,
            "terminal": terminal,
            "normalized_tire_parameters": {
                name: dict(
                    Cf_div_m=p.front_cornering_stiffness / p.mass,
                    Cr_div_m=p.rear_cornering_stiffness / p.mass,
                    yaw_rate_factor=(
                        p.front_cornering_stiffness * p.lf**2 + p.rear_cornering_stiffness * p.lr**2
                    )
                    / p.yaw_inertia,
                )
                for name, p in (("gym", vehicle), ("frozen", original))
            },
            "backend": m1_backend(comparison_site),
        },
    )


def solve(phase, parent, result, track, reference, vehicle, tire):
    substeps = 8 if phase == "rk8" else 4
    data = load(parent)
    fixture = data["fixture"]["plan4_precursor" if phase == "predecessor" else "plan5_proxy"]
    anchor, prior = np.asarray(fixture["anchor"]), np.asarray(fixture["previous"])
    start = perf_counter()
    problem = static_problem(vehicle, tire, substeps)
    steering = set_steering(problem, fixture["first_bound"])
    build_s = perf_counter() - start
    if substeps == 4:
        assert (
            hashlib.sha256(problem.evaluate.serialize().encode()).hexdigest()
            == read_manifest()["prediction"]["graph"]
        )
    assert not Path("ipopt.opt").exists()
    threadpool_limits(limits=1)
    solver = IpoptSolver(problem, {"ipopt.warm_start_init_point": "yes"})
    threadpool_limits(limits=1)
    prep_start = perf_counter()
    preview = preview_at(track, vehicle, reference, anchor)
    param = problem.parameter_vector(
        anchor, prior, preview, TerminalSchedule(vehicle).matrix(preview.values[3, -1])
    )
    if phase == "predecessor":
        guess = problem.cold_start(anchor, prior, preview)
        seed_lineage = "original cold rollout on Plan 4 plant-state proxy"
    else:
        record = load(parent.with_name("predecessor.json"))
        if record["solution_admitted"]:
            predecessor = record["admitted_decision"]
            seed_lineage = "shift of admitted Plan 4 proxy solve"
        else:
            assert record["initial"]["max_constraint"] == record["initial"]["max_variable"] == 0
            predecessor = record["initial_decision"]
            seed_lineage = "shift of Plan 4 proxy's feasible cold rollout; failed iterate discarded"
        guess = shift_solution(*problem.unpack(predecessor), anchor)
    z = problem.pack(*guess)
    init_s = perf_counter() - prep_start

    opt_start = perf_counter()
    # One call through the frozen adapter's configured backend with its exact
    # input fields. Keep the returned primal even when the adapter would drop it.
    answer = solver.backend(
        x0=z, p=param, lbx=problem.lbx, ubx=problem.ubx, lbg=problem.lbg, ubg=problem.ubg
    )
    opt_s = perf_counter() - opt_start
    stats = solver.backend.stats()
    final = flat(answer["x"])
    final_screen = resid(problem, final, param, steering, preview)
    admitted = None
    status = None
    gain_s = None
    if (
        stats["success"]
        and max(final_screen["max_constraint"], final_screen["max_variable"]) <= 1e-6
    ):
        admitted, status = admit_optimizer_output(problem, final, param, anchor, preview)
        if admitted is not None:
            states, controls, slacks = problem.unpack(admitted)
            if np.max(slacks) > 1e-6:
                admitted = None
            else:
                gain_start = perf_counter()
                timestamps = np.arange(9) * 0.1
                packet = TrajectoryPacket(
                    1,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    timestamps,
                    states.T,
                    controls.T,
                    anchor,
                    anchor,
                    stats["return_status"],
                    opt_s,
                    opt_s,
                    curvatures=preview.values[0],
                )
                step = ActuationPredictor(problem.model, track).step
                # Keep M1's nominal interpolant and tracker settings constant.
                _, gains = TVLQR(problem.model, track, 0.01).compute(
                    dense(packet, step, 0.025, 6.0)
                )
                assert np.isfinite(gains).all()
                gain_s = perf_counter() - gain_start
    total_s = perf_counter() - prep_start
    iterations = stats.get("iterations", {})
    write(
        result,
        dict(
            phase=phase,
            substeps=substeps,
            seed_lineage=seed_lineage,
            constraint_rows=len(problem.lbg),
            graph_sha256=hashlib.sha256(problem.evaluate.serialize().encode()).hexdigest(),
            seed_sha256=hashlib.sha256(z.astype("<f8").tobytes()).hexdigest(),
            parameters_sha256=hashlib.sha256(param.astype("<f8").tobytes()).hexdigest(),
            initial_decision=z.tolist(),
            parameter_vector=param.tolist(),
            returned_decision=final.tolist(),
            initial=resid(problem, z, param, steering, preview),
            final=final_screen,
            initial_jacobian=equality_condition(problem, z, param),
            final_jacobian=equality_condition(problem, final, param),
            iter_count=stats["iter_count"],
            status=stats["return_status"],
            solver_success=stats["success"],
            primal_last=iterations.get("inf_pr", [None])[-1],
            scaled_dual_last=iterations.get("inf_du", [None])[-1],
            iterates={k: v for k, v in iterations.items() if k in ("inf_pr", "inf_du", "obj")},
            solution_admitted=admitted is not None,
            admission=status
            and {
                k: v
                for k, v in status.items()
                if k
                not in (
                    "original_decision",
                    "original_float64_le_hex",
                    "restored_decision",
                    "restored_float64_le_hex",
                )
            },
            admitted_decision=None if admitted is None else admitted.tolist(),
            stage_objective_counts={
                k: v for k, v in stats.items() if k.startswith(("t_wall_nlp", "n_call_nlp"))
            },
            graph_build_wall_s=build_s,
            solver_build_wall_s=solver.construction_seconds,
            input_build_wall_s=init_s,
            optimizer_wall_s=opt_s,
            dense_gain_wall_s=gain_s,
            isolated_preparation_wall_s=total_s,
            effective_options=solver.options,
            enumerated_pools=threadpool_info(),
        ),
    )


def read_back(result, track, reference, vehicle, tire):
    cases = {key: load(result.with_name(f"{key}.json")) for key in ("predecessor", "rk4", "rk8")}
    ledgers = [load(result.with_name(f"{key}-ledger.json")) for key in cases]
    wall = sum(row["spent_s"] for row in ledgers)
    assert len(ledgers) == 3 and wall < 15 and all(row["exit_code"] == 0 for row in ledgers)
    basis = load(result.with_name("offline.json"))["fixture"]
    problems = {n: static_problem(vehicle, tire, n) for n in (4, 8)}
    seed_a, seed_b = (np.asarray(cases[k]["initial_decision"]) for k in ("rk4", "rk8"))
    assert seed_a.astype("<f8").tobytes() == seed_b.astype("<f8").tobytes()
    p_a, p_b = (np.asarray(cases[k]["parameter_vector"]) for k in ("rk4", "rk8"))
    assert p_a.astype("<f8").tobytes() == p_b.astype("<f8").tobytes()
    assert cases["rk4"]["effective_options"] == cases["rk8"]["effective_options"]
    shifted = problems[4].pack(
        *shift_solution(*problems[4].unpack(cases["predecessor"]["initial_decision"]), p_a[:6])
    )
    assert shifted.astype("<f8").tobytes() == seed_a.astype("<f8").tobytes()
    checks, reproduced = {}, {}
    for key, case in cases.items():
        n = case["substeps"]
        problem = problems[n]
        fixture = basis["plan4_precursor" if key == "predecessor" else "plan5_proxy"]
        steering = set_steering(problem, fixture["first_bound"])
        preview = preview_at(track, vehicle, reference, fixture["anchor"])
        z = np.asarray(case["initial_decision"])
        p = np.asarray(case["parameter_vector"])
        assert hashlib.sha256(z.astype("<f8").tobytes()).hexdigest() == case["seed_sha256"]
        assert hashlib.sha256(p.astype("<f8").tobytes()).hexdigest() == case["parameters_sha256"]
        assert preview.values.ravel(order="F").tolist() == p[8:-16].tolist()
        assert case["initial"] == resid(problem, z, p, steering, preview)
        raw = np.asarray(case["returned_decision"])
        assert case["final"] == resid(problem, raw, p, steering, preview)
        if case["solution_admitted"]:
            admitted, status = admit_optimizer_output(problem, raw, p, p[:6], preview)
            assert status["accepted"] and admitted.tolist() == case["admitted_decision"]
            max_slack = float(problem.unpack(admitted)[2].max())
            assert max_slack <= 1e-6
        else:
            assert not case["solver_success"]
            max_slack = None
        checks[key] = dict(verified=True, max_slack=max_slack)
    preview = preview_at(track, vehicle, reference, basis["plan5_proxy"]["anchor"])
    rows = {
        n: set_steering(prob, basis["plan5_proxy"]["first_bound"]) for n, prob in problems.items()
    }
    common = {
        n: np.r_[
            0:54,
            *(np.arange(54 + k * (9 + 8 * n), 54 + k * (9 + 8 * n) + 9) for k in range(8)),
            len(prob.lbg) - 4 : len(prob.lbg),
        ]
        for n, prob in problems.items()
    }
    for name in ("lbx", "ubx"):
        assert np.array_equal(getattr(problems[4], name), getattr(problems[8], name))
    for name in ("lbg", "ubg"):
        assert np.array_equal(
            getattr(problems[4], name)[common[4]], getattr(problems[8], name)[common[8]]
        )
    common_evaluations = [
        flat(problems[n].evaluate(seed_a, p_a)[1])[common[n][np.r_[0:6, 54:130]]] for n in (4, 8)
    ]
    assert np.array_equal(*common_evaluations)
    cont, maps = matrices(problems[4].model)
    for key in ("rk4", "rk8"):
        z = np.asarray(cases[key]["admitted_decision"])
        state, commands, _ = problems[4].unpack(z)
        sections = [
            stability(cont, maps, x, u, row[0])
            for x, u, row in zip(state.T[:-1], commands.T, preview.values.T)
        ]
        reproduced[key] = {
            "node_linearizations": sections,
            "cross_residual": {
                n: resid(prob, z, p_a, rows[n], preview) for n, prob in problems.items()
            },
            "cross_equality_condition": {
                n: equality_condition(prob, z, p_a) for n, prob in problems.items()
            },
        }
        assert np.isclose(
            reproduced[key]["cross_residual"][4]["objective"],
            reproduced[key]["cross_residual"][8]["objective"],
            atol=1e-12,
            rtol=0,
        )
    write(
        result,
        dict(
            worker_wall_s=wall,
            calls=len(ledgers),
            ledger=ledgers,
            verified_records=checks,
            cross_model=reproduced,
            common_bounds_equal=True,
            common_nonshooting_rows_equal_at_seed=True,
            decision_and_parameter_inputs_byte_identical=True,
            closed_loop_executions=0,
        ),
    )


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--comparison-site-packages", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--solve", choices=("predecessor", "rk4", "rk8"))
    mode.add_argument("--read-back", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("evidence already exists")
    return args


if __name__ == "__main__":
    args = arguments()
    sys.path.insert(0, str(args.sdk))
    from apex_sim import _set_single_thread

    _set_single_thread()
    import casadi as ca
    import numpy as np
    from _apex_sdk._vendor.fixture_plant import DynamicBicycleV2
    from _apex_sdk.composition import admit_reference
    from _apex_sdk.integrity import digest, read_manifest, verify_installation
    from threadpoolctl import threadpool_info, threadpool_limits

    from apex.control.baseline.lqr import DesignScales, discrete_matrices
    from apex.control.m1 import profile
    from apex.control.m1.assets import installed_assets
    from apex.control.m1.nominal import dense
    from apex.control.m1.prepare import PreparationWorker, steering_rows
    from apex.control.mpc.admission import admit_optimizer_output
    from apex.control.mpc.controller import MPCController
    from apex.control.mpc.cost import CostScales, TerminalSchedule
    from apex.control.mpc.preview import make_preview
    from apex.control.mpc.problem import MPCConfig, MPCProblem
    from apex.control.mpc.warm_start import shift_solution
    from apex.control.trajectory.packet import TrajectoryPacket
    from apex.control.trajectory.prediction import ActuationPredictor
    from apex.control.trajectory.tracker import TVLQR
    from apex.optimization.solvers.ipopt import IpoptSolver
    from apex.physics_v2.config import load_configuration
    from apex.physics_v2.symbolic import SymbolicBicycleV2

    track, reference, _ = admit_reference()
    vehicle, tire, _, _ = load_configuration(args.sdk / "_apex_sdk/assets/vehicle.json")
    if args.solve:
        solve(
            args.solve,
            args.output.with_name("offline.json"),
            args.output,
            track,
            reference,
            vehicle,
            tire,
        )
    elif args.read_back:
        read_back(args.output, track, reference, vehicle, tire)
    else:
        offline(args.output, track, reference, vehicle, tire, args.comparison_site_packages)
