"""Minimal immutable proposal records and explicit retention/rollback state."""

import json
from pathlib import Path


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, allow_nan=False, default=lambda value: value.tolist())
        stream.write("\n")


class History:
    def __init__(self, root, basis_id):
        self.root, self.basis_id = Path(root), basis_id
        self.root.mkdir(parents=True, exist_ok=True)
        self.current = None

    def record(self, name, weights, parent, disposition, evidence, basis_id=None):
        if basis_id is not None and basis_id != self.basis_id:
            raise ValueError("Basis change requires a new zero-weight configuration")
        if parent != self.current:
            raise ValueError("Reference lineage does not match the retained parent")
        if disposition not in ("retained", "rejected", "geometry_rejected"):
            raise ValueError("Unknown scientific disposition")
        write(
            self.root / (name + ".json"),
            dict(
                basis_id=self.basis_id,
                weights_m=weights,
                parent=parent,
                disposition=disposition,
                evidence=evidence,
            ),
        )
        if disposition == "retained":
            self.current = name
