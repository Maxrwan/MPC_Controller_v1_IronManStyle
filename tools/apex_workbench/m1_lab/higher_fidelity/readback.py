"""Plant-independent readers for retained higher-fidelity evidence."""

import gzip
import json
from math import cos, sin


def read_rows(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        for line in stream:
            yield json.loads(line)


def moment_parts(stage, parameters):
    """Body-frame yaw terms in order front/rear xFy and left/right −yFx."""
    steer = stage["steer"]
    c, s = cos(steer), sin(steer)
    a, b, c_rear, d = stage["fx"]
    e, f, g, h = stage["fy"]
    front_left_x, front_right_x = a * c - e * s, b * c - f * s
    front_y, rear_y = (a + b) * s + (e + f) * c, g + h
    left = -(parameters["front_track_m"] * front_left_x + parameters["rear_track_m"] * c_rear) / 2
    right = (parameters["front_track_m"] * front_right_x + parameters["rear_track_m"] * d) / 2
    return (parameters["lf_m"] * front_y, -parameters["lr_m"] * rear_y, left, right)
