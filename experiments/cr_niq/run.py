"""Serial one-use CR-NIQ claims. No controller or solver imports before worker setup."""

import os
import sys
from pathlib import Path

import psutil
from physics_refinement_v2.run import preflight

from experiments.a1.supervision import supervise
from experiments.a1_closure import asap_s
from experiments.a1_closure.asap_s import require
from experiments.a1_closure.qualification import DOC, LIMITS, read
from experiments.a1_closure.recovery import block_toolchain
from experiments.a1_ext.authority import ROOT, digest, git, write
from experiments.a1_ext.cli import environment

BASE = "4a5774ff9733d41c60d458355075949b8ee3cf97"
PROTOCOL = "b3fcb8da8b348001e99733b53f385a11b4b75c09"
OUT = ROOT / "results/cr_niq"
IMAGE = ROOT / "results/native"
LOCK = OUT / "MEASURED_ACTIVE"
LEDGER = OUT / "ledger.json"
CASES = "NA EA FA FP BA BP IA DA DP MA MP HA HP".split()
IMPULSES = {
    "E": (21.7895, 0.025, 0, 0),
    "D": (21.7895, -0.025, 0, 0),
    "H": (33.0, 0.015, 0.030, 0.15),
}


def source():
    asap_s.BRANCH = "codex/comparative-robustness-qualification"
    git("merge-base", "--is-ancestor", PROTOCOL, "HEAD")
    require(
        not git("diff", PROTOCOL, "HEAD", "--", "docs/computation/cr_niq/PROTOCOL.md"), "protocol"
    )
    paths = git("diff", "--name-only", BASE, "HEAD").splitlines()
    require(
        all(
            p.startswith(
                ("experiments/cr_niq/", "docs/computation/cr_niq/", "tests/unit/test_cr_niq.py")
            )
            for p in paths
        ),
        "source scope",
    )
    return asap_s.source_identity(BASE, paths)


def trigger(rows, case):
    target, dy, dpsi, dr = IMPULSES[case]
    valid = [
        r
        for r in rows
        if abs(r["s_abs"] - target) <= 0.10
        and abs(r["time"] % 0.01 - 0.005) < 1e-8
        and max(r["front_utilization"], r["rear_utilization"]) < 0.95
    ]
    chosen = min(valid, key=lambda r: abs(r["s_abs"] - target))
    return dict(time=round(chosen["time"], 3), nominal=chosen, offset=[0, 0, dr, dpsi, 0, dy])


def mechanical():
    severity = []
    for name in ("FA", "FP"):
        raw = read(OUT / name / "raw.json")
        if raw["failure"] or raw["stop_reason"] != "duration":
            return 0.025
        for h in raw["handoffs"]:
            e = (
                h["physical_error"]
                if name == "FP"
                else [h["error_" + k] for k in ("vx", "vy", "r", "e_psi", "s_abs", "e_y")]
            )
            severity.extend(abs(v) / lim for v, lim in zip(e, (0.5, 0.5, 1, 0.2, 0.75, 0.15)))
    return 0.025 if max(severity) >= 0.9 else 0.05


def specification(name, ledger):
    spec = dict(
        name=name,
        source=source(),
        duration={"N": 40, "H": 10}.get(name[0], 8),
        mechanical=mechanical() if name[0] == "M" else 0,
        impulse=None,
    )
    if name[0] in IMPULSES:
        path = (OUT / "NA" if name[1] == "A" else ROOT / "results/retained/NP") / "raw.json"
        expected = (
            ledger["NA"]["raw"]
            if name[1] == "A"
            else read(DOC / "tracking_recovery/manifest.json")["members"]["lap/raw.json"]
        )
        require(digest(path) == expected, "nominal integrity")
        spec.update(impulse=trigger(read(path)["states"], name[0]), nominal_digest=expected)
    return spec


def budget(ledger, name):
    require(name in CASES and name not in ledger and len(ledger) < 16, "consumed or out of scope")
    remaining = 600 - sum(a["wall_s"] for a in ledger.values())
    paired = name[1] == "A" and name[0] + "P" in CASES
    limit = min(135 if name == "NA" else 55, (remaining - 1) / (2 if paired else 1))
    require(limit >= 30, "insufficient remaining worker-wall seconds")
    return limit


def main(name, worker=False):
    folder = OUT / name
    if worker:
        require(
            __debug__ and LOCK.read_text() == str(os.getppid()) == os.environ["APEX_A1_EXT_OWNER"],
            "owner",
        )
        ledger = read(LEDGER)
        require(ledger[name] == read(folder / "claim.json") == specification(name, ledger), "claim")
        from threading_study.config import configure_accelerate
        from threadpoolctl import threadpool_limits

        native = configure_accelerate(1)
        with threadpool_limits(limits=1):
            from .trial import execute

            return execute(folder, ledger[name], native, IMAGE)
    OUT.mkdir(exist_ok=True)
    for tree in (ROOT, Path(sys.executable).parents[2]):
        require(
            preflight(tree, aggregate_limit=3 * 2**30)["free_bytes"]
            >= LIMITS["initial_free_bytes"],
            "disk",
        )
    require(psutil.virtual_memory().available >= 2**30, "memory")
    with LOCK.open("x") as f:
        f.write(str(os.getpid()))
    try:
        ledger = read(LEDGER) if LEDGER.exists() else {}
        timeout = budget(ledger, name)
        claim = specification(name, ledger)
        folder.mkdir()
        env = environment()
        env.update(
            APEX_CLOSURE_NATIVE_PHASE="load-only", TMPDIR=str(folder), DYLD_LIBRARY_PATH=str(IMAGE)
        )
        block_toolchain(env, folder)
        write(folder / "claim.json", claim)
        ledger[name] = claim
        write(LEDGER, ledger)
        r = supervise(
            [sys.executable, "-B", "-m", "experiments.cr_niq.run", name, "--worker"],
            folder=folder,
            cwd=ROOT,
            env=env,
            timeout=timeout,
            output_root=OUT,
            aggregate_limit=LIMITS["output_bytes"],
            minimum_free_bytes=LIMITS["minimum_free_bytes"],
        )
        raw = folder / "raw.json"
        ledger[name].update(
            wall_s=r["wall_s"],
            reason=r["reason"],
            exit=r["returncode"],
            raw=digest(raw) if raw.exists() else None,
        )
        write(LEDGER, ledger)
        print(name, r["wall_s"], r["reason"], r["returncode"], flush=True)
        require(
            r["reason"] == "worker_exit"
            and r["returncode"] in (0, 2)
            and read(folder / "reconciliation.json")["passed"]
            and not (folder / "toolchain-denied.jsonl").exists(),
            "inspect worker evidence",
        )
        return r["returncode"]
    finally:
        LOCK.unlink()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2:] == ["--worker"]))
