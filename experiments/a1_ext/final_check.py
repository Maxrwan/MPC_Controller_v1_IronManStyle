"""One four-solve retained-fixture parity check; never a closed-loop campaign."""

import json
from time import perf_counter

import numpy as np

from experiments.a1_ext.authority import DOC, ROOT, verify, write
from experiments.a1_ext.jit import JITUnavailable, make_solver
from experiments.a1_pi.benchmark import BackendClock
from experiments.a1_pi.preparation import controller


def parity(out, native):
    import casadi as ca
    import psutil

    from apex.optimization.solvers.ipopt import IpoptSolver

    plan = json.loads((DOC / "final_readiness/CHECK_PLAN.json").read_text())
    snapshots = json.loads((ROOT / "docs/computation/a1_pi/fixtures/snapshots.json").read_text())[
        "snapshots"
    ]
    result = dict(
        source=verify(), native=native, casadi=ca.__version__, plan=plan, rows=[], viable=False
    )
    ordinary, _, _ = controller("G2G10")
    ordinary.solver = IpoptSolver(ordinary.problem, {"ipopt.warm_start_init_point": "yes"})
    compiled, _, _ = controller("G2G10")
    try:
        compiled.solver, setup = make_solver(compiled.problem, out / "compilation")
        result["initialization"] = setup
    except JITUnavailable as error:
        result["unavailable"] = str(error)
        write(out / "parity.json", result)
        return 0
    for c in (ordinary, compiled):
        c.solver.backend = BackendClock(c.solver.backend)
    for name in plan["contexts"]:
        s = next(s for s in snapshots if s["id"] == name)
        attempts = {}
        for method, c in [("C", ordinary), ("C-JIT", compiled)]:
            c.solution = tuple(np.asarray(v).copy() for v in s["warm_seed"])
            x = s["release"]["context"]["state"]
            u = s["release"]["tracker_previous"]
            start = perf_counter()
            c.compute_control(x, {"dt": c.config.dt, "previous_control": u})
            record = dict(
                snapshot=name,
                method=method,
                call_wall_s=perf_counter() - start,
                diagnostics=c.diagnostics(),
                invocation=c.solver.backend.last,
                admitted=None if c.solution is None else [v.tolist() for v in c.solution],
            )
            attempts[method] = record
            result["rows"].append(record)
            write(out / "parity_partial.json", result)
        a, b = attempts["C"], attempts["C-JIT"]
        checks = {}
        checks["admission"] = all(
            r["diagnostics"]["success"]
            and r["diagnostics"]["optimizer_output_admission"]["accepted"]
            for r in (a, b)
        )
        for key in ("x0", "p", "lbx", "ubx", "lbg", "ubg"):
            checks["same_" + key] = (
                a["invocation"]["request"][key]["float64_le_hex"]
                == b["invocation"]["request"][key]["float64_le_hex"]
            )
        if checks["admission"]:
            sa, ua, _ = [np.asarray(v) for v in a["admitted"]]
            sb, ub, _ = [np.asarray(v) for v in b["admitted"]]
            checks["states"] = bool(
                np.max(abs(sa - sb)) <= plan["state_maximum_absolute_difference"]
            )
            checks["inputs"] = bool(
                np.max(abs(ua - ub)) <= plan["input_maximum_absolute_difference"]
            )
            checks["objective"] = bool(
                np.isclose(
                    a["diagnostics"]["objective"],
                    b["diagnostics"]["objective"],
                    atol=plan["objective_absolute_tolerance"],
                    rtol=plan["objective_relative_tolerance"],
                )
            )
            p = np.asarray(b["invocation"]["request"]["p"]["values"]).ravel()
            z = compiled.problem.pack(*compiled.solution)
            f, g = compiled.problem.evaluate(z, p)
            cf = compiled.solver.backend.get_function("nlp_f")(z, p)
            cg = compiled.solver.backend.get_function("nlp_g")(z, p)
            checks["compiled_oracle"] = bool(
                np.allclose(
                    f,
                    cf,
                    atol=plan["oracle_absolute_tolerance"],
                    rtol=plan["oracle_relative_tolerance"],
                )
                and np.allclose(
                    g,
                    cg,
                    atol=plan["oracle_absolute_tolerance"],
                    rtol=plan["oracle_relative_tolerance"],
                )
            )
            result.setdefault("differences", {})[name] = dict(
                state_max=float(np.max(abs(sa - sb))),
                input_max=float(np.max(abs(ua - ub))),
                objective=abs(a["diagnostics"]["objective"] - b["diagnostics"]["objective"]),
            )
        result.setdefault("checks", {})[name] = checks
    result["viable"] = bool(
        len(result["rows"]) == 4 and all(all(c.values()) for c in result["checks"].values())
    )
    result["observed_threads"] = psutil.Process().num_threads()
    if result["observed_threads"] != 1:
        raise RuntimeError("Native SINGLE changed")
    write(out / "parity.json", result)
    return 0
