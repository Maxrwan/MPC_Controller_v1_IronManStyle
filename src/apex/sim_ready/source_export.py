"""Explicit hash-anchored portable source admission for an image without Git."""

import json
import shutil
from pathlib import Path

from apex.preintegration.profile import sha

MANIFEST = "SIM_READY_SOURCE.json"
ORIGIN = "https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git"


def export_source(root, destination, *, revision):
    """Host Git verifies the exact clean revision before exporting any source."""
    from .runtime import admit_source

    root, destination = Path(root).resolve(), Path(destination).resolve()
    if destination.is_relative_to(root):
        raise ValueError("Export must be outside the source tree")
    source = admit_source(root, revision)
    destination.mkdir(parents=True, exist_ok=False)
    members = {}
    for original, digest in source["members"].items():
        original = Path(original)
        if not original.is_relative_to(root) or original.is_symlink():
            raise ValueError("Nonportable source member")
        relative = str(original.relative_to(root))
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, target)
        if sha(target) != digest:
            raise ValueError("Source changed during export: " + relative)
        members[relative] = digest
    receipt = {
        "schema": "apex.sim-ready.source-export/1",
        "origin": ORIGIN,
        "revision": revision,
        "verified_w1_base": source["base"],
        "members": members,
        "provenance": "host Git admission; exact source identities, no native admission",
    }
    path = destination / MANIFEST
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return {
        "root": str(destination),
        "revision": revision,
        "manifest_sha256": sha(path),
        "files": len(members),
    }


def admit_export(root, revision, manifest_sha256):
    """The caller supplies the host-export digest as a separate trust anchor.

    Never trust a manifest just because it is next to the exported source, and
    never fall back from failed Git admission automatically.
    """
    from .reference import admit_resources
    from .runtime import BASE

    root = Path(root).resolve()
    manifest = root / MANIFEST
    if not isinstance(manifest_sha256, str) or len(manifest_sha256) != 64:
        raise ValueError("Explicit host-verified manifest SHA256 required")
    if manifest.is_symlink() or sha(manifest) != manifest_sha256:
        raise ValueError("Source export trust anchor mismatch")
    receipt = json.loads(manifest.read_text())
    if (
        receipt.get("schema") != "apex.sim-ready.source-export/1"
        or receipt.get("origin") != ORIGIN
        or receipt.get("revision") != revision
        or receipt.get("verified_w1_base") != BASE
        or len(revision) != 40
    ):
        raise ValueError("Source export identity mismatch")
    pins = receipt["members"]
    found = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    if found != set(pins) | {MANIFEST}:
        raise ValueError("Portable source inventory mismatch")
    members = {}
    for name, digest in pins.items():
        path = root / name
        if path.is_symlink() or not path.resolve().is_relative_to(root) or sha(path) != digest:
            raise ValueError("Portable source member mismatch: " + name)
        members[str(path.resolve())] = digest
    admit_resources(root)
    return {
        "root": str(root),
        "head": revision,
        "base": BASE,
        "members": members,
        "admission_kind": "EXPLICIT_HOST_VERIFIED_SOURCE_EXPORT",
        "export_manifest_sha256": manifest_sha256,
    }
