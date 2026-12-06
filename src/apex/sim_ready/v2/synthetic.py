"""Independent synthetic NumPy plant owner; no ROS/Gym or physical safety claim."""

from dataclasses import asdict
from time import perf_counter

from apex.sim_ready.v2.wire import SCHEMA, STATES

INITIAL = (1.0, 0.0, -0.002733, -0.008398, 0.0, -0.493774)


class SyntheticPlantEndpoint:
    capabilities = {"input": "front_angle_force_per_mass", "exact_latch_observation": True}

    def __init__(self, plant, track, reference, evidence, *, state=INITIAL, actual_input=(0, 0)):
        import numpy as np

        self.plant, self.track, self.reference, self.evidence = plant, track, reference, evidence
        self.state = np.array(state, dtype=float)
        self.held = tuple(actual_input)
        self.steps = 0
        self.stopped = False
        self.observe(0)

    def observe(self, time):
        diagnostic = self.plant.diagnostics(self.state, self.held)
        g = self.track.sample(self.state[4] % self.track.length)
        clearance = min(g.left_width - self.state[5], g.right_width + self.state[5])
        if clearance < 0.08 or not 0 <= self.state[4] <= 3:
            raise ValueError("SYNTHETIC_LOCAL_CORRIDOR_OR_REGION_EXIT")
        self.evidence.truth(
            time,
            tuple(map(float, self.state)),
            provenance="independent_synthetic_numpy_plant_truth",
            physical_observation={
                "kind": "synthetic_plant_diagnostics",
                "values": asdict(diagnostic),
                "frenet_center_corridor_clearance_m": clearance,
                "full_footprint_clearance": "UNAVAILABLE",
            },
        )

    def latch(self, native, *, prelaunch):
        if self.stopped:
            raise ValueError("OWNER_STOPPED")
        pair = tuple(native[k] for k in ("delta", "a_cmd"))
        self.plant.diagnostics(self.state, pair)
        self.held = pair
        return {
            "native_latched": dict(native),
            "translated_command": {
                "front_road_wheel_angle_rad": pair[0],
                "longitudinal_force_N": self.plant.parameters.mass * pair[1],
            },
            "physical_observation": {
                "kind": "synthetic_instantaneous_direct_input",
                "actual_steering_rad": pair[0],
                "accepted_force_per_mass_mps2": pair[1],
                "prelaunch": prelaunch,
            },
        }

    def feedback(self, time, index, config):
        return {
            "schema": SCHEMA,
            "sample_id": index,
            "valid_time": time,
            "event_time": time,
            "arrival_time": time,
            "clock_id": config["clock_id"],
            "frame_id": config["frame_id"],
            "track_id": config["track_id"],
            "state": dict(zip(STATES, map(float, self.state))),
            "health": {"valid": True, "status": "healthy"},
            "uncertainty": None,
        }

    def advance(self, control):
        from apex.preintegration.validation import authority

        if self.stopped or not control.enabled or control.inhibited:
            raise ValueError("PHYSICS_PERMISSION_REVOKED")
        for _ in range(2):
            authority(control.module.session.buffer.active, self.steps * 0.005)
            before = self.state.copy()
            start_time = self.steps * 0.005
            self.state = self.plant.step(self.state, self.held, 0.005)
            self.steps += 1
            self.evidence.json(
                "physics",
                {
                    "start_time": start_time,
                    "end_time": self.steps * 0.005,
                    "state_before": before,
                    "state_after": self.state,
                    "actually_held_native_input": self.held,
                    "active_plan_id": control.module.session.buffer.active_plan_id,
                    "reference": control.reference.manifest,
                    "provenance": "independent_synthetic_numpy_plant",
                },
            )
            self.observe(self.steps * 0.005)

    def stop(self):
        self.stopped = True
        self.evidence.json(
            "events",
            {
                "operation": "synthetic_owner_stop",
                "no_more_steps": True,
                "time": self.steps * 0.005,
                "actual_input": self.held,
            },
        )


def run_2s(control, owner):
    from .actuator import NativeLatchAdapter

    adapter = NativeLatchAdapter(owner)
    evidence = control.evidence
    started = perf_counter()
    result = {
        "status": "FAIL",
        "scope": "GENUINE_2S_SYNTHETIC_TRUE100",
        "external_Gym_ROS": "NOT_RUN",
    }
    applications = 0

    def require(response, status):
        if response["status"] != status:
            raise ValueError(str(response))
        return response

    try:
        initial = owner.feedback(0, 0, control.configuration)
        startup = require(
            control.initialize(initial, {"delta": 0, "a_cmd": 0}), "STARTUP_PREPOSITION_REQUIRED"
        )
        prelaunch = perf_counter()
        report = adapter.apply(startup["output"], prelaunch_wall_seconds=0)
        report["prelaunch_wall_seconds"] = perf_counter() - prelaunch
        require(control.report_application(report), "APPLICATION_RECORDED")
        require(control.enable(), "ENABLED")
        for index in range(200):
            now = index / 100
            sample = owner.feedback(now, index, control.configuration)
            output = require(control.step(sample), "VALID_NOMINAL")
            if control.last_completion and control.last_completion["status"] == "REJECTED":
                raise ValueError("NUMERICAL_PREPARATION_OR_HANDOFF_REJECTED")
            require(
                control.report_application(adapter.apply(output["output"])), "APPLICATION_RECORDED"
            )
            applications += 1
            owner.advance(control)
        # Endpoint at 2s is truth only; no new command or release at the stopping endpoint.
        if owner.steps != 400 or applications != 200 or not owner.state[4] > INITIAL[4]:
            raise ValueError("INCOMPLETE_OR_NONMOVING_2S_INTERVAL")
        for preparation in control.module.preparations:
            diagnostic = preparation["diagnostics"]
            if not diagnostic.get("success") or not diagnostic.get(
                "optimizer_output_admission", {}
            ).get("accepted"):
                raise ValueError("NUMERICAL_PREPARATION_OR_ADMISSION_FAILED")
        result.update(status="PASS", termination="AUTHORIZED_2S_END")
    except Exception as error:
        result["termination"] = type(error).__name__ + ":" + str(error)
        evidence.json("events", {"operation": "numerical_failure", "reason": result["termination"]})
    finally:
        owner.stop()
        diagnostics = control.diagnostics()
        control.close(result.get("termination", "STOP"))
        result.update(
            simulated_seconds=owner.steps * 0.005,
            plant_substeps=owner.steps,
            moving_applications=applications,
            final_state=owner.state.tolist(),
            no_more_steps_confirmed=owner.stopped,
            pending_at_stop=None
            if diagnostics["execution"] is None
            else diagnostics["execution"]["pending"],
            host_wall_seconds=perf_counter() - started,
            automatic_retry=False,
        )
        evidence.finalize(result)
    return result
