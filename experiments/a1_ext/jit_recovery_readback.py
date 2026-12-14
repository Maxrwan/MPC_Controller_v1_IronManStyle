"""Recover parity from retained observations and the existing Mac JIT library."""

import platform
import resource
from time import perf_counter

from experiments.a1_ext.authority import ROOT, digest, verify, write
from experiments.a1_ext.jit_recovery import FIXTURES, OUT, REPETITIONS, read


def main():
    from threading_study.config import configure_accelerate

    assert platform.system() == "Darwin" and platform.machine() == "arm64"
    native = configure_accelerate(1)
    import casadi as ca
    import psutil
    from threadpoolctl import threadpool_limits

    from apex.optimization.solvers.ipopt import IpoptSolver
    from experiments.a1_ext.jit_recovery_parity import compare
    from experiments.a1_pi.preparation import controller

    start = perf_counter()
    out = OUT / "readback"
    out.mkdir()
    source = verify()
    folder = OUT / "O2"
    original = read(folder / "result.json")
    assert original["outcome"] == "sampling"
    assert "KeyError: 'plan_id'" in (OUT / "O2.worker.log").read_text()
    assert read(OUT / "O2.supervisor.json")["reason"] == "worker_exit"
    snapshot_defs = read(ROOT / "docs/computation/a1_pi/fixtures/snapshots.json")["snapshots"]
    snapshots = [next(row for row in snapshot_defs if row["id"] == name) for name in FIXTURES]
    setup = original["compiled_setup"]["jit"]
    receipts = {r["phase"]: r for r in setup["receipts"]}
    assert receipts.keys() == {"compile", "link"}
    assert all(r["returncode"] == 0 for r in receipts.values())
    link = receipts["link"]["command"]
    library = folder / "jit_G2G10" / link[link.index("-o") + 1].split("/")[-1]
    assert library.is_file()
    source_path = (
        folder
        / "jit_G2G10"
        / next(name for name in receipts["compile"]["command"] if name.endswith(".c"))
    )

    with threadpool_limits(limits=1):
        ordinary, _, _ = controller("G2G10")
        ordinary.solver = IpoptSolver(ordinary.problem, {"ipopt.warm_start_init_point": "yes"})
        names = ("nlp_f", "nlp_g", "nlp_grad_f", "nlp_jac_g", "nlp_hess_l")
        functions = {name: ca.external(name, str(library)) for name in names}

        class CompiledOracles:
            def get_function(self, name=None):
                return functions[name] if name is not None else list(functions)

        report = compare(folder, snapshots, ordinary, CompiledOracles(), REPETITIONS)
        threads = psutil.Process().num_threads()
        assert threads == 1
    write(
        out / "result.json",
        dict(
            source=source,
            retained_numeric_source=original["source"],
            parity=report,
            native=native,
            observed_threads=threads,
            compiler_setup=setup,
            casadi=ca.__version__,
            library_sha256=digest(library),
            generated_source_sha256=digest(source_path),
            worker_wall_s=perf_counter() - start,
            readback_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            compilation_invocations=0,
            optimizer_invocations=0,
        ),
    )
    print(json_summary(report))
    return 0 if report["passed"] else 1


def json_summary(report):
    import json

    return json.dumps(
        dict(
            passed=report["passed"],
            pairs=len(report["pairs"]),
            failed=[
                (p["snapshot"], p["repetition"], p.get("checks"))
                for p in report["pairs"]
                if not p["passed"]
            ],
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
