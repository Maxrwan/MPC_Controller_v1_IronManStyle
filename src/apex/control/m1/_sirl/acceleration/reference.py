"""Immutable advisory view. It is deliberately not an enriched-reference cache."""

from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from ..config import identity
from .config import SEMANTICS
from .core import admit


@dataclass(frozen=True)
class AdvisoryReference:
    _nominal: object
    _curve: object
    weights: tuple
    previous: tuple
    provider_id: str
    basis_id: str
    admission: object
    diagnostic_only: bool = False

    @property
    def length(self):
        return self._nominal.length

    @property
    def track(self):
        return self._nominal.track

    @property
    def manifest(self):
        return MappingProxyType(
            dict(
                reference_role="advisory_acceleration_overlay",
                acceleration_semantics=SEMANTICS,
                nominal_parent_id=self.provider_id,
                basis_id=self.basis_id,
                physical_consistency="NOT_CERTIFIED",
                diagnostic_only=self.diagnostic_only,
            )
        )

    @property
    def reference_id(self):
        return identity(
            dict(
                parent=self.provider_id,
                basis=self.basis_id,
                weights=self.weights,
                diagnostic_only=self.diagnostic_only,
            )
        )

    def __call__(self, s):
        return self._nominal(s)

    def sample(self, s):
        result = dict(self._nominal.sample(s))
        result["a_ref_mps2"] = float(result["a_ref_mps2"] + self._curve(s % self.length))
        return result


def overlay(provider, basis, weights, *, previous=None, diagnostic=False):
    provider.validate()
    weights = basis.weights(weights)
    envelope = provider.envelope(basis)
    certificate = admit(basis, weights, envelope, previous, diagnostic=diagnostic)
    if not np.any(weights):
        return provider.nominal
    curve = basis.spline(weights)
    curve.c.setflags(write=False)
    curve.x.setflags(write=False)
    return AdvisoryReference(
        provider.nominal,
        curve,
        tuple(weights),
        tuple(basis.zeros() if previous is None else basis.weights(previous)),
        provider.id,
        basis.id,
        MappingProxyType(certificate),
        diagnostic,
    )
