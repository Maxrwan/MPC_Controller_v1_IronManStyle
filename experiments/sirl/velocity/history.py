"""Separate channel units, explicit sequential lineage, and rollback without reinterpretation."""

from pathlib import Path

import numpy as np

from ..history import write
from .reference import validate_mode


class SequentialHistory:
    def __init__(self, root, lateral_basis, velocity_basis, target_identity):
        self.root, self.lateral, self.velocity = Path(root), lateral_basis, velocity_basis
        self.target_identity = target_identity
        self.current, self.weights = None, None

    def record(
        self,
        name,
        lateral,
        velocity,
        parent,
        disposition,
        mode,
        evidence,
        *,
        velocity_basis_id=None,
    ):
        lateral, velocity = self.lateral.weights(lateral), self.velocity.weights(velocity)
        validate_mode(mode, lateral, velocity)
        if velocity_basis_id is not None and velocity_basis_id != self.velocity.id:
            raise ValueError(
                "Basis placement/width/dimension change requires explicit zero reset; no transfer"
            )
        if parent != self.current or disposition not in (
            "retained",
            "rejected",
            "reference_rejected",
        ):
            raise ValueError("Invalid reference lineage or disposition")
        if self.weights is not None:
            changed_lateral = not np.array_equal(lateral, self.weights[0])
            changed_velocity = not np.array_equal(velocity, self.weights[1])
            if changed_lateral and changed_velocity:
                raise ValueError("Unrestricted simultaneous updates are not authorized")
            if disposition == "retained" and not evidence.get("offline_scientific_eligible", False):
                raise ValueError(
                    "Reference admission alone cannot retain a learned scientific iteration"
                )
        elif np.any(velocity):
            raise ValueError(
                "A new velocity configuration starts at zero; import lateral provenance separately"
            )
        write(
            self.root / (name + ".json"),
            dict(
                lateral_basis_id=self.lateral.id,
                velocity_basis_id=self.velocity.id,
                lateral_weights_m=lateral,
                velocity_weights_m2ps2=velocity,
                immutable_target=self.target_identity,
                mode=mode,
                parent=parent,
                disposition=disposition,
                evidence=evidence,
            ),
        )
        if disposition == "retained":
            self.current, self.weights = name, (lateral.copy(), velocity.copy())
