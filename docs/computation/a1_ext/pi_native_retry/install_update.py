"""Verify and install a pinned Pi retry bundle beside the original offline handoff."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

PACKAGE = Path(__file__).resolve().parent
BRANCH = "codex/lightweight-handoff-prediction"
BASE = "c4976f8b94eb28d651d95522d8dc8afdb42a6097"
TAGS = {
    "physics-refinement-v2": "6cda06648c240cd869eb7c0a7c09501713c75110",
    "performance-synthetic-v1": "76d9eaa65af02efb0263916adc75d5247a0e778f",
}
ENV = dict(
    os.environ,
    GIT_CONFIG_NOSYSTEM="1",
    GIT_CONFIG_GLOBAL=os.devnull,
    GIT_NO_LAZY_FETCH="1",
    GIT_OPTIONAL_LOCKS="0",
)


def need(condition, check_id, expected, actual):
    if not condition:
        raise ValueError(
            json.dumps(
                dict(
                    id=check_id,
                    module="Pi offline update installer",
                    phase="verification",
                    expected=expected,
                    actual=actual,
                    operation="install exact offline Git update",
                )
            )
        )


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], env=ENV, text=True).strip()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def package_identity():
    verified = set()
    for line in (PACKAGE / "SHA256SUMS").read_text().splitlines():
        expected, name = line.split("  ", 1)
        path = PurePosixPath(name)
        local = PACKAGE / path
        valid = not path.is_absolute() and ".." not in path.parts and local.resolve() == local
        need(valid and local.is_file(), "PI-UPDATE-FILE-01", "packaged plain file", name)
        actual = sha(local)
        need(expected == actual, "PI-UPDATE-HASH-01", expected, dict(file=name, sha256=actual))
        verified.add(name)
    need(
        {"release.json", "retry.bundle", "AUTHORIZATION_REQUEST.json", "install_update.py"}
        <= verified,
        "PI-UPDATE-MANIFEST-01",
        "verified identity, authorization and update bundle",
        sorted(verified),
    )
    release = json.loads((PACKAGE / "release.json").read_bytes())
    request = json.loads((PACKAGE / "AUTHORIZATION_REQUEST.json").read_bytes())
    need(
        release["accepted_base"] == BASE
        and request["source_revision"] == release["revision"]
        and request["manifest_sha256"] == release["manifest_sha256"]
        and request["status"] == "PREPARED_NOT_AUTHORIZED",
        "PI-UPDATE-PIN-01",
        "inactive authorization matching accepted and update identities",
        dict(release=release, request=request),
    )
    return release


def install(original, destination, release, python):
    actual = git(original, "rev-parse", "HEAD")
    need(actual == BASE, "PI-UPDATE-BASE-01", BASE, actual)
    # The original portable delivery contains only local, credential-free Git packs.
    pack = original / ".git/objects/pack"
    sparse = original / ".git/info/sparse-checkout"
    need(
        pack.is_dir()
        and sparse.is_file()
        and (original / ".git/shallow").is_file()
        and not git(original, "remote")
        and not (original / ".git/objects/info/alternates").exists(),
        "PI-UPDATE-BASE-02",
        "original standalone sparse checkout with local object packs",
        str(original),
    )
    for tag, reference in TAGS.items():
        observed = git(original, "rev-parse", tag)
        need(reference == observed, "PI-UPDATE-TAG-01", reference, dict(tag=tag, observed=observed))
    need(
        not destination.exists()
        and not destination.is_relative_to(original.parent)
        and not destination.is_relative_to(PACKAGE),
        "PI-UPDATE-DEST-01",
        "new directory outside the original and update packages",
        str(destination),
    )
    expected_index = {
        row[2:] for row in git(original, "ls-files", "-v").splitlines() if row.startswith("H ")
    }
    destination.mkdir(parents=True, exist_ok=False)
    git(destination, "init", "--quiet", "--template=", "--initial-branch=" + BRANCH)
    shutil.copytree(pack, destination / ".git/objects/pack", dirs_exist_ok=True)
    shutil.copy2(original / ".git/shallow", destination / ".git/shallow")
    git(destination, "config", "core.repositoryformatversion", "1")
    git(destination, "config", "extensions.partialClone", "handoff-offline")
    git(destination, "config", "core.sparseCheckout", "true")
    git(destination, "config", "core.sparseCheckoutCone", "false")
    git(destination, "config", "core.autocrlf", "false")
    git(destination, "config", "core.logAllRefUpdates", "false")
    git(destination, "update-ref", "refs/heads/" + BRANCH, BASE)
    for tag, reference in TAGS.items():
        git(destination, "update-ref", "refs/tags/" + tag, reference)

    bundle = str(PACKAGE / "retry.bundle")
    git(destination, "bundle", "verify", bundle)
    refs = git(destination, "bundle", "unbundle", bundle).splitlines()
    revision = release["revision"]
    need(
        refs == [revision + " refs/heads/" + BRANCH],
        "PI-UPDATE-BUNDLE-01",
        revision + " refs/heads/" + BRANCH,
        refs,
    )
    changed = git(destination, "diff", "--name-only", BASE, revision).splitlines()
    need(
        changed == release["changed_paths"], "PI-UPDATE-DELTA-01", release["changed_paths"], changed
    )
    selections = expected_index | set(changed)
    info = destination / ".git/info"
    info.mkdir(exist_ok=True)
    (info / "sparse-checkout").write_text("".join("/" + name + "\n" for name in sorted(selections)))
    git(destination, "update-ref", "refs/heads/" + BRANCH, revision, BASE)
    git(destination, "read-tree", "-mu", "HEAD")
    git(destination, "fsck", "--full", "--no-reflogs")
    actual_manifest = sha(destination / release["manifest_path"])
    need(
        actual_manifest == release["manifest_sha256"],
        "PI-UPDATE-SOURCE-01",
        release["manifest_sha256"],
        actual_manifest,
    )
    launch = destination / "tools/a1_pi_native_jit_retry.sh"
    subprocess.run(
        [str(launch), "--verify-source"],
        check=True,
        cwd=destination,
        env={**ENV, "APEX_PYTHON": str(python)},
    )
    print(f"Installed and verified {revision} under {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--original-repository", type=Path)
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--python", type=Path, default=Path(sys.executable))
    args = parser.parse_args()
    release = package_identity()
    if args.verify_only:
        print(f"Package checksums and inactive request verified for {release['revision']}")
        return
    if args.original_repository is None or args.destination is None:
        parser.error("--original-repository and --destination are required to install")
    install(
        args.original_repository.resolve(),
        args.destination.resolve(),
        release,
        args.python.absolute(),
    )


if __name__ == "__main__":
    main()
