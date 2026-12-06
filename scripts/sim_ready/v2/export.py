"""Export exact committed V2 source with the unchanged portable trust-anchor format."""

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))


def export(destination, revision):
    from apex.preintegration.profile import sha
    from apex.sim_ready.runtime import BASE
    from apex.sim_ready.v2.runtime import admit_source

    source = admit_source(ROOT, revision)
    destination = Path(destination).resolve()
    if destination.is_relative_to(ROOT):
        raise ValueError("EXPORT_MUST_BE_OUTSIDE_SOURCE")
    destination.mkdir(parents=True, exist_ok=False)
    members = {}
    for name, digest in source["members"].items():
        original = Path(name)
        if original.is_symlink():
            raise ValueError("SYMLINK_SOURCE")
        relative = str(original.relative_to(ROOT))
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, target)
        if sha(target) != digest:
            raise ValueError("SOURCE_CHANGED_DURING_EXPORT")
        members[relative] = digest
    receipt = {
        "schema": "apex.sim-ready.source-export/1",
        "origin": "https://github.com/Maxrwan/MPC_Controller_v1_IronManStyle.git",
        "revision": revision,
        "verified_w1_base": BASE,
        "members": members,
        "provenance": "V2 host Git admission; original portable member verification",
    }
    path = destination / "SIM_READY_SOURCE.json"
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return {"revision": revision, "manifest_sha256": sha(path), "files": len(members)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", required=True)
    p.add_argument("--destination", required=True)
    a = p.parse_args()
    print(json.dumps(export(a.destination, a.revision)))
