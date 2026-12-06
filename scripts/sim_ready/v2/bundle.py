"""Self-contained source/documentation/evidence archive; numerical image is external."""

import argparse
import hashlib
import json
import runpy
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def bundle(destination, revision, evidence=None):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    folder = destination / "APEX_CONTROL_SIM_READY_V2"
    folder.mkdir()
    exporter = runpy.run_path(str(ROOT / "scripts/sim_ready/v2/export.py"))
    receipt = exporter["export"](folder / "source", revision)
    docs = ROOT / "docs/sim_ready/v2"
    shutil.copytree(docs, folder / "docs")
    if evidence:
        source = Path(evidence).resolve()
        total = sum(p.stat().st_size for p in source.rglob("*") if p.is_file())
        if total > 134217728:
            raise ValueError("EVIDENCE_PACKAGE_LIMIT")
        shutil.copytree(source, folder / "validation")
    (folder / "README.md").write_text(
        "# APEX CONTROL SIM_READY_V2\n\nWORK_COMPLETE_PENDING_REVIEW.\n\n"
        "The one corrective replacement passed the complete 2s local synthetic interval. "
        "The original failed attempt is retained; both allowances are consumed. "
        "Start with docs/QUICK_START.md and docs/VALIDATION.md. "
        "Source includes the callable module, "
        + "adapters, schemas, pinned resources and runnable examples. "
        "Numerical Docker binaries are "
        + "external; no Gym/ROS or AMD64 qualification is implied. Verify the separately supplied "
        + "archive/manifest digests, then CHECKSUMS.sha256.\n"
    )
    manifest = {
        "schema": "apex.delivery/2",
        "source_revision": revision,
        "source_export": receipt,
        "scientific_revision": "48adbdf64d492592d15e23c917aca71fa58aa8a5",
        "integration_base": "840df0c0d31173791c7f22ded70e2763ef8dcf34",
        "image_included": False,
        "external_image": "sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3",
        "target": "Linux ARM64 CPython3.12.14",
        "linux_amd64": "NOT_QUALIFIED",
        "status": "WORK_COMPLETE_PENDING_REVIEW",
        "numerical_status": "PASS_LOCAL_SYNTHETIC_REPLACEMENT_ATTEMPT_CONSUMED",
        "numerical_source_revision": "144e82ba4509a3adea19884157a634e98b329ceb",
        "original_numerical_status": "FAIL_STARTUP_REJECTION_ATTEMPT_CONSUMED",
        "upstream_conversion": "UPSTREAM_SOURCE_VERIFIED_CONVERSION",
        "upstream_revision": "4fdb9c7e6fb7c701290f4dc18377d07c1681724f",
        "translated_application": "INCOMPATIBLE_TRANSLATED_INPUT_HISTORY",
        "actual_target": "NOT_QUALIFIED",
        "physical_real_time": "NOT_QUALIFIED",
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    files = {
        str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in folder.rglob("*")
        if p.is_file()
    }
    (folder / "CHECKSUMS.sha256").write_text(
        "".join(h + "  " + n + "\n" for n, h in sorted(files.items()))
    )
    archive = destination / "APEX_CONTROL_SIM_READY_V2.tar.gz"
    with tarfile.open(archive, "w:gz") as stream:
        stream.add(folder, arcname=folder.name)
    result = {
        "archive": str(archive),
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "manifest_sha256": files["manifest.json"],
        "source_revision": revision,
        "members": len(files) + 1,
    }
    (destination / "delivery.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", required=True)
    p.add_argument("--destination", required=True)
    p.add_argument("--evidence")
    a = p.parse_args()
    print(json.dumps(bundle(a.destination, a.revision, a.evidence)))
