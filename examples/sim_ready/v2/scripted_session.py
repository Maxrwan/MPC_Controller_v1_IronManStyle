"""Complete public API session with scripted packets; no optimizer or plant."""

import json
import runpy
from pathlib import Path

from apex.sim_ready.reference import load_levine
from apex.sim_ready.v2.actuator import NativeLatchAdapter
from apex.sim_ready.v2.control import APEXControl
from apex.sim_ready.v2.evidence import Evidence
from apex.sim_ready.v2.reference import levine_message
from apex.sim_ready.v2.wire import SCHEMA, STATES

ROOT = Path(__file__).resolve().parents[3]


def configuration(track):
    return {
        "schema": "apex.configuration/2",
        "configuration_id": "v1-levine-100hz-10hz-fixed100ms",
        "endpoint_id": "synthetic-native-endpoint",
        "clock_id": "local-simulation",
        "frame_id": "map",
        "track_id": track.track_id,
        "max_ticks": 1000,
    }


def feedback(state, time, index, config):
    return {
        "schema": SCHEMA,
        "sample_id": index,
        "valid_time": time,
        "event_time": time,
        "arrival_time": time,
        "clock_id": config["clock_id"],
        "frame_id": config["frame_id"],
        "track_id": config["track_id"],
        "state": dict(zip(STATES, map(float, state))),
        "health": {"valid": True, "status": "healthy"},
        "uncertainty": None,
    }


class ScriptedEndpoint:
    capabilities = {"input": "front_angle_force_per_mass", "exact_latch_observation": True}

    def latch(self, native, *, prelaunch):
        return {
            "native_latched": dict(native),
            "translated_command": {
                "delta_rad": native["delta"],
                "force_per_mass_mps2": native["a_cmd"],
            },
            "physical_observation": {"kind": "SCRIPTED_NO_PHYSICS"},
        }


def make_control(directory):
    track, provider = load_levine(ROOT)
    config = configuration(track)
    factory = runpy.run_path(str(ROOT / "examples/sim_ready/fake_endpoint.py"))["factory"]
    evidence = Evidence(
        directory,
        {
            "scope": "SCRIPTED_INTERFACE_ONLY",
            "configuration": config,
            "source_base": "840df0c0d31173791c7f22ded70e2763ef8dcf34",
        },
    )
    control = APEXControl(
        config, track=track, factory=lambda reference: factory(), evidence=evidence
    )
    return control, evidence, levine_message(ROOT, track, provider)


def run(directory):
    control, evidence, reference = make_control(directory)
    adapter = NativeLatchAdapter(ScriptedEndpoint())
    assert control.load_reference(reference)["status"] == "REFERENCE_LOADED"
    initial = feedback((2, 0, 0, 0, 0, 0), 0, 0, control.configuration)
    startup = control.initialize(initial, {"delta": 0, "a_cmd": 0})
    assert startup["status"] == "STARTUP_PREPOSITION_REQUIRED", startup
    assert (
        control.report_application(adapter.apply(startup["output"], prelaunch_wall_seconds=0))[
            "status"
        ]
        == "APPLICATION_RECORDED"
    )
    assert control.enable()["status"] == "ENABLED"
    for index in range(31):
        now = index / 100
        result = control.step(feedback((2, 0, 0, 0, 2 * now, 0), now, index, control.configuration))
        assert result["status"] == "VALID_NOMINAL", result
        assert (
            control.report_application(adapter.apply(result["output"]))["status"]
            == "APPLICATION_RECORDED"
        )
    control.close("SCRIPTED_COMPLETE")
    evidence.finalize(
        {
            "status": "PASS",
            "scope": "SCRIPTED_INTERFACE_ONLY",
            "moving_applications": 31,
            "physics": "NOT_RUN",
            "no_more_events": True,
        }
    )
    return {"status": "PASS", "scope": "SCRIPTED_INTERFACE_ONLY", "directory": str(directory)}


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    print(json.dumps(run(parser.parse_args().output)))
