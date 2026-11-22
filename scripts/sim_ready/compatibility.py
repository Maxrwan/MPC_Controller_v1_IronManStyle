"""Linux interface/native compatibility assertions. No optimization is allowed."""

import json
import runpy
from dataclasses import asdict
from pathlib import Path


def verify(root, admission):
    import casadi as ca
    import numpy as np

    from apex.control.mpc.preview import make_preview
    from apex.preintegration.profile import imported_identities
    from apex.sim_ready.composition import compose_levine
    from apex.sim_ready.reference import load_levine, validate_initial_state

    root = Path(root)
    original = ca.nlpsol

    def denied(*args, **kwargs):
        raise RuntimeError("Optimization construction prohibited in compatibility checks")

    class NoSolve:
        def solve(self, *args, **kwargs):
            raise RuntimeError("Optimization prohibited in compatibility checks")

    ca.nlpsol = denied
    try:
        example = runpy.run_path(str(root / "examples/sim_ready/fake_endpoint.py"))
        sequence = example["run"]()
        assert len(sequence["applications"]) == 16
        assert sequence["end_confirmed_by_fake_owner"]
        components = compose_levine(
            root, admission=admission, solver_factory=lambda problem, options: NoSolve()
        )
        track, reference = load_levine(root)
        config = json.loads((root / "configs/sim_ready/levine_local.json").read_text())
        initial = validate_initial_state(
            config["initial_state"], track, reference, components.validator, (0, 0)
        )
        preview = make_preview(
            track, components.parameters, reference, 0, 8, 0.1, racing_reference=reference
        )
        assert preview.values.shape == (11, 9)
        assert np.all(preview.values[3] == 1)
        for s in [0, 10, track.length - 1e-6]:
            np.testing.assert_allclose(
                track.geometry(s), track.geometry(s + track.length), atol=1e-10
            )
        for index, value in [(0, 0.3), (5, 1.8)]:
            wrong = config["initial_state"][:]
            wrong[index] = value
            try:
                validate_initial_state(wrong, track, reference, components.validator, (0, 0))
            except ValueError:
                pass
            else:
                raise AssertionError("Invalid initial speed admitted")
        imported = imported_identities(root, admission.environment)
        return {
            "status": "LINUX_COMPATIBILITY_PASS_NO_OPTIMIZATION",
            "scripted_tvlqr_calls": 31,
            "scripted_applications": 16,
            "original_n8_composition": "PASS_WITH_DENYING_SOLVER",
            "scientific_mpc_config": asdict(components.controller.config),
            "preview_shape": list(preview.values.shape),
            "initial_candidate": initial,
            "source_import_count": len(imported),
            "sequence": sequence,
            "genuine_nmpc_solve": "NOT_RUN",
            "moving_plant": "NOT_RUN",
        }
    finally:
        ca.nlpsol = original
