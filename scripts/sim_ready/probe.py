"""Fresh isolated Linux admission entry point; no optimization or plant stepping."""

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--target", default="linux_arm64")
    parser.add_argument("--verify-interface", action="store_true")
    parser.add_argument("--source-manifest-sha")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(root / "src"))
    from apex.sim_ready.reference import load_levine
    from apex.sim_ready.runtime import bootstrap_linux, native_probe

    if os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        raise ValueError("Bytecode writes must be disabled")
    admission = bootstrap_linux(
        root,
        args.site,
        revision=args.revision,
        target=args.target,
        source_manifest_sha=args.source_manifest_sha,
    )
    track, reference = load_levine(root)
    compatibility = None
    if args.verify_interface:
        import runpy

        compatibility = runpy.run_path(str(root / "scripts/sim_ready/compatibility.py"))["verify"](
            root, admission
        )
        compatibility["closure_native_witness"] = runpy.run_path(
            str(root / "scripts/sim_ready/offline_worker.py")
        )["native_thread_witness"]()
        policy = json.loads((root / "configs/sim_ready" / (args.target + ".json")).read_text())
        compatibility["post_interface_native"] = native_probe(admission.environment, policy)
    print(
        json.dumps(
            {
                "status": "NATIVE_ADMISSION_ONLY_NO_SOLVE",
                "runtime": asdict(admission),
                "levine_length_m": track.length,
                "reference": reference.validation,
                "compatibility": compatibility,
            },
            default=str,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(
            json.dumps(
                {"status": "INHIBITED", "reason": str(error), "exception": type(error).__name__}
            )
        )
        raise SystemExit(2)
