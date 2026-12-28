"""Optimizer-free tests of the unified Workbench endpoint and scenario contracts."""

from copy import deepcopy

import pytest

from .higher_fidelity.readback import moment_parts
from .treatments import PHYSICS_MODES, defaults, vehicle_pair
from .unified_configuration import (
    FROZEN_REFERENCE,
    GAMMA_REFERENCE,
    PLANT_IDS,
    V2,
    default_scenario,
    initial_state,
    plant_preset,
    reference_binding,
    v2_plant,
    validate_scenario,
)
from .unified_worker import Endpoint, driver, source_binding
from .weights import EXPERIMENT, baseline


def test_independent_v2_parameters_and_reference_without_slipx(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "slipx", None)
    configuration = baseline(EXPERIMENT)
    configuration["treatments"] = defaults()
    physics = configuration["treatments"]["physics"]
    physics.update(mode=PHYSICS_MODES[2], values={"mass": 2.1})
    scenario = default_scenario(V2) | dict(
        reference_id=GAMMA_REFERENCE, plant_overrides={"mass": 2.2}
    )
    checked = validate_scenario(scenario, configuration)
    reference, _, _ = reference_binding(checked["reference_id"])
    endpoint = v2_plant(configuration, checked["plant_overrides"], reference.track)
    prediction, _, _ = vehicle_pair(physics)

    assert endpoint.parameters.mass == 2.2
    assert prediction.mass == 2.1
    assert plant_preset(V2)["mass"]["value"] == 2
    assert initial_state(checked, reference)[0] == reference.sample(0)["v_ref_mps"]
    assert initial_state(default_scenario(), reference_binding(FROZEN_REFERENCE)[0])[0] == 4.0


def test_reject_invalid_or_incompatible_scenario():
    baseline_config = baseline()
    with pytest.raises(ValueError, match="accepted gamma-1"):
        validate_scenario(
            default_scenario("C2-FINAL") | dict(reference_id=FROZEN_REFERENCE), baseline_config
        )
    with pytest.raises(ValueError, match="six finite"):
        validate_scenario(default_scenario() | dict(initial_state=[4, 0, 0]), baseline_config)
    with pytest.raises(ValueError, match="canonical V2 range"):
        validate_scenario(default_scenario() | dict(plant_overrides={"mass": 0}), baseline_config)

    configuration = baseline(EXPERIMENT)
    configuration["treatments"] = defaults()
    configuration["treatments"]["physics"]["values"]["mass"] = 2.1
    with pytest.raises(ValueError, match="Conflicting V2 plant parameter"):
        validate_scenario(default_scenario() | dict(plant_overrides={"mass": 2.2}), configuration)


@pytest.mark.parametrize("plant_id", PLANT_IDS)
def test_checked_composition_and_preset_restoration(plant_id):
    if plant_id != V2:
        slipx = pytest.importorskip("slipx")
        if not hasattr(slipx.DriveInput, "apex_force_mode"):
            pytest.skip("optional pinned SlipX extension is unavailable")
    scenario = validate_scenario(default_scenario(plant_id), baseline())
    composition = driver(scenario, source_binding())
    assert callable(composition["run"])
    fields = plant_preset(plant_id)
    original = fields["mass"]["value"]
    fields["mass"]["value"] = 100
    assert plant_preset(plant_id)["mass"]["value"] == original


def test_slipx_endpoint_telemetry_and_parameter_mapping():
    slipx = pytest.importorskip("slipx")
    if not hasattr(slipx.DriveInput, "apex_force_mode"):
        pytest.skip("optional pinned SlipX extension is unavailable")
    base = default_scenario("C2-FINAL")
    baseline_config = baseline()
    scenario = deepcopy(base)
    scenario["plant_overrides"] = dict(mass=2.1, c_alpha_r=46.0, lf=0.16, layout="FrontWheelDrive")
    scenario = validate_scenario(scenario, baseline_config)
    reference, _, _ = reference_binding(scenario["reference_id"])
    samples = []
    endpoint = Endpoint(
        scenario,
        baseline_config,
        reference,
        lambda event, **row: samples.append(dict(event=event, **row)),
    )
    register = endpoint.register
    assert register["effective_l2"]["mass"] == 2.1
    assert register["quantities"]["wheelbase_m"] == pytest.approx(0.31)
    assert register["quantities"]["per_tire_slope_n_rad"][1] == 23.0
    assert "axle_demand_fraction" not in register["quantities"]
    assert plant_preset("C2-FINAL")["mass"]["value"] == 2.0

    x = initial_state(scenario, reference)
    held = (0.0, 0.0)
    endpoint.reset(x)
    x = endpoint.step(x, held, 0.005)
    held = (0.005, 0.1)
    endpoint.latch(held, 5_000_000)
    x = endpoint.step(x, held, 0.004321123)
    diagnostics = endpoint.diagnostics(x, held, 9_321_123)

    assert len(samples) == 1
    sample = samples[0]
    stage = sample["stage"]
    assert sample["t"] == 9_321_123
    assert sample["steer_rad"] == [0.005, 0.005, 0.0, 0.0]
    assert sample["requested_body_force_n"] == pytest.approx(0.21)
    assert stage["body_fx"] == pytest.approx(0.21, abs=1e-6)
    assert stage["motion"] == pytest.approx(x[:3], abs=1e-12)
    assert sum(moment_parts(stage, register["quantities"])) == pytest.approx(
        stage["yaw_moment"], abs=1e-10
    )
    assert diagnostics.front_combined_utilization == max(stage["utilization"][:2])
    assert diagnostics.rear_combined_utilization == max(stage["utilization"][2:])

    for overrides in ({"steer_max": 0.3}, {"mass": -1}, {"izz": 0.0001}):
        with pytest.raises(ValueError):
            validate_scenario(base | {"plant_overrides": overrides}, baseline_config)
