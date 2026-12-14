"""Analytic spatial/reference fixtures only; no fictional vehicle execution."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import CubicSpline

from experiments.sirl.acceleration.core import Envelope, ShadowProblem
from experiments.sirl.velocity.config import Capability, VelocityBasis
from experiments.sirl.velocity.geometry import Geometry
from experiments.sirl.velocity.observations import (
    DemandLap,
    ObservationContext,
    ObservationProvenance,
)


class FlatReference:
    length = 12.0

    def __init__(self, acceleration=None):
        self.s = np.linspace(0, self.length, 25)
        self.manifest = {
            "track_sha256": "analytic_reference",
            "acceleration_semantics": "total_longitudinal_force_over_mass"
            if acceleration is not None
            else "omitted",
        }
        self.splines = {
            k: CubicSpline(self.s, np.full(len(self.s), v), bc_type="periodic")
            for k, v in [
                ("v_ref_mps", 2.0),
                ("e_y_ref_m", 0.0),
                ("e_psi_ref_rad", 0.0),
                ("kappa_ref_1pm", 0.0),
            ]
        }
        if acceleration is not None:
            self.splines["a_ref_mps2"] = CubicSpline(
                self.s, np.full(len(self.s), acceleration), bc_type="periodic"
            )
        self.track = SimpleNamespace(sample=lambda s: SimpleNamespace(curvature=0.0))

    def sample(self, s):
        return {
            **{k: float(v(s % self.length)) for k, v in self.splines.items()},
            "a_ref_mps2": float(self.splines["a_ref_mps2"](s % self.length))
            if "a_ref_mps2" in self.splines
            else 0.0,
        }

    def __call__(self, s):
        return self.sample(s)["v_ref_mps"]


def envelope(basis, lower=-3.0, upper=2.0, base=0.0):
    knots = np.arange(basis.count + 1) * basis.h
    return Envelope(
        tuple(knots),
        tuple(np.full(basis.count, base)),
        tuple(np.full(basis.count, base)),
        tuple(np.ones(len(basis.grid))),
        lower,
        upper,
        "provider",
    )


def observations(basis, reference="reference", center=6.0):
    grid = basis.grid
    active = abs((grid - center + basis.length / 2) % basis.length - basis.length / 2) < 0.75
    context = ObservationContext(
        "target",
        reference,
        "controller_config",
        "nominal_model",
        "plant_context",
        "timing",
        "initial",
        "geometry",
        "grid",
    )
    first = DemandLap(
        reference,
        "plant_context",
        grid.copy(),
        np.full(len(grid), 0.01),
        np.full(len(grid), 2.0),
        2.0 + 0.2 * active,
        np.zeros(len(grid)),
        0.5 + 0.4 * active,
        {},
        context,
        ObservationProvenance("software_fixture", "record1", "fixture", True, True, True),
    )
    return first, replace(first, provenance=replace(first.provenance, record_id="record2"))


def shadow(basis):
    vb = VelocityBasis(basis.length)
    knots = np.arange(vb.count + 1) * vb.h
    n = len(knots) - 1
    geom = Geometry(knots, np.ones(n), np.ones(n), np.zeros(n), np.zeros(n), "analytic_geometry")
    speed = CubicSpline([0, basis.length / 2, basis.length], [2.0] * 3, bc_type="periodic")
    return ShadowProblem(vb, speed, geom, Capability(0.65, 0.85, 1.90, 1.962, 0.3, 0.4, 1.0))
