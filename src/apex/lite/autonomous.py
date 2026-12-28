"""Follow a local Task 007A reference using Pure Pursuit and proportional speed regulation."""

import argparse
import hashlib
import json
from pathlib import Path

from .control import Limits, PurePursuit, Tuning
from .control import Path as Reference


def main():
    from .runtime import common_arguments, run

    parser = argparse.ArgumentParser(description=__doc__)
    common_arguments(parser)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--closed", action="store_true", help="one circuit from initial progress")
    args = parser.parse_args()
    raw_config = args.config.read_bytes()
    config = json.loads(raw_config)
    reference_bytes = args.reference.read_bytes()
    digest = hashlib.sha256(reference_bytes).hexdigest()
    if digest != config["reference_sha256"] or config["reference_closed"] is not args.closed:
        raise ValueError("reference bytes and closure must match the approved track configuration")
    tuning = Tuning(**config["autonomous"])
    path = Reference.from_csv(reference_bytes.decode("utf-8"), tuning.cg_to_rear_m, args.closed)
    controller = PurePursuit(tuning, path, Limits(**config["limits"]))
    return run(args, controller, {
        "reference": str(args.reference), "closed": args.closed, "reference_sha256": digest,
    }, config_bytes=raw_config)


if __name__ == "__main__":
    raise SystemExit(main())
