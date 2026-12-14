"""Reference composition entry point; source-specific exporters remain small host callbacks."""

from dataclasses import dataclass, field

import numpy as np

from ..config import identity
from .adapters import kinematic_identity
from .reference import overlay
from .session import ReferenceBundle


@dataclass
class ReferenceComposer:
    original: object
    original_id: str
    provider_factory: object
    lateral_export: object = None
    velocity_export: object = None
    _providers: dict = field(default_factory=dict, init=False)

    def __call__(self, weights, enabled, bases):
        lat = (
            np.asarray(weights["lateral"])
            if enabled["lateral"]
            else np.zeros(bases["lateral"].count)
        )
        vel = (
            np.asarray(weights["velocity"])
            if enabled["velocity"]
            else np.zeros(bases["velocity"].count)
        )
        acc = (
            np.asarray(weights["acceleration"])
            if enabled["acceleration"]
            else np.zeros(bases["acceleration"].count)
        )
        key = identity(
            dict(
                lateral=lat.tolist(),
                velocity=vel.tolist(),
                basis_l=bases["lateral"].id,
                basis_v=bases["velocity"].id,
            )
        )
        if key not in self._providers:
            reference = self.original
            if np.any(lat):
                if self.lateral_export is None:
                    raise ValueError("Lateral reference exporter required")
                reference = self.lateral_export(reference, lat, bases["lateral"])
            if np.any(vel):
                if self.velocity_export is None:
                    raise ValueError("Velocity reference exporter required")
                reference = self.velocity_export(reference, vel, bases["velocity"])
            self._providers[key] = self.provider_factory(reference)
        provider = self._providers[key]
        provider.validate()
        # Existing learned weights are re-admitted as an accumulated field, not a new step.
        commanded = overlay(provider, bases["acceleration"], acc, previous=acc)
        rid = getattr(commanded, "reference_id", identity(dict(nominal=provider.id)))
        s = bases["acceleration"].grid
        fields = dict(
            stations_m=s.tolist(),
            lateral_m=(bases["lateral"].evaluate(s) @ lat).tolist(),
            velocity_reduction_m2ps2=(bases["velocity"].evaluate(s) @ vel).tolist(),
            acceleration_mps2=(bases["acceleration"].evaluate(s) @ acc).tolist(),
        )
        return ReferenceBundle(
            commanded, rid, provider.id, self.original_id, fields, kinematic_identity(commanded)
        )

    def provider_for(self, provider_id):
        for provider in self._providers.values():
            if provider.id == provider_id:
                provider.validate()
                return provider
        raise ValueError("Unknown nominal provider identity")
