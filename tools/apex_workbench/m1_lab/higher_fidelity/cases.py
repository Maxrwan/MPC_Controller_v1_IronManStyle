"""Prospective open-loop fixtures. Times are integer nanoseconds."""

from dataclasses import dataclass

from apex.track.base import TrackSample
from apex.track.closed_track import ClosedTrack
from apex.track.synthetic import circle_waypoints

from .plant import MODE_A, MODE_B


class StraightChart:
    """Interior of a flat test chart. No circuit or surface translation."""

    length = 1000.0

    def sample(self, s):
        return TrackSample(s, s, 0.0, 0.0, 0.0, 5.0, 5.0)

    def project_point(self, x, y):
        return x


@dataclass(frozen=True)
class Case:
    initial: tuple
    steer: float
    end_ns: int
    commands: tuple
    expected: str = "ok"
    seam: bool = False

    def track(self):
        if self.seam:
            return ClosedTrack.from_waypoints(circle_waypoints(12.0, count=16), left_width=2, right_width=2)
        return StraightChart()

    def state(self, track):
        if self.seam:
            return self.initial[:4] + (track.length - 0.007,) + self.initial[5:]
        return self.initial


CASES = {
    "straight": Case((3.0, 0, 0, 0, 10, 0), 0, 600_000_000,
                     ((0, 0, 1.5), (201_125_351, 0, -2.2), (407_200_029, 0, 0))),
    "left": Case((3.0, 0, 0, 0, 10, 0), 0, 490_000_000, ((0, 0, 0), (25_312_500, 0.16, 0))),
    "right": Case((3.0, 0, 0, 0, 10, 0), 0, 490_000_000, ((0, 0, 0), (25_312_500, -0.16, 0))),
    "combined": Case((2.8, -1, 0, 0, 10, 0), 0.12, 90_000_000,
                     ((0, 0.12, -3), (31_325_765, 0.12, -1))),
    "unavailable": Case((2.8, 0.5, 6.0, 0, 10, 0), 0.34, 5_000_000,
                        ((0, 0.34, -3),), "force_unavailable"),
    "straight_stock_limit": Case((3.0, 0, 0, 0, 10, 0), 0, 130_000_000,
                                ((0, 0, 0), (21_375_351, 0, -3))),
    "low_speed": Case((0.49, 0, 0, 0, 10, 0), 0, 5_000_000, ((0, 0, 0),), "domain"),
    "seam": Case((2.0, 0, 0, 0, 0, 0), 0, 50_000_000, ((0, 0, 0),), seam=True),
}

# Each row is an independent reset and one consumed trace, including failures.
CAMPAIGN = (
    ("a_straight", MODE_A, "straight", 1_000_000),
    ("a_straight_repeat", MODE_A, "straight", 1_000_000),
    ("a_straight_half", MODE_A, "straight", 500_000),
    ("a_left", MODE_A, "left", 1_000_000),
    ("a_right", MODE_A, "right", 1_000_000),
    ("a_left_half", MODE_A, "left", 500_000),
    ("a_combined", MODE_A, "combined", 1_000_000),
    ("a_combined_half", MODE_A, "combined", 500_000),
    ("a_unavailable", MODE_A, "unavailable", 1_000_000),
    ("a_low_speed", MODE_A, "low_speed", 1_000_000),
    ("a_seam", MODE_A, "seam", 1_000_000),
    ("b_straight", MODE_B, "straight", 1_000_000),
    ("b_straight_half", MODE_B, "straight", 500_000),
    ("b_left", MODE_B, "left", 1_000_000),
    ("b_left_half", MODE_B, "left", 500_000),
    ("b_combined", MODE_B, "combined", 1_000_000),
    ("b_combined_half", MODE_B, "combined", 500_000),
)
