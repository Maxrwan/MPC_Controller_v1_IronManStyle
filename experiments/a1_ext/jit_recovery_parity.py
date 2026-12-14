"""Compare retained requests and evaluated IPOPT oracles without new solves."""

import json
from statistics import mean, median

import numpy as np
from physics_refinement_v2.evidence import inspect_journal

from experiments.a1_ext.authority import DOC


def residual(a, b):
    return float(np.max(np.abs(np.asarray(a) - np.asarray(b)), initial=0))


def within(a, b, atol, rtol=0):
    return bool(np.allclose(a, b, atol=atol, rtol=rtol))


def values(row):
    return np.asarray(row["values"], dtype=float).reshape(row["shape"])


def records(folder, kind):
    journal = inspect_journal(folder)
    if journal["torn_final_record"]:
        raise ValueError("Incomplete attempt journal")
    result = {}
    for row in journal["records"]:
        if row["kind"] == kind:
            payload = row["payload"]
            owner = payload["cost"] if kind == "preparation_cost" else payload
            if owner["plan_id"] in result:
                raise ValueError("Duplicate plan ID in attempt journal")
            result[owner["plan_id"]] = payload
    return result


def oracles(a, b, decision, parameters, dual, plan):
    checks = {}
    for name in ("nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l"):
        # Some builds expose f/g through the combined derivative callbacks only.
        if name not in a.get_function() or name not in b.get_function():
            if name.startswith(("nlp_grad", "nlp_jac", "nlp_hess")):
                checks[name] = dict(passed=False, reason="Required derivative oracle unavailable")
            continue
        args = [decision, parameters]
        if name == "nlp_hess_l":
            args.extend((1.0, dual))
        left, right = a.get_function(name)(*args), b.get_function(name)(*args)
        if not isinstance(left, tuple):
            left, right = (left,), (right,)
        checks[name] = dict(
            passed=all(
                within(x, y, plan["oracle_absolute_tolerance"], plan["oracle_relative_tolerance"])
                for x, y in zip(left, right)
            ),
            max_abs=[residual(x, y) for x, y in zip(left, right)],
        )
    return checks


def compare(folder, snapshots, ordinary, compiled_backend, repetitions):
    plan = json.loads((DOC / "final_readiness/CHECK_PLAN.json").read_text())
    rows = json.loads((folder / "complete_samples.json").read_text())
    by_id = {(r["snapshot"], r["variant"], r["repetition"]): r for r in rows}
    pairs = []
    timings = {}
    for fixture in snapshots:
        name = fixture["id"]
        old, new = (folder / (name + "-" + variant) for variant in ("C", "C-JIT"))
        backends = [records(path, "original_backend") for path in (old, new)]
        preparations = [records(path, "preparation_cost") for path in (old, new)]
        for i in range(repetitions):
            ar, br = (by_id[name, variant, i] for variant in ("C", "C-JIT"))
            pair = dict(snapshot=name, repetition=i, passed=False)
            pairs.append(pair)
            if not (ar["success"] and br["success"]):
                pair["reason"] = "At least one prepare/admission failed"
                continue
            ca, cb = (p[i]["candidate"] for p in preparations)
            ba, bb = (d[i]["record"] for d in backends)
            request = ba["request"]
            ra, rb = ar["cost"]["event"], br["cost"]["event"]
            primal = values(ba["answer"]["x"])
            params = values(request["p"])
            fa, ga = ordinary.problem.evaluate(primal, params)
            fb = compiled_backend.get_function("nlp_f")(primal, params)
            gb = compiled_backend.get_function("nlp_g")(primal, params)
            oracle = oracles(
                ordinary.solver.backend,
                compiled_backend,
                primal,
                params,
                values(ba["answer"]["lam_g"]),
                plan,
            )
            checks = dict(
                identical_request=all(
                    x["float64_le_hex"] == bb["request"][k]["float64_le_hex"]
                    for k, x in request.items()
                ),
                admission=all(r["optimizer_output_admission"]["accepted"] for r in (ra, rb)),
                objective=within(
                    ra["objective"],
                    rb["objective"],
                    plan["objective_absolute_tolerance"],
                    plan["objective_relative_tolerance"],
                ),
                states=within(
                    ca["states"], cb["states"], plan["state_maximum_absolute_difference"]
                ),
                inputs=within(
                    ca["controls"], cb["controls"], plan["input_maximum_absolute_difference"]
                ),
                gains=within(ca["gains"], cb["gains"], 1e-5, 1e-7),
                original_evaluator=within(fa, fb, 1e-8, 1e-10) and within(ga, gb, 1e-8, 1e-10),
                oracle=bool(oracle) and all(row["passed"] for row in oracle.values()),
            )
            pair.update(
                passed=all(checks.values()),
                checks=checks,
                oracles=oracle,
                objective_abs=residual(ra["objective"], rb["objective"]),
                states_max_abs=residual(ca["states"], cb["states"]),
                inputs_max_abs=residual(ca["controls"], cb["controls"]),
                gains_max_abs=residual(ca["gains"], cb["gains"]),
                status=[r["status"] for r in (ra, rb)],
                iterations=[r["iterations"] for r in (ra, rb)],
                admission=[r["optimizer_output_admission"] for r in (ra, rb)],
            )
        for variant in ("C", "C-JIT"):
            recurring = [
                row
                for row in rows
                if row["snapshot"] == name
                and row["variant"] == variant
                and row["success"]
                and row["partition"] == "same_retained_warm_seed"
            ]
            timings[name + "/" + variant] = {
                label: dict(
                    n=len(samples),
                    mean_s=mean(samples),
                    median_s=median(samples),
                    max_s=max(samples),
                )
                for label, samples in (
                    ("solver", [r["cost"]["solver_invocation"]["wall_s"] for r in recurring]),
                    ("ready", [r["complete_latency_s"] for r in recurring]),
                )
                if samples
            }
    return dict(passed=all(p["passed"] for p in pairs), pairs=pairs, recurring=timings)
