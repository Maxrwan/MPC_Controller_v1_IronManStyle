"""Verify the reviewed candidate and package existing final-readiness observations."""

import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
from time import monotonic

from experiments.a1_ext.authority import (
    DOC,
    OUTPUT,
    ROOT,
    check_budget,
    digest,
    git,
    load_ledger,
    plan,
    save_ledger,
    verify,
    write,
)

REVIEWED = "83e7c0ce86877416d39e862fe196c07353451f8c"
CODE = "d0f3a7ff68fd5a6013a12485c653032eaf6e497b"
ORIGINAL = "ffe3174e2e1f9c663c116d78b44ab7876b0d630d"
JIT = "c5fc7dadb3cb3abf990a971c262a91d9a01d7cec"
READINESS = DOC / "final_readiness"
FLOOR = 2**30


def read(path):
    return json.loads(path.read_bytes())


def identity(data):
    return dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data))


def blob(revision, path):
    return subprocess.check_output(
        ["git", "show", f"{revision}:{path.relative_to(ROOT)}"], cwd=ROOT
    )


def check_archive(archive, expected):
    with tarfile.open(archive) as stream:
        members = stream.getmembers()
        assert len(members) == len(expected)
        assert {m.name for m in members} == set(expected)
        for member in members:
            assert member.isfile()
            with stream.extractfile(member) as data:
                assert identity(data.read()) == expected[member.name], member.name


def verify_retained():
    source = verify()
    assert source["revision"] == REVIEWED and source["ext"] == 24
    paths = [
        "src",
        "scripts",
        "configs",
        "experiments/a1",
        "experiments/a1_pi",
        "docs/computation/a1_pi",
        "docs/computation/a1_ext/evidence",
    ]
    assert not git("diff", "--name-only", ORIGINAL, "--", *paths)
    assert not git("diff", "--name-only", CODE, "--", "experiments", "tests", "tools")
    for name in (
        "source_manifest.json",
        "pi_manifest.json",
        "final_readiness/authorization.template.json",
    ):
        path = DOC / name
        assert path.read_bytes() == blob(REVIEWED, path)

    test_folder = OUTPUT / "final_software05"
    receipt = read(test_folder / "test_result.json")
    log = OUTPUT / "final_software05.worker.log"
    assert digest(log) == "5651d2f879095944e367953468e52851c637baa7bd23242ad0791ce92fe120d1"
    assert digest(test_folder / "test_result.json") == (
        "ac0b3542f872004af755ff4faca62ca1d6dbcc416a13f30b4e5d11a4096acc9f"
    )
    assert re.search(r"\b40 passed\b", log.read_text())
    assert (
        receipt["exit_code"] == 0
        and receipt["source"]["manifest_sha256"] == source["manifest_sha256"]
    )
    assert receipt["observed_threads"] == receipt["native"]["blas_threading_mode"] == 1
    assert {s for s in receipt["selection"] if not s.startswith("-")} == {
        "tests/unit/test_a1_final.py",
        "tests/unit/test_a1_ext.py",
    }
    assert read(test_folder / "invocation.json")["preflight"]["passed"]
    test_exit = read(OUTPUT / "final_software05.supervisor.json")
    assert test_exit["reason"] == "worker_exit" and test_exit["returncode"] == 0
    assert test_exit["minimum_observed_free_disk_bytes"] >= FLOOR

    work = read(DOC / "work_record.json")
    original_review = READINESS / "independent_original/receipt.json"
    old_evidence = DOC / "evidence/manifest.json"
    old = read(old_evidence)
    assert read(original_review)["disposition"] == "PASS"
    assert read(original_review)["reviewed_candidate"] == ORIGINAL
    assert work["counts"] == dict(cases=12, backend=84, admitted=84, handoffs=60)
    assert digest(old_evidence) == work["evidence_manifest_sha256"]
    old_archive = old_evidence.parent / old["archive"]["file"]
    assert identity(old_archive.read_bytes()) == {k: old["archive"][k] for k in ("sha256", "bytes")}
    check_archive(old_archive, {f"computational_a1_ext/{p}": v for p, v in old["files"].items()})

    pi_path = DOC / "pi_manifest.json"
    pi = read(pi_path)
    authorization = read(READINESS / "authorization.template.json")
    assert pi["configurations"] == authorization["configurations"] == ["A", "B", "C"]
    assert pi["implementation_revision"] == CODE
    assert pi["source_manifest_sha256"] == source["manifest_sha256"]
    assert authorization["status"] == "PREPARED_NOT_AUTHORIZED"
    assert authorization["manifest_sha256"] == digest(pi_path)
    assert pi["proposed_future_resource_limits"] == authorization["resource_limits"]
    assert authorization["resource_limits"]["dispatch_free_bytes"] == 8 * 2**30
    jit_folder = OUTPUT / "final_jit01"
    parity = read(jit_folder / "parity.json")
    compiler = list((jit_folder / "compilation").glob("compiler-*.json"))
    assert len(compiler) == 1
    compiled = read(compiler[0])
    assert parity["source"]["revision"] == JIT and parity["rows"] == [] and parity["unavailable"]
    assert not parity["viable"] and not pi["optional_jit"]["selected"]
    assert compiled["reason"] == "compiler_timeout" and compiled["returncode"] == -9
    assert 35 <= compiled["wall_s"] < 36
    assert (
        parity["source"]["manifest_sha256"]
        == identity(blob(JIT, DOC / "source_manifest.json"))["sha256"]
    )
    return dict(
        source=source,
        retained_screen=work["counts"],
        original_review=dict(revision=ORIGINAL, disposition="PASS", sha256=digest(original_review)),
        extension_review=dict(
            revision=REVIEWED, disposition="PASS", findings_resolved=["R1", "R2"]
        ),
        original_member_count=len(old["files"]),
        original_archive=old["archive"],
        original_archive_manifest_sha256=digest(old_evidence),
        reused_checks=dict(
            count=40,
            receipt=receipt,
            log_sha256=digest(log),
            receipt_sha256=digest(test_folder / "test_result.json"),
        ),
        pi_manifest_sha256=digest(pi_path),
        pi_authorization_template_sha256=digest(READINESS / "authorization.template.json"),
        optional_jit=dict(
            status="DEFERRED_COMPILATION_TIMEOUT",
            revision=JIT,
            compiler_wall_s=compiled["wall_s"],
            optimizer_invocations=0,
            numerical_parity="UNAVAILABLE",
        ),
    )


def package(folder, ledger_after):
    files = {}
    for path in sorted(OUTPUT.glob("final_*")):
        for member in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if member.is_file():
                files[f"retained/{member.relative_to(OUTPUT)}"] = member.read_bytes()
    files["retained/ledger_before_verification.json"] = (OUTPUT / "ledger.json").read_bytes()
    files["retained/ledger_append_entries.json"] = (
        json.dumps(ledger_after, indent=2) + "\n"
    ).encode()
    for name, revision in (("jit_trial", JIT), ("reviewed_launcher", REVIEWED)):
        files[f"bindings/{name}_source_manifest.json"] = blob(
            revision, DOC / "source_manifest.json"
        )
    paths = [
        DOC / "pi_manifest.json",
        READINESS / "authorization.template.json",
        READINESS / "discrepancy.json",
        READINESS / "independent_original/receipt.json",
    ]
    paths += sorted((READINESS / "independent_extension").glob("*"))
    for path in paths:
        if path.is_file():
            files[f"bindings/{path.relative_to(DOC)}"] = path.read_bytes()
    archive = folder / "retained_final_readiness.tar.gz"
    with tarfile.open(archive, "x:gz") as stream:
        for name, data in sorted(files.items()):
            member = tarfile.TarInfo(name)
            member.size = len(data)
            stream.addfile(member, io.BytesIO(data))
    expected = {name: identity(data) for name, data in sorted(files.items())}
    check_archive(archive, expected)
    return dict(archive=dict(file=archive.name, **identity(archive.read_bytes())), files=expected)


def main():
    start = monotonic()
    folder = READINESS / "verification"
    assert not folder.exists(), folder
    free_start = shutil.disk_usage(ROOT).free
    assert free_start >= FLOOR + 16 * 2**20
    ledger = load_ledger()
    audits = [
        dict(identity="independent_extension_initial_audit", wall_s=0.564322541),
        dict(identity="independent_extension_corrected_audit", wall_s=0.15071662503760308),
    ]
    assert not set(r["identity"] for r in audits) & set(r["identity"] for r in ledger["noncase"])
    ledger["noncase"].extend(audits)
    check_budget(ledger, shared_reserve=20.0)
    result = verify_retained()
    folder.mkdir()
    manifest = package(folder, audits)
    write(folder / "evidence_manifest.json", manifest)
    write(folder / "verification_inputs.json", result)
    elapsed = monotonic() - start
    assert elapsed < 20
    ledger["noncase"].append(
        dict(identity="final_retained_verification_and_export", wall_s=elapsed)
    )
    save_ledger(ledger)
    resources = plan()["resources"]
    accounting = ledger["current"]
    assert accounting["shared_s"] - 113.22295741795097 <= 90
    assert accounting["raw_bytes"] - 23946746 <= 32 * 2**20
    write(folder / "closing_ledger.json", ledger)
    result.update(
        status="VERIFIED_AWAITING_ACCEPTANCE",
        scope="A1-EXT retained screening and selected A/B/C computational benchmark readiness",
        tested_source_revision=CODE,
        verification_inputs_sha256=digest(folder / "verification_inputs.json"),
        evidence_manifest_sha256=digest(folder / "evidence_manifest.json"),
        final_archive=manifest["archive"],
        final_archive_members=len(manifest["files"]),
        closing_ledger_sha256=digest(folder / "closing_ledger.json"),
        storage=dict(
            free_before_bytes=free_start,
            free_after_bytes=shutil.disk_usage(ROOT).free,
            floor_bytes=FLOOR,
        ),
        resource_accounting=accounting,
        inherited_shared_s=resources["inherited_shared_used_s"] + accounting["shared_s"],
        inherited_total_s=resources["inherited_total_used_s"] + accounting["total_s"],
        verification_wall_s=elapsed,
        additional_tests=0,
        additional_optimizer_calls=0,
        pi_executed=False,
        operational_adoption=False,
    )
    assert result["storage"]["free_after_bytes"] >= FLOOR
    write(folder / "verification_record.json", result)
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "status",
                    "original_member_count",
                    "final_archive",
                    "final_archive_members",
                    "storage",
                    "resource_accounting",
                    "verification_wall_s",
                )
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
