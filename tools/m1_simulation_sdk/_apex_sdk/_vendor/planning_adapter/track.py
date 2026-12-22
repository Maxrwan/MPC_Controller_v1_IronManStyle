"""MPC Track protocol backed directly by apex_track, without a geometric refit."""
from copy import copy
from dataclasses import dataclass
from pathlib import Path
import math
from numbers import Real

TRACK_ID = 'levine'
TRACK_HASH = 'a44e46d238cf50c2'
BOUNDARY_HASH = '4b4ba85fac93f3ba'


def finite_scalar(value):
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError('progress/coordinate must be a finite scalar')
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError('progress/coordinate must be a finite scalar') from error
    if not math.isfinite(number):
        raise ValueError('progress/coordinate must be a finite scalar')
    return number


@dataclass(frozen=True)
class TrackSample:
    track_s: float
    x: float
    y: float
    heading: float
    curvature: float
    left_width: float
    right_width: float


class ApexTrackAdapter:
    """Preserve installed geometry; preview widths retain planning's d_min=0.1.

    Widths include virtual closures and are not reduced by a vehicle margin.
    raw_widths() exposes the original wall widths separately for physical audit.
    """
    def __init__(self, track):
        if (track.track_id, track.track_hash, track.boundary_hash) != (TRACK_ID, TRACK_HASH, BOUNDARY_HASH):
            raise ValueError('installed Levine geometry/boundary identity mismatch')
        self._track = track
        self.length = float(track.L)
        if not math.isfinite(self.length) or self.length <= 0:
            raise ValueError('invalid installed track period')
        self.track_id, self.track_hash, self.boundary_hash = TRACK_ID, TRACK_HASH, BOUNDARY_HASH
        # The native file validator asks for .centerline.geometry(s).
        self.centerline = self

    @classmethod
    def from_installed(cls):
        from ament_index_python.packages import get_package_share_directory
        return cls.from_yaml(Path(get_package_share_directory('apex_track'))/'tracks/levine/track.yaml')

    @classmethod
    def from_yaml(cls, path):
        """For an explicitly exported installed package in the separate MPC environment."""
        from ..apex_track import load_track
        return cls(load_track(str(path)))

    def geometry(self, s):
        s = finite_scalar(s) % self.length
        x, y, heading = self._track.point(s)
        return float(x), float(y), float(heading), float(self._track.kappa_at(s))

    def left_width(self, s):
        return float(self._track.width_at(finite_scalar(s), d_min=0.1)[0])

    def right_width(self, s):
        return float(self._track.width_at(finite_scalar(s), d_min=0.1)[1])

    def raw_widths(self, s):
        return tuple(map(float, self._track.width_at(finite_scalar(s), d_min=None)))

    def sample(self, s):
        s = finite_scalar(s) % self.length
        return TrackSample(s, *self.geometry(s), self.left_width(s), self.right_width(s))

    def project_point(self, x, y):
        # Projection state is per query. Arrays are shared read-only; no refit and
        # no modification of the track's lap/search history used elsewhere.
        query = copy(self._track)
        query.reset()
        return float(query.project(finite_scalar(x), finite_scalar(y), 0.0)[1])
