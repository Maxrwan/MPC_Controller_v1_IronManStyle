"""Replay a bounded timestamped sequence or an explicitly parameterized Workbench shape."""

import argparse
import json
from bisect import bisect_right
from math import isfinite, pi, sin

from .control import Command, Finished

# Shapes from Workbench m1_lab/sid/maneuvers.py at 4ced26d. No laboratory defaults.
SHAPES = ("straight", "steady", "step", "doublet", "sinusoidal", "progressive", "combined")


def desired(kind, phase, steer, accel):
    push = accel if 0.15 <= phase < 0.52 else -accel if 0.52 <= phase < 0.90 else 0.0
    if kind == "straight":
        return Command(0.0, push)
    if kind == "steady":
        return Command(steer, 0.0)
    if kind == "step":
        return Command(steer if phase >= 0.25 else 0.0, 0.0)
    if kind == "doublet":
        delta = steer if 0.18 <= phase < 0.44 else -steer if 0.44 <= phase < 0.73 else 0.0
        return Command(delta, 0.0)
    if kind == "sinusoidal":
        return Command(steer * sin(4 * pi * phase), 0.0)
    if kind == "progressive":
        return Command(steer * phase * sin(4 * pi * phase), 0.0)
    if kind == "combined":
        return Command(steer * sin(3 * pi * phase), push)
    raise ValueError("unknown Workbench SID maneuver")


class Sequence:
    def __init__(self, spec):
        self.duration = float(spec["duration_s"])
        if not isfinite(self.duration) or self.duration <= 0:
            raise ValueError("SID requires a finite positive duration")
        self.kind = spec.get("shape")
        if "commands" in spec and self.kind is None:
            rows = [tuple(map(float, row)) for row in spec["commands"]]
            if not rows or not all(len(row) == 3 and all(map(isfinite, row)) for row in rows):
                raise ValueError("SID rows must be [time_s, steering_rad, a_cmd_mps2]")
            self.times = tuple(row[0] for row in rows)
            self.commands = tuple(Command(*row[1:]) for row in rows)
            if (self.times[0] != 0 or self.times[-1] >= self.duration
                    or any(y <= x for x, y in zip(self.times, self.times[1:]))):
                raise ValueError("SID timestamps must increase from zero to below duration")
        elif self.kind in SHAPES and "commands" not in spec:
            self.steer, self.accel = float(spec["steering_rad"]), float(spec["a_cmd_mps2"])
            if not all(map(isfinite, (self.steer, self.accel))) or self.accel < 0:
                raise ValueError("SID amplitudes must be finite with nonnegative acceleration")
        else:
            raise ValueError("select one timestamped sequence or one recognized shape")

    def request(self, elapsed, _state, _latch):
        if elapsed >= self.duration:
            raise Finished("sid_complete")
        if self.kind is not None:
            return desired(self.kind, elapsed / self.duration, self.steer, self.accel)
        return self.commands[bisect_right(self.times, elapsed) - 1]


def main():
    from .runtime import common_arguments, run

    parser = argparse.ArgumentParser(description=__doc__)
    common_arguments(parser)
    parser.add_argument("sequence")
    args = parser.parse_args()
    with open(args.sequence) as handle:
        spec = json.load(handle)
    return run(args, Sequence(spec), {"sid": spec})


if __name__ == "__main__":
    raise SystemExit(main())
