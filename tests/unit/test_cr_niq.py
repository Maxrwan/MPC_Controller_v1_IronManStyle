import numpy as np
import pytest

from apex.models.vehicle.parameters import VehicleParameters
from experiments.cr_niq.metrics import aligned, contrast, recovery
from experiments.cr_niq.run import budget, trigger
from experiments.cr_niq.trial import observe, plant_parameters


def test_measurement_detached():
    truth = np.zeros(6)
    assert np.array_equal(observe(truth, 1.995, True), truth)
    assert np.array_equal(observe(truth, 2, True), [0, 0, 0, 0.01, 0, 0.01])
    assert not truth.any()
    assert not np.shares_memory(truth, observe(truth, 3, False))


def test_perturbation_preserves_geometry_and_radius():
    p = VehicleParameters(
        "fixture",
        mass=2,
        yaw_inertia=1,
        lf=0.2,
        lr=0.2,
        wheelbase=0.4,
        tire_road_friction_coefficient=1,
        front_cornering_stiffness=20,
        rear_cornering_stiffness=20,
    )
    q = plant_parameters(p, False, 0.05)
    assert q.mass / q.yaw_inertia == 2 and q.wheelbase == p.wheelbase
    assert q.front_cornering_stiffness == q.rear_cornering_stiffness == 19
    assert p.mass == 2 and p.front_cornering_stiffness == 20
    assert plant_parameters(p, True, 0).tire_road_friction_coefficient == 0.9


def test_claim_guards():
    assert budget({}, "NA") == 135
    with pytest.raises(ValueError):
        budget({"NA": {}}, "NA")
    with pytest.raises(ValueError):
        budget({"NA": {"wall_s": 540}}, "FA")
    with pytest.raises(KeyError):
        budget({"NA": {}}, "EA")


def test_impulse_selects_off_tick():
    candidates = [
        dict(time=t, s_abs=s, front_utilization=u, rear_utilization=0.1)
        for t, s, u in [(4, 21.7895, 0.2), (4.005, 21.79, 0.96), (4.015, 21.8, 0.5)]
    ]
    r = trigger(candidates, "D")
    assert r["time"] == 4.015 and r["offset"] == [0, 0, 0, 0, 0, -0.025]


def test_no_extrapolation_and_margin_direction():
    with pytest.raises(ValueError):
        aligned([1, 2], np.ones((2, 1)), [1, 3])
    assert contrast(0.05, 0.061, 0.01)["margin"] < 0


def test_whole_dwell_and_censoring():
    t = np.arange(401) * 0.005
    a = np.zeros((401, 3))
    a[:340, 1] = 0.021
    assert recovery(t, a)["start"] == pytest.approx(1.7)
    a[340, 0] = 0.011
    assert recovery(t, a)["start"] is None
    assert not recovery(t[:60], a[:60])["covered"]
