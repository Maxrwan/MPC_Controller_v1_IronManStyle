"""Pinned recipient-side Levine loading; the supplied provider is never rewritten."""

import json
import sys
from pathlib import Path

from apex.preintegration.profile import sha

RESOURCE = "resources/sim_ready_v1"


def admit_resources(root):
    root = Path(root).resolve()
    pins = json.loads((root / "configs/sim_ready/resources.json").read_text())
    folder = root / RESOURCE
    found = {
        str(p.relative_to(folder))
        for p in folder.rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
    }
    if found != pins.keys():
        raise ValueError("Supplied resource inventory mismatch")
    for name, digest in pins.items():
        path = folder / name
        if path.is_symlink() or not path.resolve().is_relative_to(folder) or sha(path) != digest:
            raise ValueError("Supplied resource changed: " + name)
    return pins


def load_levine(root):
    root = Path(root).resolve()
    pins = admit_resources(root)
    folder = root / RESOURCE / "LEVINE_DATA_EXPORT"
    provider = folder / "python"
    namespaces = ("planning_adapter", "apex_track", "t5_reference")
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] in namespaces:
            path = Path(module.__file__).resolve()
            if not path.is_relative_to(provider):
                raise ValueError("Foreign Levine provider already imported: " + name)
    if str(provider) not in sys.path:
        sys.path.insert(0, str(provider))
    from planning_adapter.reference import MPCReferenceAdapter
    from planning_adapter.track import ApexTrackAdapter

    track = ApexTrackAdapter.from_yaml(folder / "track/track.yaml")
    reference = MPCReferenceAdapter(folder / "reference", track)
    for name, module in tuple(sys.modules.items()):
        if name.split(".")[0] in namespaces:
            path = Path(module.__file__).resolve()
            if not path.is_relative_to(provider):
                raise ValueError("Foreign Levine module: " + name)
            if sha(path) != pins[str(path.relative_to(root / RESOURCE))]:
                raise ValueError("Loaded Levine source mismatch: " + name)
    if abs(track.length - 62.77379646790066) > 1e-10:
        raise ValueError("Levine track period mismatch")
    return track, reference


def validate_initial_state(state, track, reference, validator, actual_input):
    """Validate an explicit synthetic state, not the incompatible Gym spawn."""
    from apex.state import state_vector

    x = state_vector(state)
    if x[0] < 0.5 or x[0] > 6 or x[4] < 0:
        raise ValueError("Initial state outside forward model/progress domain")
    validator(x, actual_input)
    sample = track.sample(x[4] % track.length)
    if not -sample.right_width + 0.08 <= x[5] <= sample.left_width - 0.08:
        raise ValueError("Initial state outside original 0.08 m tracker corridor")
    ref = reference.sample(x[4])
    from apex.coordinates.angles import wrap_angle

    if abs(x[5] - ref["e_y_ref_m"]) > 0.15 or abs(wrap_angle(x[3] - ref["e_psi_ref_rad"])) > 0.20:
        raise ValueError("Initial alignment exceeds original handoff envelope")
    return tuple(x)
