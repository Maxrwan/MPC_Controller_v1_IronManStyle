"""Retain the complete evidence, including failed attempts, without the native binaries."""

import hashlib
import json
import tarfile
from pathlib import Path

root = Path("results/cr_niq")
dst = Path("docs/computation/cr_niq")
files = sorted(p for p in root.rglob("*") if p.is_file())
assert not (root / "MEASURED_ACTIVE").exists()
ledger = json.loads((root / "ledger.json").read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


members = {str(f.relative_to(root)): sha(f) for f in files}
archive = dst / "workers.tar.gz"
with tarfile.open(archive, "w:gz", compresslevel=5) as tar:
    for f in files:
        tar.add(f, arcname=str(f.relative_to(root)))
with tarfile.open(archive) as tar:
    assert len(tar.getmembers()) == len(members)
    for item in tar:
        assert members[item.name] == hashlib.sha256(tar.extractfile(item).read()).hexdigest()
receipts = [json.loads((root / (k + ".supervisor.json")).read_bytes()) for k in ledger]
meta = dict(
    members=members,
    archive_sha256=sha(archive),
    trials=len(ledger),
    charged_s=sum(row["wall_s"] for row in receipts),
    minimum_disk_bytes=min(row["minimum_observed_free_disk_bytes"] for row in receipts),
    output_bytes=sum(f.stat().st_size for f in files),
)
assert meta["trials"] <= 16 and meta["charged_s"] <= 600 and meta["output_bytes"] <= 2**30
(dst / "manifest.json").write_text(json.dumps(meta, indent=2) + "\n")
print(len(members), {k: v for k, v in meta.items() if k != "members"})
