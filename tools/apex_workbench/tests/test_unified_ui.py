"""Scenario and display boundaries using optimizer-free fixtures."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

from tools.apex_workbench.lap.ui_theme import ASSETS
from tools.apex_workbench.m1_lab import replay, scenario_ui, viewer_assets
from tools.apex_workbench.m1_lab.unified_configuration import default_scenario
from tools.apex_workbench.m1_lab.weights import EXPERIMENT, baseline


def test_scenario_preserves_independent_configuration_and_rejects_edits():
    plant = default_scenario()
    plant["plant_overrides"]["mass"] = 2.2
    controller = baseline(EXPERIMENT)
    controller["nmpc"]["lateral"] = 3.0
    snapshot = scenario_ui.encode(plant, controller, 2.0, True)
    assert scenario_ui.decode(json.dumps(snapshot)) == snapshot
    snapshot["plant_and_execution"]["plant_overrides"]["mass"] = 2.3
    with pytest.raises(ValueError, match="checksum"):
        scenario_ui.decode(json.dumps(snapshot))


def test_scenario_requires_complete_weight_groups():
    plant = default_scenario()
    controller = baseline(EXPERIMENT)
    del controller["nmpc"]["lateral"]
    snapshot = scenario_ui.encode(plant, controller, 1.0, False)
    with pytest.raises(ValueError, match="complete NMPC"):
        scenario_ui.decode(json.dumps(snapshot))


def test_viewer_overlay_preserves_original_assets():
    original = {p.name: sha256(p.read_bytes()).hexdigest() for p in ASSETS.iterdir() if p.is_file()}
    with viewer_assets.build() as output:
        assert "Inspect event in panels" in (Path(output) / "index.html").read_text()
        assert "event_index:s.eventIndex" in (Path(output) / "viewer.mjs").read_text()
        assert (Path(output) / "clock.mjs").read_bytes() == (ASSETS / "clock.mjs").read_bytes()
    assert original == {
        p.name: sha256(p.read_bytes()).hexdigest() for p in ASSETS.iterdir() if p.is_file()
    }


def test_old_m1_native_replay_remains_readable():
    record = replay.history("accepted")
    assert record.states
    assert record.activations[0]["time"] == pytest.approx(0.159461482, abs=1e-9)
