"""Protected Pi-only one-build worker. Importing this module starts no execution."""

import os
import signal
import subprocess
import sys
import traceback
from time import monotonic, perf_counter

from experiments.a1_ext.authority import write

from .contract import (
    COUNTS,
    FIXTURES,
    LIMITS,
    OUT,
    ROOT,
    RetryFailure,
    check,
    check_authorization,
    read,
    source_contract,
)


def phase(folder, name):
    write(folder / "phase.json", dict(phase=name, pid=os.getpid(), monotonic_s=monotonic()))


def check_oracles(results):
    failed = {
        fixture: [name for name, row in checks.items() if not row["passed"]]
        for fixture, checks in results.items()
    }
    required = {"nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l"}
    check(
        set(results) == set(FIXTURES)
        and all(set(rows) == required for rows in results.values())
        and not any(failed.values()),
        "PI-JIT-ORACLE-01",
        "CasADi/IPOPT oracle parity",
        "setup",
        dict(
            fixtures=list(FIXTURES),
            passing=["objective", "constraints", "gradient", "Jacobian", "Lagrangian Hessian"],
        ),
        dict(oracles={fixture: sorted(rows) for fixture, rows in results.items()}, failed=failed),
        "start recurring measurements",
    )


def run(folder):
    from .launch import check_platform

    check_platform()
    owner = os.environ.get("APEX_A1_EXT_OWNER")
    check(
        owner == str(os.getppid()) and folder == OUT / "native",
        "PI-JIT-WORKER-01",
        "worker ownership",
        "startup",
        dict(parent_pid=os.getppid(), output=str(OUT / "native")),
        dict(owner=owner, output=str(folder)),
        "initialize native backend",
    )
    claim = read(OUT / "claim.json")
    remaining = claim["setup_start_monotonic_s"] + LIMITS["setup_wall_s"] - monotonic()
    check(
        0 < remaining <= LIMITS["setup_wall_s"],
        "PI-JIT-SETUP-01",
        "bounded setup",
        "startup",
        f"remaining allowance in (0, {LIMITS['setup_wall_s']}] seconds",
        remaining,
        "start native setup",
    )
    signal.setitimer(signal.ITIMER_REAL, remaining)
    phase(folder, "setup")
    guard = read(OUT.parent / "MEASURED_ACTIVE")
    source, manifest_sha256 = source_contract()
    check_authorization(claim["authorization"], source["revision"], manifest_sha256)
    check(
        claim["source"] == source and guard == claim["guard"] and guard["pid"] == os.getppid(),
        "PI-JIT-WORKER-02",
        "worker claim",
        "startup",
        dict(source=source, pid=os.getppid(), authorized_output=OUT.name),
        dict(source=claim["source"], guard=guard),
        "initialize native backend",
    )

    try:
        from threadpoolctl import threadpool_limits

        from experiments.a1_ext.benchmark import complete
        from experiments.a1_ext.pipeline import Pipeline
        from experiments.a1_ext.target_jit import graph_digest, validate_oracles
        from experiments.a1_pi.benchmark import distribution
        from experiments.a1_pi.support import environment

        snapshot_path = ROOT / "docs/computation/a1_pi/fixtures/snapshots.json"
        available = {row["id"]: row for row in read(snapshot_path)["snapshots"]}
        check(
            all(name in available and available[name]["point"] == "G2G10" for name in FIXTURES),
            "PI-JIT-FIXTURE-02",
            "retained fixtures",
            "setup",
            FIXTURES,
            sorted(available),
            "select the three timing contexts",
        )
        snapshots = [available[name] for name in FIXTURES]
        directory = folder / "jit_G2G10"
        with threadpool_limits(limits=1):
            before = environment()
            write(folder / "environment_before.json", before)
            start = perf_counter()
            pipeline = Pipeline(
                "C-JIT",
                "G2G10",
                None,
                None,
                jit_directory=directory,
                jit_options=dict(optimization="-O2", watchdog_s=LIMITS["compiler_watchdog_s"]),
            )
            init = pipeline.initialization
            setup = dict(full_pipeline_initialization_s=perf_counter() - start, jit=init)
            receipts = init["receipts"]
            counts = {
                name: sum(item["phase"] == name for item in receipts)
                for name in ("compile", "link")
            }
            check(
                counts == {"compile": 1, "link": 1} and len(receipts) == 2,
                "PI-JIT-COMPILER-01",
                "native build",
                "setup",
                {"compile": 1, "link": 1},
                counts,
                "qualify the single-build lifecycle",
            )
            start = perf_counter()
            oracle_checks = validate_oracles(pipeline, snapshots)
            setup["oracle_validation_s"] = perf_counter() - start
            from experiments.a1_ext.authority import digest

            write(
                folder / "native_build.json",
                dict(
                    source=source,
                    setup=setup,
                    checks=oracle_checks,
                    environment=before,
                    graph_sha256=graph_digest(pipeline.controller.problem),
                    artifacts={
                        p.name: digest(p) for p in sorted(directory.iterdir()) if p.is_file()
                    },
                    compiler_version=subprocess.check_output(
                        ["cc", "--version"], text=True, timeout=5
                    ),
                ),
            )
            check_oracles(oracle_checks)
            # Start the separately bounded timing phase only after native artifact parity.
            phase(folder, "timing")
            write(folder / "export_boundary.json", dict(monotonic_start_s=monotonic()))
            signal.setitimer(signal.ITIMER_REAL, LIMITS["timing_wall_s"])
            summary = complete(
                snapshots,
                folder,
                ["C-JIT"],
                repetitions=COUNTS["solution_repetitions_per_fixture"],
                source=source["revision"],
                hardware=before["hardware_identity"],
                prepared={("G2G10", "C-JIT"): (pipeline, setup)},
            )
            rows = read(folder / "complete_samples.json")
            partitions = {}
            for label in ("first_invocation", "same_retained_warm_seed"):
                in_partition = [r for r in rows if r["success"] and r["partition"] == label]
                partitions[label] = dict(
                    optimizer_wall=distribution(
                        [r["cost"]["solver_invocation"]["wall_s"] for r in in_partition]
                    ),
                    solution_ready_wall=distribution(
                        [r["complete_latency_s"] for r in in_partition]
                    ),
                    gain_generation_wall=distribution(
                        [r["cost"]["gain_construction_wall_s"] for r in in_partition]
                    ),
                )
            expected = len(FIXTURES) * COUNTS["solution_repetitions_per_fixture"]
            good = not summary["failures"] and summary["attempts"] == expected
            good = good and pipeline.backend_calls == expected
            good = good and partitions["first_invocation"]["optimizer_wall"]["count"] == 1
            good = good and partitions["same_retained_warm_seed"]["optimizer_wall"]["count"] == 8
            write(
                folder / "result.json",
                dict(
                    outcome="completed" if good else "timing_failures",
                    summary=summary,
                    partitions=partitions,
                    native_invocations=pipeline.backend_calls,
                    environment_after=environment(),
                ),
            )
            check(
                good,
                "PI-JIT-TIMING-01",
                "complete solution generation",
                "timing",
                "nine successful native observations, first=1 and recurring=8",
                dict(summary=summary, invocations=pipeline.backend_calls, partitions=partitions),
                "qualify recurring timing",
            )
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
    return 0


if __name__ == "__main__":
    from pathlib import Path

    destination = Path(sys.argv[1])
    try:
        raise SystemExit(run(destination))
    except Exception as error:
        state = read(destination / "phase.json") if (destination / "phase.json").is_file() else {}
        failure = (
            error
            if isinstance(error, RetryFailure)
            else RetryFailure(
                "PI-JIT-WORKER-03",
                "native retry worker",
                state.get("phase", "startup"),
                "successful native build, parity and timing",
                repr(error),
                "qualify target result",
            )
        )
        record = dict(**failure.details, traceback=traceback.format_exc())
        if (
            destination == OUT / "native"
            and destination.is_dir()
            and os.environ.get("APEX_A1_EXT_OWNER") == str(os.getppid())
        ):
            write(destination / "failure.json", record)
        print(record["traceback"], file=sys.stderr)
        raise
