"""Offline reference identities, heading semantics and unchanged Planning speed."""

import json
from dataclasses import replace

import numpy as np
import pytest

from apex.control.mpc.preview import make_preview
from apex.physics_v2.reference import load_cache, preprocess
from apex.physics_v2.tire import TirePhysicsV2


class CircleReference:
    """Exact test-only Planning geometry, constant body-vx, no inferred tire data."""

    def __init__(self, track):
        import pandas as pd

        self.track, self.length = track, track.length
        self.manifest = {"speed_semantics": "body_longitudinal_mps", "track_sha256": "test-circle"}
        self.frame = pd.DataFrame({"s": [0, self.length], "vx": [2.0, 2.0]})
        self.splines = {"v_ref_mps": lambda s, nu=0: 2.0 if nu == 0 else 0.0}

    def sample(self, s):
        return dict(
            v_ref_mps=2.0, kappa_ref_1pm=0.2, e_y_ref_m=0.0, e_psi_ref_rad=0.0, a_ref_mps2=0.0
        )

    def __call__(self, s):
        return 2.0


def test_offline_trim_heading_seam_and_cache(dynamic_vehicle, analytic_circle, tmp_path):
    p = replace(dynamic_vehicle, maximum_steering_rate=1.0)
    source = CircleReference(analytic_circle)
    ref = preprocess(source, p)
    assert ref.payload["mathematical_gate_pass"]
    assert ref.payload["defect_ratio"] < 0.01
    sample = ref.sample(1.0)
    assert sample["v_ref_mps"] == source.sample(1.0)["v_ref_mps"]
    assert sample["e_psi_ref_rad"] + sample["beta_ref_rad"] == pytest.approx(0.0, abs=1e-12)
    np.testing.assert_allclose(ref.spline(0), ref.spline(ref.length), atol=1e-12)
    np.testing.assert_allclose(ref.spline(0, 1), ref.spline(ref.length, 1), atol=1e-12)
    preview = make_preview(analytic_circle, p, ref, 1, 8, 0.1, racing_reference=ref)
    assert preview.values[4, 0] == sample["vy_ref_mps"]
    assert preview.values[8, 0] == sample["e_psi_ref_rad"]
    path = tmp_path / "cache.json"
    ref.save(path)
    assert load_cache(path, source, p, TirePhysicsV2()).sample(1) == sample
    with pytest.raises(ValueError, match="Stale"):
        load_cache(path, source, replace(p, mass=2.1), TirePhysicsV2())
    with pytest.raises(ValueError, match="Stale"):
        load_cache(path, source, p, TirePhysicsV2(front_shape=1.4))
    corrupt = json.loads(path.read_text())
    corrupt["values"][0][0] += 0.1
    path.write_text(json.dumps(corrupt))
    with pytest.raises(ValueError, match="Corrupt"):
        load_cache(path, source, p, TirePhysicsV2())


def test_ambiguous_speed_refused(dynamic_vehicle, analytic_circle):
    source = CircleReference(analytic_circle)
    source.manifest["speed_semantics"] = "path_speed_mps"
    with pytest.raises(ValueError, match="speed semantics"):
        preprocess(source, dynamic_vehicle)


def test_legacy_preview_arithmetic_preserved(dynamic_vehicle, analytic_circle):
    source = CircleReference(analytic_circle)
    preview = make_preview(
        analytic_circle, dynamic_vehicle, source, 1.0, 8, 0.1, racing_reference=source
    )
    expected, s = [], 1.0
    for _ in range(9):
        expected.append(s)
        ref, g = source.sample(s), analytic_circle.sample(s)
        s += (
            0.1
            * ref["v_ref_mps"]
            * np.cos(ref["e_psi_ref_rad"])
            / (1 - g.curvature * ref["e_y_ref_m"])
        )
    assert np.array_equal(preview.progress, expected)
