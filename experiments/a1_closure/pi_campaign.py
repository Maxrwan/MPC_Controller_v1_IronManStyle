"""Pi v2. Sequential independent branches, one persistent solver, one guarded worker per step."""

import os
import shutil
import sys
import time
from pathlib import Path

import psutil

from experiments.a1_ext.authority import ROOT, digest, write
from experiments.a1_pi.support import environment

from .prepi_contract import SHARED_FLAGS, require, worker_env
from .prepi_guard import GiB, Health, pi_health, supervise
from .prepi_target import CODE, host
from .qualification import configured_controller, load_checks, read

OUT = ROOT / "observations"
HOME = Path.home() / ".local/share/apex-pi5"
ART = HOME / "shared-v2"
SEAL = HOME / "shared-v2.sha256"
LABELS = {"a": "A-JIT", "preview": "ASAP Preview"}
LIMIT = {
    "install": 5520,
    "parity": 180,
    "profile": 300,
    "lap": 600,
    "idle": 150,
    "departmental": 150,
}


def source():
    manifest = read(ROOT / "package.json")
    for file, sha in manifest["files"].items():
        require(digest(ROOT / file) == sha, "package changed: " + file)
    return dict(revision=manifest["revision"], manifest=digest(ROOT / "package.json"))


def matches(spec):
    found = []
    for process in psutil.process_iter(["name"]):
        try:
            if (
                process.info["name"] == spec["process_name"]
                and spec["argv_token"] in process.cmdline()
            ):
                found.append(
                    dict(
                        pid=process.pid,
                        started_at=process.create_time(),
                        name=process.name(),
                        label=spec["label"],
                    )
                )
        except psutil.NoSuchProcess:
            pass
    require(len(found) == 1, "department workload absent or ambiguous: " + spec["label"])
    return found[0]


def condition(stage, required):
    approved = [matches(s) for s in required] if stage == "departmental" else []
    if stage == "departmental":
        require(approved, "no departmental signatures supplied by Primary")
    permitted = {x["pid"] for x in approved}
    require(len(permitted) == len(approved), "workload signatures resolve to duplicate PIDs")
    own = {os.getpid(), *[p.pid for p in psutil.Process().parents()]}
    for p in psutil.process_iter(["name"]):
        if p.pid in permitted | own:
            continue
        name = (p.info["name"] or "").lower()
        if any(word in name for word in ("python", "ipopt", "pytest", "benchmark", "streamlit")):
            raise RuntimeError(f"conflicting workload {name} PID {p.pid}")
    return approved


def validate_cache():
    require(SEAL.is_file() and ART.is_dir(), "partial installation, preserve for Primary")
    seal = SEAL.read_text().strip()
    require(digest(ART / "artifact.json") == seal, "manifest digest mismatch")
    identity = read(ART / "artifact.json")
    require(
        identity["toolchain"]["flags"] == SHARED_FLAGS
        and identity["generated_c_comparison"]["sha256"] == CODE["shared"],
        "incompatible graph or flags",
    )
    return seal


def worker(folder):
    from threadpoolctl import threadpool_limits

    from .pi_lap import run
    from .pi_profile import calibrate, profile
    from .target_replay import replay

    host()
    claim = read(folder / "claim.json")
    stage, slug = claim["step"], claim["slug"]
    require(
        folder == OUT / (stage + "-" + slug)
        and claim["source"] == source()
        and claim["owner"] == os.getppid() == int(os.environ["APEX_A1_EXT_OWNER"]),
        "worker lease or identity",
    )
    with threadpool_limits(limits=1):
        write(folder / "environment.json", environment())
        if stage == "install":
            from .prepi_build import install

            c, _, _ = configured_controller("shared")
            seal = install(
                c.problem, ART, SHARED_FLAGS, CODE["shared"], claim["source"], verify_source=source
            )
            write(folder / "built.json", dict(seal=seal))
            return
        method = LABELS[slug]
        seal = validate_cache()
        require(seal == claim["seal"], "cache changed")
        if stage == "parity":
            c, track, _ = configured_controller("shared")
            load_checks(c, track, ART, folder, seal, "shared", preview=slug == "preview")
        elif stage == "profile":
            rows = profile(method, ART, seal, folder)
            write(folder / "settings.json", calibrate(method, rows))
        else:
            settings = read(OUT / ("profile-" + slug) / "settings.json")
            if stage == "lap":
                run(method, ART, seal, folder, settings)
            else:
                fixture = read(OUT / ("lap-" + slug) / "trace.json")
                state = replay(
                    method, fixture, ART, seal, folder, 12.0, GiB, claim["workload"], settings
                )
                report = read(folder / "replay.json")
                require(
                    state == "window_completed" and len(report["handoffs"]) >= 3,
                    "censored window or unsustained activation",
                )
        require(not (folder / "toolchain-denied.jsonl").exists(), "compiler invocation blocked")


def workload_sample(items):
    values = {}
    for item in items:
        proc = psutil.Process(item["pid"])
        require(
            proc.create_time() == item["started_at"] and proc.name() == item["name"],
            "workload identity lost",
        )
        values[item["label"]] = sum(proc.cpu_times()[:2])
    return values


def dispatch(step, slug, identity, signatures, flags):
    leaf = OUT / (step + "-" + slug)
    receipt = leaf / "outcome.json"
    if receipt.exists():
        r = read(receipt)
        require(
            r["source"] == identity
            and all(digest(leaf / name) == sha for name, sha in r["hashes"].items()),
            "resume identity mismatch",
        )
        if step != "install":
            require(
                read(leaf / "claim.json")["seal"] == validate_cache(),
                "changed installation on resume",
            )
        print("Recorded", leaf.name, r["status"], flush=True)
        return r["status"] == "completed"
    if leaf.exists():
        raise RuntimeError("unresolved worker " + leaf.name + " retained, no automatic retry")
    print("Starting", leaf.name, flush=True)
    workload = condition(step, signatures)
    if workload:
        reference = OUT / "departmental-processes.json"
        if reference.exists():
            require(
                read(reference) == workload, "departmental process identity changed between windows"
            )
        else:
            write(reference, workload)
    cpu = workload_sample(workload)
    installing = step == "install"
    leaf.mkdir()
    write(
        leaf / "claim.json",
        dict(
            step=step,
            slug=slug,
            source=identity,
            owner=os.getpid(),
            workload=workload,
            seal=None if installing else validate_cache(),
        ),
    )
    env = worker_env(leaf, "installation" if installing else "load-only")
    if not installing:
        env["LD_LIBRARY_PATH"] = str(ART) + (
            ":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else ""
        )

    def progress(r):
        workload_sample(workload)
        print(f"  {leaf.name} {r['wall_s']:.0f}s  {r['temperature_c']:.1f} C", flush=True)

    r = supervise(
        [sys.executable, "-B", "-m", "experiments.a1_closure.pi_campaign", str(leaf)],
        leaf,
        env=env,
        cwd=ROOT,
        wall=LIMIT[step],
        platform="linux",
        output_root=OUT,
        compiler_clock=ART / "compiler_start.txt" if installing else None,
        initial_pi_flags=flags,
        on_sample=progress,
    )
    if installing and ART.exists():
        for p in ART.iterdir():
            if p.suffix in (".log", ".json", ".claim", ".txt"):
                shutil.copy2(p, leaf / p.name)
    require(r["reason"] == "worker_exit", f"campaign stop {r['reason']} in {leaf.name}")
    after = workload_sample(workload)
    write(leaf / "condition.json", dict(before=cpu, after=after))
    ok = r["returncode"] == 0 and all(after[k] > cpu[k] for k in cpu)
    status = "completed" if ok else "stopped"
    write(
        receipt,
        dict(
            source=identity,
            status=status,
            hashes={p.name: digest(p) for p in leaf.iterdir() if p.is_file()},
        ),
    )
    if ok and installing:
        seal = read(leaf / "built.json")["seal"]
        require(digest(ART / "artifact.json") == seal, "post-install digest mismatch")
        with SEAL.open("x") as f:
            f.write(seal)
    print(leaf.name, status, flush=True)
    return ok


def stages(call, loaded):
    eligible = list(LABELS)
    outcomes = {}
    for step in ("parity", "profile", "lap", "idle", "departmental"):
        if step == "departmental" and not loaded:
            outcomes["departmental"] = "unverified workload, omitted"
            break
        for slug in eligible.copy():
            good = call(step, slug)
            outcomes[step + "-" + slug] = good
            if not good and step in ("parity", "profile", "lap"):
                eligible.remove(slug)
    return outcomes


def main():
    host()
    ident = source()
    import fcntl

    HOME.mkdir(parents=True, exist_ok=True)
    lock = (HOME / "campaign.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for path in (OUT, HOME):
        require(shutil.disk_usage(path).free >= 8 * GiB, "8 GiB free required")
    health = pi_health()
    require(
        psutil.virtual_memory().available >= GiB
        and health["core_frequency_khz"]
        and not Health("linux").stop(health, time.monotonic()),
        "hardware preflight",
    )
    write(OUT / "host.json", dict(identity=ident, health=health, env=environment()))
    specs = read(ROOT / "package.json")["workloads"]
    if not specs and (HOME / "approved-workloads.json").is_file():
        specs = read(HOME / "approved-workloads.json")
    if specs:
        require(
            isinstance(specs, list)
            and all(
                all(
                    isinstance(item[k], str) and item[k]
                    for k in ("label", "process_name", "argv_token")
                )
                for item in specs
            ),
            "invalid approved workloads",
        )
        require(len(set(item["label"] for item in specs)) == len(specs), "duplicate workload")
        write(OUT / "workload_identity.json", dict(labels=[i["label"] for i in specs]))

    def call(step, slug):
        if step == "departmental" and not (OUT / "departmental.ready").exists():
            (OUT / "departmental.ready").touch()
            print("Waiting up to 120 seconds for approved departmental services", flush=True)
            for _ in range(60):
                try:
                    condition(step, specs)
                    break
                except ValueError:
                    time.sleep(2)
        return dispatch(step, slug, ident, specs, health["throttled_flags"])

    if not ART.exists() and not SEAL.exists():
        require(
            "--load-only" not in sys.argv and shutil.which("cc"),
            "no compatible installation or compiler",
        )
        require(call("install", "shared"), "installation failed")
    else:
        print("Load-only reuse of shared installation", flush=True)
    seal = validate_cache()
    installed = OUT / "installation.json"
    if installed.exists():
        require(read(installed)["seal"] == seal, "resume requires original installation")
    else:
        write(installed, dict(seal=seal, manifest=read(ART / "artifact.json")))
    results = stages(call, specs)
    write(OUT / "coverage.json", results)
    print(results, flush=True)
    return int(not all(v is True for v in results.values()))


if __name__ == "__main__":
    if len(sys.argv) == 2 and not sys.argv[1].startswith("--"):
        worker(Path(sys.argv[1]))
    else:
        sys.exit(main())
