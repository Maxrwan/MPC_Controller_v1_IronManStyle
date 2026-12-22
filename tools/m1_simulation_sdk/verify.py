"""Check archive integrity and installed identities without a numerical solve."""

import argparse
import json
from pathlib import Path

from _apex_sdk.integrity import ROOT, digest, verify_installation


def verify_archive():
    manifest = ROOT / "SHA256SUMS"
    if not manifest.is_file():
        raise ValueError("Run verification from an extracted SDK bundle")
    seen = set()
    for row in manifest.read_text().splitlines():
        expected, name = row.split("  ", 1)
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or name in seen:
            raise ValueError(f"Invalid archive member: {name}")
        if digest(ROOT / path) != expected:
            raise ValueError(f"Archive checksum mismatch: {name}")
        seen.add(name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-only", action="store_true")
    args = parser.parse_args()
    verify_archive()
    manifest = verify_installation(installed=not args.archive_only)
    if args.archive_only:
        print("SDK archive and frozen wheel verified")
        return
    from apex_sim import _set_single_thread

    _set_single_thread()
    from _apex_sdk.composition import admit_reference, graph_identity, make_problem
    from _apex_sdk.qualification import reference_screen

    from apex.physics_v2.config import load_configuration

    parameters, tire, _, _ = load_configuration(ROOT / "_apex_sdk/assets/vehicle.json")
    track, reference, clearance = admit_reference()
    problem = make_problem(parameters, tire)
    predicted = graph_identity(problem)
    if predicted != manifest["prediction"]:
        raise ValueError("Installed prediction graph differs")
    print(
        json.dumps(
            dict(
                profile=manifest["wire_identity"]["profile"],
                prediction=predicted,
                reference_rows=len(reference.table),
                period_m=track.length,
                sampled_cg_clearance_m=clearance,
                scope="optimizer-free",
                sampled_reference_neighborhood=reference_screen(problem.model, track, reference),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
