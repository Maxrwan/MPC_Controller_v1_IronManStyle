"""Construct the compact offline Git checkout and transfer archive from one exact revision."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tarfile
from pathlib import Path

PACKAGE = "APEX_PI5_COMPARATIVE_QUALIFICATION"
BRANCH = "codex/asap-root-cause-recovery"
BASE = "8cc34362f6cefe1fc0a1739ce1eaee11270a87aa"
ACCEPTED = "dccb5f69e99396fb8774e51cfa798b71a710aefd"
TAGS = {
    "physics-refinement-v2": "6cda06648c240cd869eb7c0a7c09501713c75110",
    "performance-synthetic-v1": "76d9eaa65af02efb0263916adc75d5247a0e778f",
}
DOC = Path("docs/computation/architecture_closure/prepi_assignment2")
ENV = {
    **os.environ,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_NO_LAZY_FETCH": "1",
    "GIT_OPTIONAL_LOCKS": "0",
}


def git(directory, *args, **kwargs):
    return subprocess.check_output(["git", "-C", directory, *args], env=ENV, **kwargs)


def resolve(directory, ref):
    return git(directory, "rev-parse", ref).decode().strip()


def tree(directory, ref):
    for entry in git(directory, "ls-tree", "-rtz", ref).split(b"\0"):
        if entry:
            spec, name = entry.decode().split("\t", 1)
            mode, kind, oid = spec.split()
            yield name, mode, kind, oid


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def selected_files(source, revision):
    freeze = "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
    bindings = {
        freeze: "execution_source_sha256",
        "docs/computation/a1_ext/source_manifest.json": "files",
        "docs/computation/a1_pi/source_manifest.json": "files",
        "docs/computation/a1/campaign_20261208/readiness/receipt.json": "execution_source_sha256",
    }
    paths = {
        *bindings,
        ".gitignore",
        "AGENTS.md",
        "pyproject.toml",
        "docs/computation/a1_pi/fixtures/snapshots.json",
        "docs/computation/a1_pi/fixtures/manifest.json",
        "docs/computation/a1_pi/requirements.lock",
        "docs/computation/architecture_closure/RESERVE_PROFILE.json",
    }
    for name, field in bindings.items():
        paths.update(json.loads(git(source, "show", f"{revision}:{name}"))[field])
    prefixes = (
        "src/apex/",
        "configs/planning/synthetic_grand_prix_v1/",
        "configs/planning/task007b/gamma_2p000/",
        "configs/vehicles/",
        "experiments/a1/",
        "experiments/a1_closure/",
        "experiments/a1_ct/",
        "experiments/a1_ext/",
        "experiments/a1_pi/",
        "scripts/",
        "tests/unit/test_a1_closure_prepi",
        "docs/computation/architecture_closure/prepi_assignment1/",
        str(DOC) + "/",
    )
    current = {}
    for name, mode, kind, oid in tree(source, revision):
        if kind == "blob" and (name in paths or name.startswith(prefixes)):
            if name.endswith((".zip", ".tar.gz", ".so", ".dylib", ".casadi", ".pyc", ".o")):
                continue
            if mode not in ("100644", "100755") or set(name).intersection("*?[]\\\n"):
                raise ValueError(f"unsupported member {name}")
            current[name] = oid
    if paths - current.keys():
        raise ValueError(f"required files absent: {paths - current.keys()}")
    return current


def sparse_checkout(source, repo, revision, files):
    commits = set(
        git(source, "rev-list", "--ancestry-path", f"{BASE}..{revision}").decode().split()
    )
    shallow = {BASE}
    for tag, expected in TAGS.items():
        if resolve(source, tag) != expected:
            raise ValueError(f"protected tag changed: {tag}")
        shallow.add(resolve(source, f"{tag}^{{commit}}"))
    assert revision in commits and not commits & shallow
    objects = {*TAGS.values(), *shallow, *commits, *files.values()}
    for commit in commits | shallow:
        objects.add(resolve(source, f"{commit}^{{tree}}"))
        objects.update(oid for _, _, kind, oid in tree(source, commit) if kind == "tree")
    repo.mkdir()
    git(repo, "init", "-q", "--template=", "--initial-branch=" + BRANCH)
    pack = git(
        source,
        "pack-objects",
        "--stdout",
        "--window=0",
        "--no-reuse-delta",
        "--no-reuse-object",
        input=("".join(oid + "\n" for oid in sorted(objects))).encode(),
    )
    git(repo, "index-pack", "--stdin", "--promisor", input=pack)
    (repo / ".git/shallow").write_text("".join(oid + "\n" for oid in sorted(shallow)))
    git(repo, "update-ref", "refs/heads/" + BRANCH, revision)
    for tag, oid in TAGS.items():
        git(repo, "update-ref", "refs/tags/" + tag, oid)
    for key, value in {
        "core.sparseCheckout": "true",
        "core.sparseCheckoutCone": "false",
        "core.autocrlf": "false",
        "core.repositoryformatversion": "1",
        "extensions.partialClone": "handoff-offline",
    }.items():
        git(repo, "config", key, value)
    info = repo / ".git/info"
    info.mkdir()
    (info / "sparse-checkout").write_text("".join("/" + name + "\n" for name in sorted(files)))
    git(repo, "read-tree", "-mu", "HEAD")
    materialized = {
        str(path.relative_to(repo))
        for path in repo.rglob("*")
        if path.is_file() and not path.is_relative_to(repo / ".git")
    }
    assert materialized == files.keys()
    assert not git(repo, "remote") and not git(repo, "status", "--porcelain")
    git(repo, "merge-base", "--is-ancestor", ACCEPTED, revision)
    git(repo, "fsck", "--full", "--no-reflogs")


def build(source, revision, destination):
    assert resolve(source, "HEAD") == revision
    assert not git(source, "status", "--porcelain")
    stage = destination / PACKAGE
    stage.mkdir()
    repo = stage / "repository"
    files = selected_files(source, revision)
    sparse_checkout(source, repo, revision, files)
    for name in ("launch.sh", "README.md", "VERIFY_PACKAGE.py"):
        shutil.copy2(repo / DOC / "distribution" / name, stage / name)
    plan_path = repo / DOC / "TARGET_PLAN.json"
    plan = json.loads(plan_path.read_text())
    plan_sha = digest(plan_path)
    request = {
        "schema": "apex.prepi.target.authorization/1",
        "status": "REQUESTED_NOT_AUTHORIZED",
        "source_revision": revision,
        "plan_sha256": plan_sha,
        "campaign": plan["campaign"],
        "installation_mode": "temporary",
        "reuse_campaign": None,
        "departmental_workloads": [],
    }
    write(stage / "AUTHORIZATION_REQUEST.json", request)
    write(
        stage / "RELEASE.json",
        {
            "status": "VERIFIED_PACKAGE_AWAITING_PRIMARY_AUTHORIZATION",
            "source_revision": revision,
            "source_branch": BRANCH,
            "assignment1_delivery": ACCEPTED,
            "plan_sha256": plan_sha,
            "campaign": plan["campaign"],
            "locally_eligible": plan["locally_eligible"],
            "workload_signatures": "pending confirmed process_name and argv_token",
            "tracked_checkout_files": len(files),
        },
    )
    manifest = stage / "SHA256SUMS"
    with manifest.open("x") as stream:
        for path in sorted(stage.rglob("*")):
            if path.is_file() and path != manifest:
                stream.write(f"{digest(path)}  {path.relative_to(stage)}\n")
    archive = destination / (PACKAGE + ".tar.gz")
    with (
        archive.open("xb") as stream,
        tarfile.open(fileobj=stream, mode="w:gz", compresslevel=5) as tar,
    ):
        tar.add(stage, arcname=PACKAGE)
    checksum = digest(archive)
    (destination / (archive.name + ".sha256")).write_text(f"{checksum}  {archive.name}\n")
    print(f"{archive}: {checksum}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("revision")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    build(args.source.resolve(), args.revision, args.destination.resolve())


if __name__ == "__main__":
    main()
