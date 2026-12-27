"""Targeted regressions for treatment isolation and sampled force mapping."""

import numpy as np
import pytest

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets
from apex.physics_v2.config import load_configuration

from ..cases import StraightChart
from .plant import FINAL, OPEN, SPOOL, make_plant
from .qualify import exact_receipt, wheel_checks


@pytest.fixture
def endpoint():
    vehicle, *_ = load_configuration(installed_assets() / profile.VEHICLE)
    return lambda kind: make_plant(kind, vehicle, StraightChart(), lambda *args, **kwargs: None)


def test_treatments_own_independent_model_parameters(endpoint):
    final = endpoint(FINAL)
    spool = endpoint(SPOOL)
    opened = endpoint(OPEN)
    assert final.model.params.differential.name == opened.model.params.differential.name == "Open"
    assert spool.model.params.differential.name == "Spool"
    assert final.model.params.track_front == final.model.params.track_rear == .182
    assert opened.model.params.track_front == spool.model.params.track_rear == .24
    assert final.model.params.c_kappa == 68.6
    assert opened.model.params.c_kappa == spool.model.params.c_kappa == 120
    assert final.model.params.tyre_front.relax_length == final.model.params.tyre_rear.relax_length == .020
    assert opened.model.params.tyre_front.relax_length == spool.model.params.tyre_rear.relax_length == .045
    with pytest.raises(ValueError, match="Unsupported"):
        endpoint("unknown")


@pytest.mark.parametrize("kind", [OPEN, FINAL])
def test_native_receipt_and_all_off_grid_rk_stages(kind, endpoint):
    plant = endpoint(kind)
    state = plant.reset(np.array([2.63476525459, 0, .556505, 0, 10, 0]))
    first = plant.step(state, (0., 0.), .005)
    native = .005, -.25
    receipt = exact_receipt(plant, native, 5_000_000)
    assert receipt["native_latched"] == dict(delta=.005, a_cmd=-.25)
    plant.step(first, native, .004321123)
    assert plant._last["end_ns"] == 9_321_123
    for substep in plant._last["substeps"]:
        for stage in substep["stages"]:
            wheel_checks(stage, plant.model.params, native)
