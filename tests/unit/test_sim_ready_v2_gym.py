"""Upstream actuator algebra/metadata tests. No optimizer or vehicle motion."""

import copy
import json
import math
from pathlib import Path

import pytest

from apex.sim_ready.v2.gym_adapter import (
    GymProfile,
    UpstreamGymAdapter,
    interval_native_equivalent,
    translated_application_record,
    verify_upstream_source,
)
from apex.sim_ready.v2.gym_conversion import (
    SteeringTargetBuffer,
    beta_affine,
    constrained_steering,
    inverse_forward_pid,
    native_effect_of_scalar,
    pid_request,
    scalar_acceleration_for_native,
)
from apex.sim_ready.v2.wire import InterfaceError

ROOT = Path(__file__).resolve().parents[2]
MESSAGE = json.loads(
    (ROOT / "configs/sim_ready/v2/corrective/upstream_reference_profile.json").read_text()
)
SOURCE = ROOT / "resources/sim_ready_v2/upstream_f1tenth" / MESSAGE["upstream_revision"]


@pytest.fixture
def profile():
    return GymProfile.from_message(copy.deepcopy(MESSAGE))


def observation(speed=1.0, beta=0.0, yaw=0.0, angle=0.0, delayed=None):
    value = {
        "schema": "apex.gym.actuator-observation/1",
        "time": 0.0,
        "event_time": 0.0,
        "clock_id": "actuator-fixture-clock",
        "sample_id": 0,
        "frame_id": "cg_body",
        "origin": "upstream_high_speed_cg",
        "scalar_speed_mps": speed,
        "beta_rad": beta,
        "yaw_rate_radps": yaw,
        "physical_steering_rad": angle,
        "provenance": "SCRIPTED_ACTUATOR_PRESTATE_ONLY",
        "role": "actuator_conversion_only",
    }
    if delayed is not None:
        value["post_buffer_steering_target_rad"] = delayed
    return value


@pytest.mark.parametrize("acceleration", [-3.0, -0.5, 0.0, 0.5, 2.0])
def test_forward_pid_inverse_and_native_straight_semantics(profile, acceleration):
    target, record = inverse_forward_pid(1.0, acceleration, profile.parameters)
    actual, _ = pid_request(target, 0.0, 1.0, 0.0, profile.parameters)
    assert actual == pytest.approx(acceleration, abs=1e-14)
    adapter = UpstreamGymAdapter(profile)
    result = adapter.preview({"delta": 0.0, "a_cmd": acceleration}, observation())
    assert result["gym_action"][1] == target
    assert result["instantaneous_predicted_native_equivalent_mps2"] == pytest.approx(
        acceleration, abs=1e-14
    )
    assert record["inverse_branch_gain"] == pytest.approx(4.755 if acceleration > 0 else 19.02)


def test_naive_velocity_integrator_is_not_pid_inverse(profile):
    desired = 0.5
    naive = 1 + desired * 0.01
    realized, _ = pid_request(naive, 0.0, 1.0, 0.0, profile.parameters)
    assert realized == pytest.approx(0.023775)
    assert realized != pytest.approx(desired)


@pytest.mark.parametrize(
    "beta,yaw,angle", [(0.03, 0.2, 0.1), (-0.03, -0.2, -0.1), (0.1, 0.1, 0.05)]
)
def test_body_force_scalar_affine_mapping(profile, beta, yaw, angle):
    scalar, _ = scalar_acceleration_for_native(0.5, 1.0, beta, yaw, angle, profile.parameters)
    effect = native_effect_of_scalar(scalar, 1.0, beta, yaw, angle, profile.parameters)
    assert effect == pytest.approx(0.5, abs=1e-14)
    b0, b1 = beta_affine(1.0, beta, yaw, angle, profile.parameters)
    assert math.isfinite(b0 + b1 * scalar)
    result = UpstreamGymAdapter(profile).preview(
        {"delta": 0.1, "a_cmd": 0.5}, observation(1.0, beta, yaw, angle)
    )
    assert result["scalar_mapping"]["vy"] == pytest.approx(math.sin(beta))
    assert result["physical_steering_observed_rad"] == angle


@pytest.mark.parametrize(
    "speed,beta", [(0.0, 0.0), (-1.0, 0.0), (0.49, 0.0), (0.5, 0.1), (1.0, math.pi)]
)
def test_unsupported_state_domains(profile, speed, beta):
    with pytest.raises(InterfaceError):
        UpstreamGymAdapter(profile).preview({"delta": 0.0, "a_cmd": 0.0}, observation(speed, beta))


def test_saturation_and_explicit_speed_cap(profile):
    target, record = inverse_forward_pid(20.0, 2.0, profile.parameters)
    assert target == 20 and record["target_saturated"]
    _, record = inverse_forward_pid(10.0, 100.0, profile.parameters)
    assert record["acceleration_saturated"] and record[
        "expected_constrained_acceleration"
    ] == pytest.approx(9.51 * 7.319 / 10)
    message = copy.deepcopy(MESSAGE)
    message["external_speed_cap_mps"] = 1.0
    capped = GymProfile.from_message(message)
    value = UpstreamGymAdapter(capped).preview({"delta": 0.0, "a_cmd": 0.5}, observation())
    assert value["gym_action"][1] == 1 and value["longitudinal_prediction"]["target_saturated"]
    assert value["instantaneous_predicted_native_equivalent_mps2"] == 0
    assert profile.speed_cap is None


def test_configured_gains_are_derived_not_hardcoded(profile):
    message = copy.deepcopy(MESSAGE)
    message["parameters"]["a_max"] = 4.0
    message["parameters"]["v_max"] = 8.0
    other = GymProfile.from_message(message)
    target, result = inverse_forward_pid(1.0, 1.0, other.parameters)
    assert result["inverse_branch_gain"] == 5 and target == 1.2
    assert profile.parameters["a_max"] == 9.51


@pytest.mark.parametrize(
    "fault", ["missing", "zero_gain", "bool", "nan", "version", "target_claim", "semantics"]
)
def test_bad_profile_rejected(fault):
    value = copy.deepcopy(MESSAGE)
    if fault == "missing":
        del value["parameters"]["a_max"]
    if fault == "zero_gain":
        value["parameters"]["a_max"] = 0
    if fault == "bool":
        value["parameters"]["a_max"] = True
    if fault == "nan":
        value["parameters"]["a_max"] = float("nan")
    if fault == "version":
        value["upstream_revision"] = "newer-fork"
    if fault == "target_claim":
        value["target_implementation_confirmed"] = True
    if fault == "semantics":
        value["origin_semantics"] = "modifiedCGblend"
    with pytest.raises(InterfaceError):
        GymProfile.from_message(value)


def test_profile_owned_and_direct_constructor_guarded(profile):
    params = profile.parameters
    params["m"] = 999
    assert profile.parameters["m"] == 3.74
    with pytest.raises(InterfaceError):
        GymProfile("bad", (("a_max", 1),), 0.01, "RK4", None, "SCRIPTED")
    assert profile.parameter_origin == MESSAGE["parameter_origin"]


def test_steering_queue_reset_and_rate_behavior(profile):
    queue = SteeringTargetBuffer(2)
    assert [queue.update(x) for x in [0.1, 0.2, 0.3, -0.1]] == [0.0, 0.0, 0.1, 0.2]
    queue.reset()
    queue.update(0.0)  # Exact Env reset consumes one zero-action update.
    assert queue.targets == (0.0,)
    assert [queue.update(x) for x in [0.1, 0.2, 0.3]] == [0.0, 0.0, 0.1]
    p = profile.parameters
    assert pid_request(1.0, 1e-4, 1.0, 0.0, p)[1] == 0
    assert pid_request(1.0, 1.0001e-4, 1.0, 0.0, p)[1] == 3.2
    assert pid_request(1.0, -0.1, 1.0, 0.0, p)[1] == -3.2
    assert constrained_steering(p["s_max"], 3.2, p) == 0
    assert constrained_steering(p["s_min"], -3.2, p) == 0
    angle = 0.384
    values = []
    for _ in range(4):
        _, rate = pid_request(1.0, 0.4, 1.0, angle, p)
        angle += 0.01 * constrained_steering(angle, rate, p)
        values.append(angle)
    assert values == pytest.approx([0.416, 0.384, 0.416, 0.384])


def test_source_pins_and_public_observation_insufficiency(profile, tmp_path):
    assert verify_upstream_source(SOURCE)["revision"] == MESSAGE["upstream_revision"]
    with pytest.raises(InterfaceError):
        UpstreamGymAdapter(profile).preview(
            {"delta": 0.0, "a_cmd": 0.0}, {"linear_vels_x": 1.0, "linear_vels_y": 0.0}
        )
    with pytest.raises((InterfaceError, FileNotFoundError)):
        verify_upstream_source(tmp_path)


def test_apply_never_calls_endpoint_or_emits_native_ack(profile):
    class ForbiddenEndpoint:
        def latch(self, *args, **kwargs):
            pytest.fail("Unsupported endpoint must not be called")

    output = {
        "status": "VALID_NOMINAL",
        "stage": "application_checked",
        "session": "test",
        "endpoint_id": "test",
        "proposal_id": 1,
        "application_id": 2,
        "time": 0.0,
        "command": {"delta": 0.1, "a_cmd": 0.5},
    }
    adapter = UpstreamGymAdapter(profile)
    result = adapter.apply(output, observation(), endpoint=ForbiddenEndpoint())
    assert result["status"] == "INCOMPATIBLE_TRANSLATED_INPUT_HISTORY"
    assert result["command"] is None and "native_latched" not in result
    conversion = result["candidate"]
    report = translated_application_record(
        output, conversion, conversion["gym_action"], provenance="SCRIPTED_ACCEPTANCE"
    )
    assert not report["input_history_eligible"] and "native_latched" not in report


def test_interval_reconstruction_is_retrospective_only():
    result = interval_native_equivalent(
        [
            {"time": 0.0, "vx": 1.0, "vy": 0.1, "r": 0.2},
            {"time": 0.01, "vx": 1.0052, "vy": 0.1, "r": 0.2},
        ],
        provenance="SCRIPTED_BOUNDARIES",
    )
    assert result["a_equiv_mps2"] == pytest.approx(0.5)
    assert (
        result["interval_duration"] == 0.01
        and result["status"] == "RETROSPECTIVE_DIAGNOSTIC_NOT_ACK"
    )
    assert result["native_latched"] is None and not result["measured_tire_force"]
    with pytest.raises(InterfaceError):
        interval_native_equivalent([], provenance="SCRIPTED")


def test_characterization_cannot_forge_target_qualification(profile):
    adapter = UpstreamGymAdapter(profile, source_root=SOURCE)
    assert adapter.qualification == "UPSTREAM_CANDIDATE_CONVERSION"
    with pytest.raises(InterfaceError, match="CHARACTERIZATION"):
        UpstreamGymAdapter(
            profile,
            source_root=SOURCE,
            characterization={"status": "PASS_UPSTREAM_FUNCTION_CHARACTERIZATION"},
        )


def test_report_records_actual_accepted_targets_without_changing_native(profile):
    output = {
        "status": "VALID_NOMINAL",
        "stage": "application_checked",
        "session": "test",
        "endpoint_id": "test",
        "proposal_id": 1,
        "application_id": 2,
        "time": 0.0,
        "command": {"delta": 0.1, "a_cmd": 0.5},
    }
    conversion = UpstreamGymAdapter(profile).preview(output["command"], observation())
    report = translated_application_record(
        output,
        conversion,
        [0.08, 1.0],
        provenance="SCRIPTED_TARGET_ACCEPTANCE",
        observations={
            "physical_steering_rad": 0.03,
            "source": "SCRIPTED_INSTANTANEOUS_OBSERVATION",
        },
    )
    assert report["target_modified"] and report["accepted_action"] == [0.08, 1.0]
    assert report["requested_native"] == output["command"]
    assert report["observations"]["physical_steering_rad"] == 0.03
    assert report["disposition"] == "TARGET_ACCEPTANCE_ONLY_NOT_NATIVE_ACK"


def test_singular_body_scalar_inverse_is_rejected(profile):
    p = profile.parameters
    speed, beta, angle = 1.0, 0.2, 0.1
    _, b1_zero = beta_affine(speed, beta, 0.0, angle, p)
    _, b1_one = beta_affine(speed, beta, 1.0, angle, p)
    required = math.cos(beta) / (speed * math.sin(beta))
    singular_yaw = (required - b1_zero) / (b1_one - b1_zero)
    with pytest.raises(InterfaceError, match="GYM_SCALAR_INVERSE_SINGULAR"):
        scalar_acceleration_for_native(0.5, speed, beta, singular_yaw, angle, p)


@pytest.mark.parametrize(
    "field", ["conversion_source_sha256", "adapter_source_sha256", "profile_sha256"]
)
def test_source_verified_status_rejects_mismatched_identity(profile, field):
    # Scripted receipt metadata only: the separate real function run supplies numerical evidence.
    import hashlib

    from apex.sim_ready.v2.gym_adapter import KNOWN_HASHES, UPSTREAM

    receipt = {
        "status": "PASS_UPSTREAM_FUNCTION_CHARACTERIZATION",
        "upstream_revision": UPSTREAM,
        "conversion_source_sha256": hashlib.sha256(
            (ROOT / "src/apex/sim_ready/v2/gym_conversion.py").read_bytes()
        ).hexdigest(),
        "adapter_source_sha256": hashlib.sha256(
            (ROOT / "src/apex/sim_ready/v2/gym_adapter.py").read_bytes()
        ).hexdigest(),
        "source_files": dict(KNOWN_HASHES),
        "plant_stepped": False,
        "all_checks_passed": True,
        "profile_sha256": profile.sha256,
    }
    adapter = UpstreamGymAdapter(profile, source_root=SOURCE, characterization=receipt)
    assert adapter.qualification == "UPSTREAM_SOURCE_VERIFIED_CONVERSION"
    receipt[field] = "0" * 64
    with pytest.raises(InterfaceError, match="CHARACTERIZATION_IDENTITY"):
        UpstreamGymAdapter(profile, source_root=SOURCE, characterization=receipt)
