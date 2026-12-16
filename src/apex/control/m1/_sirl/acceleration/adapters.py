"""Nominal reference adapters. No controller/model equations or optimization are duplicated."""

from copy import deepcopy
from dataclasses import asdict, dataclass
from types import MappingProxyType

import numpy as np
from scipy.interpolate import PPoly

from ..config import identity
from ..velocity.config import VelocityBasis
from ..velocity.geometry import from_reference
from ..velocity.polynomial import hull, partition, product
from .config import SEMANTICS
from .core import Envelope, ShadowProblem


def fingerprint(reference):
    source = getattr(reference, "source", reference)
    curves = {k: dict(x=v.x.tolist(), c=v.c.tolist()) for k, v in source.splines.items()}
    record = dict(manifest=dict(source.manifest), curves=curves)
    if hasattr(source, "frame"):
        record["frame"] = source.frame.to_dict(orient="list")
    if hasattr(reference, "payload"):
        record.update(
            payload=reference.payload,
            enriched_spline=dict(x=reference.spline.x.tolist(), c=reference.spline.c.tolist()),
        )
    return identity(record)


def kinematic_identity(reference):
    """Exact nominal-channel identity excluding only acceleration reference."""
    while hasattr(reference, "_nominal") or isinstance(reference, GeometricFeedforward):
        reference = reference._nominal if hasattr(reference, "_nominal") else reference.parent
    source = getattr(reference, "source", reference)
    fields = {
        k: dict(x=v.x.tolist(), c=v.c.tolist())
        for k, v in source.splines.items()
        if k != "a_ref_mps2"
    }
    record = dict(track=source.manifest["track_sha256"], fields=fields)
    if hasattr(reference, "payload"):
        record["nominal_body_channels"] = dict(
            x=reference.spline.x.tolist(), c=reference.spline.c[:, :, :4].tolist()
        )
    return identity(record)


@dataclass(frozen=True)
class GeometricFeedforward:
    parent: object

    @property
    def length(self):
        return self.parent.length

    @property
    def track(self):
        return self.parent.track

    @property
    def manifest(self):
        return MappingProxyType(
            dict(
                reference_role="geometric_longitudinal_feedforward",
                acceleration_semantics=SEMANTICS,
                physical_consistency="LONGITUDINAL_ZERO_SIDESLIP_ONLY",
            )
        )

    def __call__(self, s):
        return self.parent(s)

    def sample(self, s):
        result = dict(self.parent.sample(s))
        v = result["v_ref_mps"]
        if result.get("vy_ref_mps", 0) != 0:
            raise ValueError("Geometric provider requires zero nominal sideslip")
        k = self.track.sample(float(s % self.length)).curvature
        q = (1 - k * result["e_y_ref_m"]) / np.cos(result["e_psi_ref_rad"])
        if not np.isfinite(q) or q <= 0:
            raise ValueError("Invalid nominal Frenet progress")
        result["a_ref_mps2"] = float(v * self.parent.splines["v_ref_mps"](s % self.length, 1) / q)
        return result


class NominalProvider:
    """Bound nominal data and certificates; the caller owns the frozen reference lifetime."""

    def __init__(
        self,
        parent,
        kind,
        force_bounds,
        controller_revision,
        *,
        v2_module=None,
        parameters=None,
        tire=None,
        geometry_capability=None,
    ):
        if kind not in ("legacy", "geometric", "v2_geometric", "v2_enriched"):
            raise ValueError("Explicit nominal provider kind required")
        if not controller_revision:
            raise ValueError("Controller source identity required")
        self.kind, self.parent = kind, parent
        self.geometry_capability = geometry_capability
        self.force_bounds = tuple(float(v) for v in force_bounds)
        if (
            len(self.force_bounds) != 2
            or not np.isfinite(self.force_bounds).all()
            or self.force_bounds[0] >= self.force_bounds[1]
        ):
            raise ValueError("Explicit force-reference bounds required")
        self._v2, self._parameters, self._tire = v2_module, parameters, tire
        if kind == "v2_enriched":
            if v2_module is None or not isinstance(parent, v2_module.EnrichedReference):
                raise ValueError("Original V2 enriched parent required before any overlay")
            self.geometric_source = parent.source
            self._validate_v2()
        else:
            if hasattr(parent, "payload"):
                raise ValueError("Enriched parent requires its V2 validation adapter")
            self.geometric_source = parent
            if (
                "a_ref_mps2" in parent.splines
                and parent.manifest.get("acceleration_semantics")
                != "total_longitudinal_force_over_mass"
            ):
                raise ValueError("Ambiguous nominal force-over-mass semantics")
        self._signature = fingerprint(parent)
        self.controller_revision = controller_revision
        self.id = identity(dict(parent=self._signature, configuration=self._configuration()))
        self.nominal = (
            GeometricFeedforward(parent) if kind in ("geometric", "v2_geometric") else parent
        )

    def _configuration(self):
        return dict(
            kind=self.kind,
            force_bounds=self.force_bounds,
            controller_revision=self.controller_revision,
            semantics=SEMANTICS,
            parameters=None if self._parameters is None else asdict(self._parameters),
            tire=None if self._tire is None else asdict(self._tire),
            geometric_capability=None
            if self.geometry_capability is None
            else asdict(self.geometry_capability),
        )

    def _validate_v2(self):
        p = self.parent
        m = self._v2
        expected = m.binding(
            p.source, self._parameters, self._tire, p.payload["binding"]["configuration"]
        )
        checked = m.EnrichedReference(p.source, deepcopy(p.payload), expected)
        if (
            not p.payload.get("mathematical_gate_pass")
            or not np.array_equal(checked.spline.c, p.spline.c)
            or not np.array_equal(checked.spline.x, p.spline.x)
        ):
            raise ValueError("V2 nominal cache failed existing binding/hash/mathematical admission")

    def validate(self):
        if identity(dict(parent=self._signature, configuration=self._configuration())) != self.id:
            raise ValueError("Nominal provider configuration changed; reset/re-admit required")
        if fingerprint(self.parent) != self._signature:
            raise ValueError("Nominal parent mutated; reset/re-admit required")
        if self.kind == "v2_enriched":
            self._validate_v2()

    def shadow(self, capability):
        self.validate()
        source = self.geometric_source
        basis = VelocityBasis(source.length)
        geom = from_reference(
            source, source.splines["v_ref_mps"], source.splines["v_ref_mps"], basis, capability
        )
        return ShadowProblem(basis, source.splines["v_ref_mps"], geom, capability)

    def envelope(self, basis):
        self.validate()
        source = self.geometric_source
        if abs(source.length - basis.length) > 1e-10:
            raise ValueError("Reference/basis period mismatch")
        nodes = np.arange(basis.count + 1) * basis.h
        if self.kind in ("geometric", "v2_geometric"):
            # Reuse the original interval geometry machinery. Bounds here establish only
            # the geometric feedforward field, never a V2 tire/dynamic certificate.
            if self.geometry_capability is None:
                raise ValueError("Explicit geometric planning capabilities required")
            cap = self.geometry_capability
            vb = VelocityBasis(source.length)
            geo = from_reference(
                source, source.splines["v_ref_mps"], source.splines["v_ref_mps"], vb, cap
            )
            knots = partition(basis.length, geo.knots, nodes)
            indices = np.minimum(
                np.searchsorted(geo.knots, knots[:-1], side="right") - 1, len(geo.q_lower) - 1
            )
            qlo, qhi = geo.q_lower[indices], geo.q_upper[indices]
            speed = source.splines["v_ref_mps"]
            dz = product(speed, speed).derivative()
            a, b = hull(dz, knots)
            values = np.array([a / (2 * qlo), a / (2 * qhi), b / (2 * qlo), b / (2 * qhi)])
            lower, upper = values.min(axis=0), values.max(axis=0)
        else:
            if self.kind == "v2_enriched":
                curve = PPoly(
                    self.parent.spline.c[:, :, 4], self.parent.spline.x, extrapolate="periodic"
                )
            else:
                curve = source.splines.get("a_ref_mps2")
            knots = partition(basis.length, nodes, source.s, [] if curve is None else curve.x)
            if curve is None:
                lower = upper = np.zeros(len(knots) - 1)
            else:
                lower, upper = hull(curve, knots)
        q = []
        for s in basis.grid:
            r = self.nominal.sample(float(s))
            vx = r["v_ref_mps"]
            vy = r.get("vy_ref_mps", 0)
            k = self.nominal.track.sample(float(s)).curvature
            den = 1 - k * r["e_y_ref_m"]
            sigma = (vx * np.cos(r["e_psi_ref_rad"]) - vy * np.sin(r["e_psi_ref_rad"])) / den
            if den <= 0 or sigma <= 0 or vx <= 0:
                raise ValueError("Forward nominal body progress required")
            q.append(vx / sigma)
        result = Envelope(
            tuple(knots), tuple(lower), tuple(upper), tuple(q), *self.force_bounds, self.id
        )
        result.validate(basis)
        return result


def compose_with_reference(factory, provider, commanded, basis=None):
    """Validate original parent, run the original factory on it, then attach only a_ref view.

    Factory closes over accepted model/predictor/solver configuration. It returns the
    controller or the original tuple beginning with the controller. No configuration selected here.
    """
    provider.validate()
    if commanded is not provider.nominal and (
        getattr(commanded, "provider_id", None) != provider.id
    ):
        raise ValueError("Advisory view belongs to another nominal provider")
    if commanded is not provider.nominal:
        from .core import admit
        from .reference import AdvisoryReference

        if (
            not isinstance(commanded, AdvisoryReference)
            or commanded._nominal is not provider.nominal
            or basis is None
            or commanded.basis_id != basis.id
        ):
            raise ValueError("Exact advisory basis/nominal identity required before composition")
        admit(
            basis,
            commanded.weights,
            provider.envelope(basis),
            commanded.previous,
            diagnostic=commanded.diagnostic_only,
        )
        expected = basis.spline(commanded.weights)
        if not np.array_equal(expected.c, commanded._curve.c) or not np.array_equal(
            expected.x, commanded._curve.x
        ):
            raise ValueError("Advisory curve no longer reconstructs admitted weights")
    built = factory(provider.nominal)
    controller = built[0] if isinstance(built, tuple) else built
    if (
        controller.racing_reference is not provider.nominal
        or controller.speed_reference is not provider.nominal
    ):
        raise ValueError(
            "Factory must compose the validated nominal parent in both reference inputs"
        )
    provider.validate()
    controller.racing_reference = commanded
    return built
