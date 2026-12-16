"""Narrow preparation bridges; existing lateral and velocity learning mathematics are reused."""

from dataclasses import dataclass

from .core import prepare
from .session import ChannelUpdate


@dataclass(frozen=True)
class AccelerationChannel:
    provider: object
    basis: object
    capability: object

    def __call__(self, state, observations, **kwargs):
        if (
            state["basis_ids"]["acceleration"] != self.basis.id
            or state["nominal_provider_id"] != self.provider.id
        ):
            raise ValueError(
                "Acceleration basis/provider changed; rebuild adapter after explicit reset"
            )
        self.provider.validate()
        proposal = prepare(
            self.basis,
            state["weights"]["acceleration"],
            self.provider.envelope(self.basis),
            *observations,
            self.provider.shadow(self.capability),
            reference_id=state["reference_id"],
            **kwargs,
        )
        return ChannelUpdate(proposal.weights, proposal.status, proposal.metrics, proposal.mask)


@dataclass(frozen=True)
class LateralChannel:
    basis: object
    admit_reference: object

    def __call__(self, state, error, **kwargs):
        if self.basis.id != state["basis_ids"]["lateral"]:
            raise ValueError("Lateral basis changed")
        delta = self.basis.increment(error)
        for weights, report in self.basis.bounded_steps(state["weights"]["lateral"], delta):
            try:
                admission = self.admit_reference(weights, state)
                if not admission.get("reference_admitted", False):
                    continue
                return ChannelUpdate(
                    tuple(weights), "PREPARED", dict(bounds=report, admission=admission)
                )
            except ValueError:
                continue
        raise ValueError("Lateral reference admission failed; parent retained")


@dataclass(frozen=True)
class VelocityChannel:
    basis: object
    prepare_reference: object

    def __call__(self, state, observations, **kwargs):
        if self.basis.id != state["basis_ids"]["velocity"]:
            raise ValueError("Velocity basis changed")
        # Callback closes over the existing velocity.prepare artifact/geometry contract.
        _, weights, record = self.prepare_reference(state, observations, **kwargs)
        return ChannelUpdate(
            tuple(weights),
            "NO_OP" if record["status"] == "NO_SPEED_DEMAND_EVIDENCE" else "PREPARED",
            record,
        )
