"""Bind the completed A1-JIT experiment without launching additional workers."""

import hashlib
import io
import shutil
import subprocess
import tarfile
from time import monotonic

from experiments.a1_ext.authority import DOC, ROOT, digest, git, verify, write
from experiments.a1_ext.jit_recovery import BASE, FIXTURES, MAX_BYTES, OUT, read

DESTINATION = DOC / "jit_recovery"
REVIEWED = "0de41d9d043db8428cb222f4d948afd14483f1e1"


def identity(data):
    return dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def seal(revision):
    command = ["git", "show", revision + ":docs/computation/a1_ext/source_manifest.json"]
    return subprocess.check_output(command, cwd=ROOT)


def export():
    start = monotonic()
    source = verify()
    assert source["revision"] == REVIEWED and source["scientific"] == 467
    assert not git(
        "diff",
        "--name-only",
        BASE,
        "--",
        "src",
        "scripts",
        "configs",
        "experiments/a1",
        "experiments/a1_pi",
        "docs/computation/a1_pi",
        "docs/computation/a1_ext/evidence",
        "docs/computation/a1_ext/final_readiness/verification",
    )
    o2 = OUT / "O2"
    acquisition = read(o2 / "result.json")
    recovered = read(OUT / "readback/result.json")
    software = read(OUT / "software/invocation.json")
    for stage in (acquisition, recovered, software):
        assert (
            stage["source"]["manifest_sha256"]
            == identity(seal(stage["source"]["revision"]))["sha256"]
        )
    assert software["source"]["manifest_sha256"] == source["manifest_sha256"]
    assert "43 passed" in (OUT / "software.worker.log").read_text()
    assert recovered["retained_numeric_source"] == acquisition["source"]
    assert recovered["optimizer_invocations"] == recovered["compilation_invocations"] == 0
    assert recovered["parity"]["passed"] and len(recovered["parity"]["pairs"]) == 18
    population = read(o2 / "complete_samples.json")
    assert len(population) == 36 and all(r["success"] for r in population)
    for name in FIXTURES:
        for variant in ("C", "C-JIT"):
            rows = [r for r in population if (r["snapshot"], r["variant"]) == (name, variant)]
            assert len(rows) == 6 and all(r["cost"]["event"]["success"] for r in rows)
    assert sum(r["partition"] == "first_invocation" for r in population) == 2
    supervisor = {
        name: read(OUT / (name + ".supervisor.json")) for name in ("O2", "readback", "software")
    }
    assert (
        supervisor["O2"]["returncode"] == 1
        and "KeyError: 'plan_id'" in (OUT / "O2.worker.log").read_text()
    )
    assert supervisor["readback"]["returncode"] == supervisor["software"]["returncode"] == 0
    assert all(v["reason"] == "worker_exit" for v in supervisor.values())
    assert not (OUT / "O1").exists()
    build = recovered["compiler_setup"]
    assert build["flags"] == ["-O2", "-fno-fast-math", "-ffp-contract=off"]
    assert build["compile_s"] + build["link_s"] <= 300
    generated = next((o2 / "jit_G2G10").glob("*.c"))
    library = next((o2 / "jit_G2G10").glob("*.dylib"))
    assert digest(generated) == recovered["generated_source_sha256"]
    assert digest(library) == recovered["library_sha256"]
    assert (o2 / "invocation.json").exists()
    raw_bytes = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    assert raw_bytes * 3 < MAX_BYTES and shutil.disk_usage(ROOT).free >= 2**30 + raw_bytes * 3
    worker_s = sum(row["wall_s"] for row in supervisor.values())
    assert worker_s < 900 and all(
        row["minimum_observed_free_disk_bytes"] >= 2**30 for row in supervisor.values()
    )

    files = {
        f"retained/{p.relative_to(OUT)}": p.read_bytes()
        for p in sorted(OUT.rglob("*"))
        if p.is_file() and not p.is_symlink()
    }
    for stage in (acquisition, recovered, software):
        rev = stage["source"]["revision"]
        files[f"bindings/{rev}.source_manifest.json"] = seal(rev)
    for path in (
        DOC / "pi_manifest.json",
        DESTINATION / "pi_authorization.template.json",
        DESTINATION / "pi_authorization_with_jit.template.json",
        DOC / "JIT_RECOVERY_PLAN.md",
    ):
        files[f"bindings/{path.relative_to(DOC)}"] = path.read_bytes()
    archive = DESTINATION / "retained_jit_recovery.tar.gz"
    with tarfile.open(archive, "x:gz") as stream:
        for name, data in sorted(files.items()):
            member = tarfile.TarInfo(name)
            member.size = len(data)
            stream.addfile(member, io.BytesIO(data))
    inventory = {name: identity(data) for name, data in sorted(files.items())}
    with tarfile.open(archive) as stream:
        assert sorted(stream.getnames()) == sorted(inventory)
        for member in stream.getmembers():
            assert (
                member.isfile()
                and identity(stream.extractfile(member).read()) == inventory[member.name]
            )
    write(
        DESTINATION / "evidence_manifest.json",
        dict(archive=dict(file=archive.name, **identity(archive.read_bytes())), files=inventory),
    )
    elapsed = monotonic() - start
    assert raw_bytes + 2 * archive.stat().st_size < MAX_BYTES
    assert shutil.disk_usage(ROOT).free >= 2**30
    write(
        DESTINATION / "resources.json",
        dict(
            previous_ledgers_unchanged=True,
            allowed_local_worker_wall_s=900,
            local_worker_wall_s=worker_s,
            per_worker={
                name: dict(
                    wall_s=row["wall_s"],
                    minimum_free_bytes=row["minimum_observed_free_disk_bytes"],
                    returncode=row["returncode"],
                )
                for name, row in supervisor.items()
            },
            compiled_attempts=1,
            compiler_watchdog_s=300,
            compile_s=build["compile_s"],
            link_s=build["link_s"],
            raw_bytes=raw_bytes,
            archive_bytes=archive.stat().st_size,
            artifact_limit_bytes=MAX_BYTES,
            packaging_verification_wall_s=elapsed,
            closing_free_bytes=shutil.disk_usage(ROOT).free,
        ),
    )


if __name__ == "__main__":
    export()
