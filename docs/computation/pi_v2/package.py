"""Build a portable, source-pinned transfer from a clean reviewed revision."""

import hashlib
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def package(destination):
    assert not git("status", "--porcelain")
    frozen = "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json"
    bindings = json.loads((ROOT / frozen).read_text())["execution_source_sha256"]
    assert len(bindings) == 467 and all(
        sha(ROOT / name) == value for name, value in bindings.items()
    )
    tags = {
        "physics-refinement-v2": "6cda06648c240cd869eb7c0a7c09501713c75110",
        "performance-synthetic-v1": "76d9eaa65af02efb0263916adc75d5247a0e778f",
    }
    assert all(git("rev-parse", k) == v for k, v in tags.items())
    names = {
        *bindings,
        frozen,
        "docs/computation/a1_pi/requirements.lock",
        "docs/computation/a1_pi/fixtures/snapshots.json",
        "docs/computation/a1_ext/source_manifest.json",
        "docs/computation/a1_ext/final_readiness/CHECK_PLAN.json",
        "docs/computation/pi_v2/preview.json",
    }
    for name in git("ls-files").splitlines():
        if (
            name.startswith(("experiments/", "src/apex/", "scripts/")) and name.endswith(".py")
        ) or name.startswith(("configs/vehicles/", "configs/planning/task007b/gamma_2p000/")):
            names.add(name)
    paths = {name: ROOT / name for name in sorted(names)}
    paths.update({"run.py": HERE / "run.py", "README.md": HERE / "README.md"})
    manifest = dict(
        revision=git("rev-parse", "HEAD"),
        tags=tags,
        workloads=[],
        files={k: sha(v) for k, v in paths.items()},
    )
    destination.mkdir(exist_ok=True, parents=True)
    output = destination / "APEX-Pi5-v2.tar.gz"
    with tempfile.TemporaryDirectory() as temp, tarfile.open(output, "w:gz") as file:
        meta = Path(temp) / "package.json"
        meta.write_text(json.dumps(manifest, indent=2))
        paths["package.json"] = meta
        for name, path in paths.items():
            assert not path.is_symlink()
            file.add(path, arcname="APEX-Pi5-v2/" + name, recursive=False)
    output.with_suffix(".gz.sha256").write_text(sha(output) + "  " + output.name + "\n")
    print(output, len(paths), sha(output))


if __name__ == "__main__":
    package(ROOT / "results/delivery")
