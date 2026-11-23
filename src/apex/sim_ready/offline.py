"""Local numerical test ownership, separate from Control and external Simulation.

Only the existing independently instantiated NumPy plant advances physics. No
equations, solver options, prediction grids or controller configurations live here.
"""

from dataclasses import asdict
from time import perf_counter, process_time

from apex.preintegration import validation as v
from apex.preintegration.records import Feedback

from .module import ApplicationReport, Preparation


class OfflinePlantOwner:
    def __init__(self, plant, track, reference, state, actual_input, journal):
        from apex.state import control_vector, state_vector

        self.plant, self.track, self.reference, self.journal = plant, track, reference, journal
        self.state, self.held = state_vector(state), tuple(control_vector(actual_input))
        self.sample_id, self.substeps, self.application_id = 0, 0, 0
        self.ended, self.motion_released = False, False
        self.monitor(0.0)

    def monitor(self, time):
        from apex.coordinates.angles import wrap_angle

        diagnostic = self.plant.diagnostics(self.state, self.held)
        sample = self.track.sample(self.state[4] % self.track.length)
        left, right = sample.left_width - self.state[5], sample.right_width + self.state[5]
        reference = self.reference.sample(self.state[4])
        row = {
            "time": time,
            "state": self.state,
            "held": self.held,
            "left_clearance": left,
            "right_clearance": right,
            "tracker_margin_clearance": min(left, right) - 0.08,
            "lateral_reference_error": self.state[5] - reference["e_y_ref_m"],
            "heading_reference_error": wrap_angle(self.state[3] - reference["e_psi_ref_rad"]),
            "speed_reference_error": self.state[0] - reference["v_ref_mps"],
            "model_diagnostics": asdict(diagnostic),
        }
        self.journal("plant", row)
        if min(left, right) < 0:
            raise ValueError("SYNTHETIC_PLANT_CORRIDOR_EXIT")
        if not 0 <= self.state[4] <= 3:
            raise ValueError("LOCAL_OBSERVATION_REGION_EXIT")
        return row

    def feedback(self, now):
        if self.ended or abs(self.sample_id * 0.02 - now) > 1e-10:
            raise ValueError("No authentic feedback at this physics event")
        return Feedback(self.sample_id, now, tuple(self.state))

    def advance(self, module):
        if self.ended or not self.motion_released or module.terminal_reason:
            raise ValueError("PHYSICS_PERMISSION_REVOKED")
        for _ in range(4):
            start = self.substeps * 0.005
            v.authority(module.session.buffer.active, start)
            before = self.state.copy()
            self.state = self.plant.step(self.state, self.held, 0.005)
            self.substeps += 1
            self.journal(
                "segment",
                {
                    "start": start,
                    "end": self.substeps * 0.005,
                    "state_before": before,
                    "state_after": self.state,
                    "actual_held_input": self.held,
                },
            )
            self.monitor(self.substeps * 0.005)
        self.sample_id += 1

    def latch(self, module, checked, sample, now, *, prelaunch=False):
        if self.ended or checked.command is None:
            raise ValueError("No valid plant input permission")
        expected = "startup_preposition_checked" if prelaunch else "application_checked"
        if checked.stage != expected or (prelaunch and self.motion_released):
            raise ValueError("Input stage mismatch")
        start = perf_counter()
        self.plant.diagnostics(self.state, checked.command)
        self.held = tuple(checked.command)  # Actual input owner, not a fabricated external ack.
        self.application_id += 1
        report = ApplicationReport(
            checked.session,
            module.endpoint_id,
            self.application_id,
            checked.proposal_id,
            now,
            self.held,
        )
        elapsed = perf_counter() - start
        self.journal(
            "plant_latch",
            {
                "report": asdict(report),
                "prelaunch": prelaunch,
                "prelaunch_wall_seconds": elapsed if prelaunch else None,
            },
        )
        if prelaunch:
            result = module.observe_startup_preposition(
                report, sample, now, prelaunch_wall_seconds=elapsed
            )
        else:
            result = module.observe_applied(report, sample, now)
        if result.status != "OBSERVED_BY_CALLER":
            raise ValueError("Actual synthetic latch report rejected: " + str(result.reasons))
        if prelaunch:
            self.motion_released = True

    def end(self, reason):
        self.ended = True
        self.journal(
            "plant_end",
            {
                "reason": reason,
                "physics_time": self.substeps * 0.005,
                "final_state": self.state,
                "last_actual_input": self.held,
                "no_more_steps": True,
                "last_sample_id": self.sample_id,
            },
        )


def run_sequence(module, owner, journal, *, duration=2.0):
    """Deterministic local event owner. Production Control does not own this loop."""
    from apex.preintegration.records import Output

    count = round(duration / 0.01)
    if count < 2 or count % 2 or abs(count * 0.01 - duration) > 1e-10 or duration > 2:
        raise ValueError("Invalid bounded local duration")
    pending, reason, success = None, "STARTUP_NOT_COMPLETED", False
    wall, cpu = perf_counter(), process_time()

    def require(result, expected):
        if not isinstance(result, Output) or result.status != expected:
            raise ValueError(
                "CONTROL_"
                + getattr(result, "status", "INVALID_RESULT")
                + ":"
                + str(getattr(result, "reasons", ()))
            )

    def prepare(sample, now, *, startup=False, urgent=False):
        ticket = module.begin_preparation(sample, now, startup=startup, urgent=urgent)
        if not isinstance(ticket, Preparation):
            raise ValueError("PREPARATION_NOT_STARTED:" + str(ticket))
        native = module.session.pending
        diagnostics = module.preparations[-1]["diagnostics"]
        journal(
            "preparation",
            {
                "ticket": asdict(ticket),
                "diagnostics": diagnostics,
                "packet_stored_not_active": None
                if native.packet is None
                else native.packet.as_dict(),
            },
        )
        if native.packet is None or diagnostics.get("success") is not True:
            raise ValueError("GENUINE_PREPARATION_FAILED")
        return ticket

    try:
        sample = owner.feedback(0.0)
        require(
            module.initialize(sample, 0.0, actual_input=owner.held, actual_input_time=0.0),
            "INITIALIZED",
        )
        startup = prepare(sample, 0.0, startup=True)
        require(module.complete_preparation(startup, sample, 0.0), "ACCEPTED")
        owner.latch(
            module, module.check_startup_preposition(sample, 0.0), sample, 0.0, prelaunch=True
        )
        for tick in range(count + 1):
            now = tick / 100
            if tick and tick % 2 == 0:
                owner.advance(module)
                sample = owner.feedback(now)
            require(module.submit_feedback(sample, now), "FEEDBACK_ACCEPTED")
            if pending is not None and now >= pending.available_time - 1e-10:
                result = module.complete_preparation(pending, sample, now)
                journal(
                    "availability",
                    {
                        "time": now,
                        "plan_id": pending.plan_id,
                        "status": result.status,
                        "reasons": result.reasons,
                    },
                )
                require(result, "ACCEPTED")
                pending = None
            if tick == count:
                reason, success = (
                    "AUTHORIZED_2S_END" if duration == 2 else "SCRIPTED_TEST_END",
                    True,
                )
                break  # No new output, application, release or plant step after the final endpoint.
            proposal = module.calculate_tvlqr(sample, now)
            require(proposal, "VALID_NOMINAL")
            journal(
                "decision",
                {
                    "time": now,
                    "capture_time": sample.time,
                    "sample_id": sample.sample_id,
                    "output": asdict(proposal),
                    "selected": tick % 2 == 0,
                },
            )
            if tick % 2 == 0:
                checked = module.check_application(proposal, sample, now)
                require(checked, "VALID_NOMINAL")
                owner.latch(module, checked, sample, now)
            nominal = tick > 0 and tick % 10 == 0
            urgent = (
                tick % 2 == 0
                and not nominal
                and pending is None
                and module.diagnostics()["urgent_pending"]
            )
            if nominal or urgent:
                if pending is not None:
                    missed = module.begin_preparation(sample, now)
                    require(missed, "MISSED_RELEASE")
                    journal("missed_release", {"time": now, "reasons": missed.reasons})
                else:
                    pending = prepare(sample, now, urgent=urgent)
    except Exception as error:
        reason = type(error).__name__ + ": " + str(error)
        journal("failure", {"reason": reason})
    finally:
        try:
            owner.end(reason)
        finally:
            module.close(reason)
    return {
        "status": "PASS" if success else "FAIL",
        "termination_reason": reason,
        "simulated_seconds": owner.substeps * 0.005,
        "final_state": owner.state,
        "last_actual_input": owner.held,
        "plant_substeps": owner.substeps,
        "physics_steps": owner.sample_id,
        "application_reports_including_prelaunch": owner.application_id,
        "pending_result_discarded": pending is not None,
        "run_wall_seconds": perf_counter() - wall,
        "run_cpu_seconds": process_time() - cpu,
        "no_more_steps_confirmed_by_independent_synthetic_owner": owner.ended,
        "external_actuator_acknowledgement": "NOT_APPLICABLE_NO_EXTERNAL_CONNECTION",
    }
