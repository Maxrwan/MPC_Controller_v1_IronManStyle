"""Validate configuration and print an offline /pre_drive message. Never imports ROS."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from time import time_ns
from types import SimpleNamespace

from apex.lite.control import PERIOD_S, Command, PurePursuit, Tuning
from apex.lite.control import Path as Reference
from apex.lite.runtime import validate_config
from apex.lite.sid import Sequence
from apex.lite.wire import drive_message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--reference", type=Path, help="also validate the autonomous reference")
    parser.add_argument("--closed", action="store_true")
    parser.add_argument("--sequence", type=Path, help="also validate a SID sequence")
    parser.add_argument("--delta", type=float, default=0.0, help="requested road-wheel angle [rad]")
    parser.add_argument("--a-cmd", type=float, default=0.0, help="requested force per mass [m/s²]")
    parser.add_argument("--previous-delta", type=float, default=0.0, help="slew anchor [rad]")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_bytes())
        limits, identity, _, _ = validate_config(config, 1.0)
        if args.reference is not None:
            contents = args.reference.read_bytes()
            if (sha256(contents).hexdigest() != config["reference_sha256"]
                    or config["reference_closed"] is not args.closed):
                raise ValueError("reference bytes or closure do not match configuration")
            tuning = Tuning(**config["autonomous"])
            ref = Reference.from_csv(contents.decode("utf-8"), tuning.cg_to_rear_m, args.closed)
            PurePursuit(tuning, ref, limits)
        elif args.closed:
            raise ValueError("--closed requires --reference")
        if args.sequence is not None:
            Sequence(json.loads(args.sequence.read_bytes()))
        request = Command(args.delta, args.a_cmd)
        limited = limits.apply(request, args.previous_delta, PERIOD_S)
        msg = SimpleNamespace(
            header=SimpleNamespace(stamp=SimpleNamespace(), frame_id=""),
            drive=SimpleNamespace(speed=0.0, steering_angle_velocity=0.0, jerk=0.0),
        )
        drive_message(msg, limited, time_ns(), identity[2])
    except (OSError, KeyError, TypeError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps({
        "preview_only": True,
        "topic": "/pre_drive",
        "type": "ackermann_msgs/msg/AckermannDriveStamped",
        "requested": asdict(request),
        "message": vars(msg),
    }, default=vars, indent=2))


if __name__ == "__main__":
    main()
