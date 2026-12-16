"""Optional SIRL adapter. It exports advisory references and owns no Control authority."""

from hashlib import sha256
from pathlib import Path

import numpy as np

from . import profile
from ._sirl.acceleration.adapters import NominalProvider
from ._sirl.acceleration.channels import AccelerationChannel, LateralChannel, VelocityChannel
from ._sirl.acceleration.reference import overlay
from ._sirl.acceleration.session import LearningSession, ReferenceBundle
from ._sirl.config import identity
from ._sirl.reference import build_reference, package_identity
from ._sirl.velocity.reference import build as build_velocity

SPECIFICATION = "bb71ae914879b7be3d3b3ca3460f1a9fe5c59ee4"


def controller_identity():
    root = Path(__file__).parent
    sources = {
        p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*.py"))
    }
    return identity(dict(specification=SPECIFICATION, profile=profile.PROFILE, sources=sources))


class AdvisoryChannels:
    def __init__(self, nominal, folder, bases, geometry_capability):
        self.nominal, self.folder = nominal, Path(folder)
        self._package = package_identity(self.folder)
        self.controller_id = controller_identity()
        self._bases, self.capability = dict(bases), geometry_capability
        self.reset()

    def provider(self):
        if self._provider is None:
            self._provider = NominalProvider(
                self.nominal,
                "v2_geometric",
                (profile.LOWER[1], profile.UPPER[1]),
                self.controller_id,
                geometry_capability=self.capability,
            )
        self._provider.validate()
        return self._provider

    def reset(self):
        """Invalidate every channel and checkpoint at the Control epoch boundary."""
        self._provider = None
        original_id = identity(dict(profile=profile.PROFILE, source=self._package))
        self._lifecycle = LearningSession(
            self.nominal,
            original_id,
            self.controller_id,
            self._bases,
            None,
            {},
            disabled_bundle=ReferenceBundle(
                self.nominal,
                original_id,
                original_id,
                original_id,
            ),
        )

    def state(self):
        return self._lifecycle.state()

    def references(self):
        return self._lifecycle.references()

    def freeze(self, channel, frozen=True):
        self._lifecycle.freeze(channel, frozen)

    def rollback(self):
        self._lifecycle.rollback()

    def reset_channel(self, channel):
        self._lifecycle.reset(channel)

    def save_checkpoint(self, path):
        self._lifecycle.save_checkpoint(path)

    def restore_checkpoint(self, path):
        self._lifecycle.restore_checkpoint(path)

    def prepare_update(self, channel, *args, **kwargs):
        return self._lifecycle.prepare_update(channel, *args, **kwargs)

    def bind_channel_interfaces(self, *, lateral_admission, velocity_preparation):
        """Bind actual research interfaces to the disabled advisory lifecycle."""
        interfaces = {
            "lateral": LateralChannel(self._bases["lateral"], lateral_admission),
            "velocity": VelocityChannel(self._bases["velocity"], velocity_preparation),
            "acceleration": AccelerationChannel(
                self.provider(),
                self._bases["acceleration"],
                self.capability,
            ),
        }

        for channel, adapter in interfaces.items():
            self._lifecycle.register_preparer(channel, adapter)
        return tuple(interfaces)

    def export(self, channel, coefficients, *, provider_id, basis_id, output=None):
        """Admit supplied offline coefficients and export a detached advisory reference."""
        if package_identity(self.folder) != self._package:
            raise ValueError("Nominal package changed")
        provider, basis = self.provider(), self._bases[channel]
        if provider.id != provider_id or basis.id != basis_id:
            raise ValueError("Advisory provider or basis identity changed")
        weights = basis.weights(coefficients)
        if not np.any(weights):
            return self.nominal
        if channel == "acceleration":
            return overlay(provider, basis, weights)
        if output is None:
            raise ValueError("Supply a separate offline export directory")
        output = Path(output).resolve()
        if output == self.folder.resolve() or self.folder.resolve() in output.parents:
            raise ValueError("Advisory export requires a separate directory")
        if channel == "lateral":
            reference, _ = build_reference(
                self.folder,
                output,
                self.nominal,
                profile.TRACK_HASH,
                basis,
                weights,
            )
        else:
            lateral = self._bases["lateral"]
            reference, _ = build_velocity(
                self.folder,
                output,
                self.nominal,
                profile.TRACK_HASH,
                lateral,
                np.zeros(lateral.count),
                basis,
                weights,
                self.capability,
                mode="velocity_only",
            )
        return reference
