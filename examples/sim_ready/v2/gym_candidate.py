"""Runnable noncommanding upstream adapter example; no endpoint, optimizer or plant."""

import argparse
import json
from pathlib import Path

from apex.sim_ready.v2.gym_adapter import (
    GymProfile,
    UpstreamGymAdapter,
    interval_native_equivalent,
    translated_application_record,
)

ROOT = Path(__file__).resolve().parents[3]


def run(output, characterization=None):
    message = json.loads(
        (ROOT / "configs/sim_ready/v2/corrective/upstream_reference_profile.json").read_text()
    )
    profile = GymProfile.from_message(message)
    receipt = None if characterization is None else json.loads(Path(characterization).read_text())
    adapter = UpstreamGymAdapter(
        profile,
        source_root=ROOT / "resources/sim_ready_v2/upstream_f1tenth" / message["upstream_revision"],
        characterization=receipt,
    )
    observation = {
        "schema": "apex.gym.actuator-observation/1",
        "time": 0.0,
        "event_time": 0.0,
        "clock_id": "example-actuator-clock",
        "sample_id": 0,
        "frame_id": "cg_body",
        "origin": "upstream_high_speed_cg",
        "scalar_speed_mps": 1.0,
        "beta_rad": 0.03,
        "yaw_rate_radps": 0.2,
        "physical_steering_rad": 0.1,
        "provenance": "SCRIPTED_NONDRIVING_EXAMPLE",
        "role": "actuator_conversion_only",
    }
    checked = {
        "status": "VALID_NOMINAL",
        "stage": "application_checked",
        "session": "SCRIPTED_EXAMPLE",
        "endpoint_id": "no-real-endpoint",
        "application_id": 2,
        "proposal_id": 1,
        "time": 0.0,
        "command": {"delta": 0.1, "a_cmd": 0.5},
    }
    candidate = adapter.preview(checked["command"], observation)
    blocked = adapter.apply(checked, observation)
    target_record = translated_application_record(
        checked,
        candidate,
        candidate["gym_action"],
        provenance="SCRIPTED_TARGET_ACCEPTANCE_NO_ENGINE",
    )
    retrospective = interval_native_equivalent(
        [
            {"time": 0.0, "vx": 1.0, "vy": 0.1, "r": 0.2},
            {"time": 0.01, "vx": 1.0052, "vy": 0.1, "r": 0.2},
        ],
        provenance="SCRIPTED_INTERVAL_NO_PHYSICS",
    )
    result = {
        "scope": "SCRIPTED_NONCOMMANDING_NO_PHYSICS",
        "observation": observation,
        "conversion": candidate,
        "application_incompatibility": blocked,
        "target_record": target_record,
        "retrospective_diagnostic": retrospective,
        "endpoint_calls": 0,
    }
    with Path(output).open("x") as stream:
        json.dump(result, stream, indent=2)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--characterization")
    args = parser.parse_args()
    run(args.output, args.characterization)
    print("Wrote noncommanding candidate and incompatible-history examples; zero endpoint calls.")
