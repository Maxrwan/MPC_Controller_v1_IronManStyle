"""One-use steering recovery screens on the existing causal ASAP runner."""

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_ext.authority import ROOT, digest, write
from experiments.a1_ext.cli import environment

from . import asap_s
from .asap_s import require
from .qualification import DOC, LIMITS, read
from .recovery import block_toolchain

BASE = "e1bcd1287b64c14086e648881674abab5bc76a6d"
OUT = ROOT / "results/tracking_recovery"
PATHS = (
    "experiments/a1_closure/tracking_recovery.py",
    "experiments/a1_closure/reversal.py",
    "tests/unit/test_tracking_recovery.py",
    "docs/computation/architecture_closure/asap_s/VERIFICATION.md",
    "docs/CODEX_HANDOFF.md",
)


@dataclass(frozen=True)
class Candidate:
    steering: float = 1.0
    longitudinal: float = 1.0
    feedback: bool = False
    symbolic: bool = False

    def set_objective(self, problem):
        """Increase only the existing steering increment penalty from 1 to 4."""
        import casadi as ca

        from apex.control.mpc.cost import RATE_WEIGHTS

        z, p = problem.nlp["x"], problem.nlp["p"]
        delta = z[problem.nx : problem.nx + problem.nu : 2]
        increments = delta - ca.vertcat(p[6], delta[:-1])
        extra = 3 * RATE_WEIGHTS[0] * problem.config.costs.rate * ca.sumsqr(increments)
        problem.nlp = dict(problem.nlp, f=problem.nlp["f"] + extra)
        problem.evaluate = ca.Function("smooth_nlp", [z, p], [problem.nlp["f"], problem.nlp["g"]])
        parts = problem.evaluate_components(z, p)
        for name in ("input_increment", "total"):
            parts[problem.component_names.index(name)] += extra
        problem.evaluate_components = ca.Function("smooth_components", [z, p], [parts])

    def configure(self, problem, planner, tracker):
        from .reversal import reweight

        for bound in (problem.lbx, problem.ubx):
            controls = bound[problem.nx : problem.nx + problem.nu].reshape(-1, 2)
            controls *= (self.steering, self.longitudinal)
        if self.feedback:
            reweight(planner.inner.gain_builder)
        require(
            tracker.config.steering_rate == 1 and tracker.config.dt == 0.01,
            "physical feedback authority changed",
        )

    def instrument(self, runner, config):
        import hashlib
        from time import perf_counter

        config.update(
            graph_sha256=hashlib.sha256(runner.problem.evaluate.serialize().encode()).hexdigest(),
            nominal_box=[
                b[runner.problem.nx : runner.problem.nx + 2]
                for b in (runner.problem.lbx, runner.problem.ubx)
            ],
            feedback_q=runner.gains.builder.q,
            feedback_r=runner.gains.builder.r,
        )
        release = runner.release

        def timed_release():
            start = perf_counter()
            evidence_before = runner.evidence.evidence_wall
            release()
            elapsed = perf_counter() - start
            if runner.job.cost is not None:
                runner.job.cost["release_compute_s"] = elapsed - (
                    runner.evidence.evidence_wall - evidence_before
                )
                runner.job.cost["release_instrumented_s"] = elapsed

        runner.release = timed_release

    def measure(self, raw, metrics, groups):
        from experiments.a1_pi.benchmark import distribution

        recurring = [r for r in raw["plans"] if not r["startup"]]
        metrics["complete_compute"] = distribution(
            [r["release_compute_s"] + r["stitch_wall_s"] for r in recurring]
        )
        metrics["including_journal"] = distribution(
            [r["release_instrumented_s"] + r["stitch_wall_s"] for r in recurring]
        )
        failure = raw["failure"]
        if failure and failure["id"] == "AC-ASAP-HANDOFF-01":
            metrics["authority"]["rejected"] += 1
        metrics["peak_accepted_handoff_error"] = [
            max((abs(h["physical_error"][i]) for h in raw["handoffs"]), default=None)
            for i in range(6)
        ]
        metrics["peak_stitch_difference"] = max(
            (abs(v) for h in raw["handoffs"] for v in h["state_jump"]), default=None
        )
        metrics["accepted_commit_count"] = len(recurring)
        metrics["total_recurring_releases"] = len(groups.get("asap_release", []))

    def quality(self, metrics):
        reference = read(DOC / "analysis.json")["per_case"]["A-JIT"]

        def measures(m):
            rms = m["planning_tracking"]["rms"]
            return [
                m["lap_times_s"][0],
                rms[5],
                rms[3],
                rms[0],
                m["authority"]["missed"] / m["lap_times_s"][0],
            ]

        out = {}
        for key, base, actual, relative, floor in zip(
            ("lap_s", "lateral_m", "heading_rad", "vx_mps", "misses_per_s"),
            measures(reference),
            measures(metrics),
            (0.02, 0.1, 0.1, 0.1, 0),
            (0.1, 0.005, 0.01, 0.05, 0.05),
            strict=True,
        ):
            limit = base + max(relative * base, floor)
            out[key] = dict(
                reference=base, limit=limit, actual=actual, passed=bool(actual <= limit)
            )
        return out


# Use S2 as the common baseline. All cases retain its steering-rate headroom.
CASES = {
    "amplitude": Candidate(steering=0.9),
    "actuators": Candidate(steering=0.9, longitudinal=0.9),
    "feedback": Candidate(feedback=True),
    "smooth": Candidate(symbolic=True),
}


def select(stage, attempts):
    require(stage not in attempts, "stage already consumed")
    require(
        all("wall_s" in a and a["valid_exit"] for a in attempts.values()), "unresolved worker stop"
    )
    if stage in CASES:
        require("lap" not in attempts and len(attempts) < 8, "screen gate closed")
        return stage
    if stage == "lap":
        winners = [k for k in CASES if attempts.get(k, {}).get("passed")]
        require(bool(winners), "no passing screen")
        return winners[0]
    require(attempts.get("lap", {}).get("passed"), "nominal lap gate")
    return attempts["lap"]["candidate"]


def dispatch(stage, shared):
    import psutil

    source = asap_s.source_identity(BASE, PATHS)
    history = read(DOC / "asap_s/EVIDENCE.json")
    prior = history["cumulative_worker_ledger_s"]
    require(
        prior
        == history["prior_numerical_wall_s"]
        + sum(a["wall_s"] for a in history["archived_outcomes"].values()),
        "prior ledger mismatch",
    )
    limit = min(500.0, LIMITS["aggregate_s"] - prior)
    OUT.mkdir(exist_ok=True)
    for tree in (ROOT, shared):
        check = preflight(tree, aggregate_limit=3 * 2**30)
        require(check["free_bytes"] >= LIMITS["initial_free_bytes"], "disk prerequisite")
    require(psutil.virtual_memory().available >= 2**30, "memory prerequisite")
    guard = OUT / "MEASURED_ACTIVE"
    with guard.open("x") as f:
        f.write(str(os.getpid()))
    try:
        path = OUT / "ledger.json"
        ledger = read(path) if path.exists() else dict(prior_s=prior, limit_s=limit, attempts={})
        attempts = ledger["attempts"]
        name = select(stage, attempts)
        if stage not in CASES:
            previous = attempts[name]
            require(previous["revision"] == source["revision"], "candidate source changed")
        timeout = min(
            85 if stage in CASES else 170, limit - sum(a["wall_s"] for a in attempts.values()) - 0.5
        )
        require(timeout >= (30 if stage in CASES else 80), "insufficient budget")
        folder = OUT / stage
        claim = dict(stage=stage, candidate=name, policy="s2", source=source, wall_limit_s=timeout)
        if stage == "disturbance":
            claim["nominal_sha256"] = attempts["lap"]["raw_sha256"]
        folder.mkdir()
        write(folder / "claim.json", claim)
        attempts[stage] = dict(candidate=name, revision=source["revision"], claimed=True)
        write(path, ledger)
        env = environment()
        env.update(
            APEX_CLOSURE_NATIVE_PHASE="load-only",
            TMPDIR=str(folder),
            DYLD_LIBRARY_PATH=str(asap_s.OUTPUT / "native/shared-build/artifact"),
        )
        block_toolchain(env, folder)
        receipt = supervise(
            [
                sys.executable,
                "-B",
                "-m",
                "experiments.a1_closure.tracking_recovery",
                stage,
                "--worker",
            ],
            folder=folder,
            cwd=ROOT,
            env=env,
            timeout=timeout,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        result = read(folder / "summary.json") if (folder / "summary.json").exists() else {}
        valid = (
            receipt["reason"] == "worker_exit"
            and receipt["returncode"] in (0, 2)
            and bool(result)
            and read(folder / "reconciliation.json")["passed"]
            and not (folder / "toolchain-denied.jsonl").exists()
        )
        passed = valid and receipt["returncode"] == 0 and result["passed"]
        attempts[stage].update(
            valid_exit=valid,
            passed=passed,
            wall_s=receipt["wall_s"],
            raw_sha256=digest(folder / "raw.json") if (folder / "raw.json").exists() else None,
        )
        ledger["charged_s"] = sum(a["wall_s"] for a in attempts.values())
        write(path, ledger)
        print(
            stage,
            attempts[stage],
            result.get("status"),
            result.get("end_time_s"),
            (result.get("failure") or {}).get("observed"),
            ledger["charged_s"],
        )
        return 0 if passed else 2
    finally:
        guard.unlink()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=(*CASES, "lap", "disturbance"))
    parser.add_argument("--shared", type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if not args.worker:
        return dispatch(args.stage, args.shared.resolve())
    folder = OUT / args.stage
    claim = read(folder / "claim.json")
    require(
        (OUT / "MEASURED_ACTIVE").read_text()
        == str(os.getppid())
        == os.environ["APEX_A1_EXT_OWNER"]
        and claim["stage"] == args.stage
        and claim["source"] == asap_s.source_identity(BASE, PATHS)
        and __debug__,
        "source-bound supervised worker required",
    )
    from threading_study.config import configure_accelerate
    from threadpoolctl import threadpool_limits

    native = configure_accelerate(1)
    with threadpool_limits(limits=1):
        return asap_s.worker(folder, claim, native, experiment=CASES[claim["candidate"]])


if __name__ == "__main__":
    raise SystemExit(main())
