"""Conservative fixed-geometry envelopes in authoritative centerline arc coordinates."""

from dataclasses import dataclass

import numpy as np
from scipy.interpolate import PPoly

from ..config import identity
from .polynomial import hull, partition, product


def interval_product(a, b):
    values = np.array([x * y for x in a for y in b])
    return values.min(axis=0), values.max(axis=0)


def absolute(a):
    lo, hi = a
    return np.where(lo * hi <= 0, 0, np.minimum(abs(lo), abs(hi))), np.maximum(abs(lo), abs(hi))


@dataclass(frozen=True)
class Geometry:
    knots: np.ndarray
    q_lower: np.ndarray
    q_upper: np.ndarray
    curvature_abs: np.ndarray
    steering_slope_abs: np.ndarray
    identity: str

    def __post_init__(self):
        n = len(self.knots) - 1
        arrays = (self.q_lower, self.q_upper, self.curvature_abs, self.steering_slope_abs)
        if (
            self.knots[0] != 0
            or np.any(np.diff(self.knots) <= 0)
            or any(np.shape(a) != (n,) or not np.isfinite(a).all() for a in arrays)
            or np.any(self.q_lower <= 0)
            or np.any(self.q_upper < self.q_lower)
            or np.any(self.curvature_abs < 0)
            or np.any(self.steering_slope_abs < 0)
        ):
            raise ValueError("Invalid fixed geometry envelopes")


def geometry_identity(reference):
    return identity(
        {
            "track": reference.manifest["track_sha256"],
            "channels": {
                k: dict(x=reference.splines[k].x.tolist(), c=reference.splines[k].c.tolist())
                for k in ("e_y_ref_m", "e_psi_ref_rad", "kappa_ref_1pm")
            },
        }
    )


def from_reference(reference, original_speed, previous_speed, basis, capability):
    """Bound exact Frenet q and preview q; never infer geometry from a speed grid alone.

    The pinned centerline's public s is numerically integrated arc length. Its private raw-q
    polynomial is read only to bound curvature, not reparameterize the controller.
    """
    cl = reference.track.centerline
    knots = partition(
        basis.length,
        reference.s,
        reference.splines["v_ref_mps"].x,
        original_speed.x,
        previous_speed.x,
        np.arange(basis.count + 1) * basis.h,
        cl._arc,
        spacing=basis.config.certificate_spacing_m,
    )
    raw_q = np.array([cl._parameter(float(s)) for s in knots[:-1]] + [cl._q[-1]])
    raw = cl._spline
    x, y = (PPoly(raw.c[:, :, i], raw.x) for i in (0, 1))
    dx, dy, ddx, ddy = x.derivative(), y.derivative(), x.derivative(2), y.derivative(2)
    numerator = PPoly(product(dx, ddy).c - product(dy, ddx).c, raw.x)
    norm2 = PPoly(product(dx, dx).c + product(dy, dy).c, raw.x)
    speed2 = hull(norm2, raw_q)
    if min(speed2[0]) <= 0:
        raise ValueError("Unresolved centerline tangent bound")
    kc = interval_product(hull(numerator, raw_q), (speed2[1] ** -1.5, speed2[0] ** -1.5))
    ey = hull(reference.splines["e_y_ref_m"], knots)
    term = interval_product(kc, ey)
    d = (1 - term[1], 1 - term[0])
    heading = absolute(hull(reference.splines["e_psi_ref_rad"], knots))
    if min(d[0]) <= 0.1 or max(heading[1]) >= np.arccos(0.2):
        raise ValueError("Frenet/forward geometry not continuously admitted")
    slope = absolute(hull(reference.splines["e_y_ref_m"].derivative(), knots))
    path_lo, path_hi = np.hypot(d[0], slope[0]), np.hypot(d[1], slope[1])
    preview_lo, preview_hi = d[0] / np.cos(heading[0]), d[1] / np.cos(heading[1])
    curvature = hull(reference.splines["kappa_ref_1pm"], knots)
    kmin, kmax = absolute(curvature)
    if np.max(np.arctan(capability.wheelbase_m * kmax)) > capability.steering_rad:
        raise ValueError("Geometry exceeds steering magnitude; slowing cannot repair it")
    dk = absolute(hull(reference.splines["kappa_ref_1pm"].derivative(), knots))[1]
    return Geometry(
        knots,
        np.minimum(path_lo, preview_lo) - 1e-10,
        np.maximum(path_hi, preview_hi) + 1e-10,
        kmax,
        capability.wheelbase_m * dk / (1 + (capability.wheelbase_m * kmin) ** 2),
        geometry_identity(reference),
    )
