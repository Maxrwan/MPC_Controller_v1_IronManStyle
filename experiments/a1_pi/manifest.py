"""Build a reviewable source/fixture identity before dispatch; no numerical imports."""

import hashlib
import json

from experiments.a1_pi.support import DOC, ROOT


def build():
    paths = [
        *ROOT.glob("experiments/a1_pi/*.py"),
        *ROOT.glob("experiments/a1/*.py"),
        ROOT / "experiments/__init__.py",
        ROOT / "tests/unit/test_a1_pi.py",
        ROOT / "tools/a1_pi.sh",
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
        DOC / "requirements.lock",
        DOC / "PRIMARY_AUTHORIZATION.txt",
        *DOC.glob("fixtures/*.json"),
        ROOT / "docs/computation/a1/PROTOCOL.md",
        ROOT / "docs/computation/a1/execution_proposal.json",
        ROOT / "docs/computation/a1/campaign_20261208/verification/verification_record.json",
    ]
    payload = dict(
        schema="apex.a1-pi.source/1",
        base_revision="27fb682c3b7bfb98a6e8d376e3d275f39bc916d8",
        files={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)
        },
    )
    (DOC / "source_manifest.json").write_text(json.dumps(payload, indent=2) + "\n")
    return len(paths)


if __name__ == "__main__":
    print(build())
