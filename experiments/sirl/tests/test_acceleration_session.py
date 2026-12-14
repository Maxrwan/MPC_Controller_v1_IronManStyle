from dataclasses import replace

import numpy as np
import pytest

from experiments.sirl.acceleration.adapters import NominalProvider
from experiments.sirl.acceleration.channels import (
    AccelerationChannel,
    LateralChannel,
    VelocityChannel,
)
from experiments.sirl.acceleration.config import AccelerationBasis, AccelerationConfig
from experiments.sirl.acceleration.integration import ReferenceComposer
from experiments.sirl.acceleration.session import ChannelUpdate, Evaluation, LearningSession
from experiments.sirl.basis import PeriodicBasis
from experiments.sirl.tests.acceleration_fixtures import FlatReference, observations
from experiments.sirl.velocity.config import VelocityBasis
from experiments.sirl.w2a.config import capability


def fixture():
    ref = FlatReference()
    bases = {
        "lateral": PeriodicBasis(12),
        "velocity": VelocityBasis(12),
        "acceleration": AccelerationBasis(12),
    }

    def lat(parent, w, b):
        copy = FlatReference()
        copy.splines["e_y_ref_m"].c[-1, :] = float(np.mean(w))
        return copy

    def vel(parent, w, b):
        copy = FlatReference()
        copy.splines["v_ref_mps"].c[-1, :] = float(np.sqrt(4 - np.mean(w)))
        return copy

    composer = ReferenceComposer(
        ref, "original", lambda p: NominalProvider(p, "legacy", (-3, 2), "controller"), lat, vel
    )
    s = LearningSession(ref, "original", "controller", bases, composer, {})
    return s, bases, composer


def evidence(s, p, retain=True):
    return Evaluation(
        retain, "controller", p["reference_id"], ("r1", "r2"), True, True, {"fixture": True}
    )


def test_prepare_evaluate_freeze_enable_reset_rollback_and_reference_lineage():
    s, b, c = fixture()
    original = s.references()[1]
    s.register_preparer(
        "acceleration",
        lambda state, obs: ChannelUpdate(
            tuple(np.full(b["acceleration"].count, -0.02)), "PREPARED", {"fixture": True}, (True,)
        ),
    )
    p = s.prepare_update("acceleration", observations=("validated-fixture",))
    assert s.references()[1] is original and s.observations(p["update_id"]) == (
        "validated-fixture",
    )
    assert not s.evaluate_update(p["update_id"], evidence(s, p, False))["retained"]
    p = s.prepare_update("acceleration")
    assert s.evaluate_update(p["update_id"], evidence(s, p))["retained"]
    assert s.fields()["acceleration_mps2"][0] == pytest.approx(-0.02)
    s.freeze("acceleration")
    with pytest.raises(ValueError):
        s.prepare_update("acceleration")
    s.enable("acceleration", False)
    assert s.fields()["acceleration_mps2"] == [0.0] * len(b["acceleration"].grid)
    assert s.state()["weights"]["acceleration"][0] == -0.02
    s.rollback()
    assert s.state()["enabled"]["acceleration"]
    s.freeze("acceleration", False)
    s.reset("acceleration")
    assert s.references()[1] is original
    assert any(r["action"] == "retained" for r in s.history())
    assert all(r["controller_id"] == "controller" for r in s.history())


def test_channel_vectors_do_not_mix_and_base_changes_require_explicit_acceleration_reset():
    s, b, c = fixture()
    for channel in ["lateral", "velocity", "acceleration"]:
        s.enable(channel, False)
        assert not s.state()["enabled"][channel]
        s.enable(channel, True)
    s.register_preparer(
        "acceleration",
        lambda state, obs: ChannelUpdate(
            tuple(np.full(b["acceleration"].count, -0.02)), "PREPARED", {}
        ),
    )
    p = s.prepare_update("acceleration")
    s.evaluate_update(p["update_id"], evidence(s, p))
    s.register_preparer(
        "velocity",
        lambda state, obs: ChannelUpdate(tuple(np.full(b["velocity"].count, 0.03)), "PREPARED", {}),
    )
    assert s.prepare_update("velocity")["status"] == "REJECTED"
    assert not any(s.state()["weights"]["velocity"])
    s.reset("acceleration")
    p = s.prepare_update("velocity")
    assert s.evaluate_update(p["update_id"], evidence(s, p))["retained"]
    assert not any(s.state()["weights"]["lateral"]) and not any(
        s.state()["weights"]["acceleration"]
    )
    new = AccelerationBasis(12, replace(AccelerationConfig(), knot_spacing_m=1))
    s.reset("acceleration", new)
    assert len(s.state()["weights"]["acceleration"]) == new.count
    assert s.state()["basis_ids"]["acceleration"] == new.id


def test_diagnostic_probe_never_retained_and_admission_failure_keeps_parent():
    s, b, c = fixture()
    before = s.state()
    s.register_preparer(
        "acceleration",
        lambda state, obs: ChannelUpdate(
            tuple(np.full(b["acceleration"].count, -0.01)), "PREPARED", {}, diagnostic_only=True
        ),
    )
    p = s.prepare_update("acceleration")
    assert not s.evaluate_update(p["update_id"], evidence(s, p))["retained"]
    s.register_preparer(
        "acceleration",
        lambda state, obs: ChannelUpdate(
            tuple(np.full(b["acceleration"].count, 0.01)), "PREPARED", {}
        ),
    )
    assert s.prepare_update("acceleration")["status"] == "REJECTED"
    assert s.state()["reference_id"] == before["reference_id"]


def test_existing_lateral_velocity_bridge_and_noop_observation_access():
    s, b, c = fixture()
    lateral = LateralChannel(b["lateral"], lambda weights, state: {"reference_admitted": True})
    s.register_preparer("lateral", lateral)
    p = s.prepare_update("lateral", np.full(len(b["lateral"].grid), 0.01))
    assert p["status"] == "PREPARED" and max(p["weights"]) < 0
    velocity = VelocityChannel(
        b["velocity"],
        lambda state, obs: (
            None,
            np.zeros(b["velocity"].count),
            {"status": "NO_SPEED_DEMAND_EVIDENCE"},
        ),
    )
    s.register_preparer("velocity", velocity)
    assert s.prepare_update("velocity")["status"] == "NO_OP"
    provider = c.provider_for(s.state()["nominal_provider_id"])
    # Full end-to-end acceleration path uses the existing constrained shadow QP.
    s.register_preparer(
        "acceleration", AccelerationChannel(provider, b["acceleration"], capability())
    )
    # FlatReference has no physical track geometry: no-demand behavior does not need a shadow
    # geometry factory. Active shadow fitting is tested directly in analytic math fixtures.
    from experiments.sirl.tests.acceleration_fixtures import shadow

    provider.shadow = lambda cap: shadow(b["acceleration"])
    laps = observations(b["acceleration"], s.state()["reference_id"])
    p = s.prepare_update("acceleration", laps)
    assert p["status"] == "PREPARED" and any(p["mask"])
    assert s.observations(p["update_id"])[0].provenance.validated


def test_checkpoint_reconstruction_and_controller_identity_are_explicit(tmp_path):
    s, b, c = fixture()
    s.register_preparer(
        "acceleration",
        lambda state, obs: ChannelUpdate(
            tuple(np.full(b["acceleration"].count, -0.02)), "PREPARED", {}
        ),
    )
    p = s.prepare_update("acceleration")
    s.evaluate_update(p["update_id"], evidence(s, p))
    s.freeze("acceleration")
    saved = s.state()
    file = tmp_path / "weights.json"
    s.save_checkpoint(file)
    np.testing.assert_allclose(
        s.basis_contributions("acceleration").sum(axis=1), s.fields()["acceleration_mps2"]
    )
    s.freeze("acceleration", False)
    s.reset("acceleration")
    s.restore_checkpoint(file)
    assert s.state() == saved
    assert s.history()[-1]["frozen"] == saved["frozen"]
    import json

    data = json.loads(file.read_text())
    data["state"]["controller_id"] = "changed_controller"
    other = tmp_path / "foreign.json"
    other.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="identity"):
        s.restore_checkpoint(other)
