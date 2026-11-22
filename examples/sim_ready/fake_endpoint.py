"""Scripted packet/endpoint example; no solver or simulated plant is executed."""

from dataclasses import asdict
from types import SimpleNamespace

import numpy as np

from apex.control.trajectory.packet import TrajectoryBuffer, TrajectoryPacket
from apex.control.trajectory.prediction import RollingDelay, UrgentReplan
from apex.control.trajectory.tracker import TrajectoryTracker
from apex.preintegration.profile import Components
from apex.preintegration.records import Feedback
from apex.sim_ready.module import ApplicationReport, ControlModule, Preparation
from apex.sim_ready.timing import HELD


def feedback(time, sample_id):
    return Feedback(sample_id, time, (2, 0, 0, 0, 2 * time, 0))


class ScriptedPlanner:
    fail = False

    def prepare(self, plan_id, state, time, estimate, buffer, tracker, *, startup=False):
        times = time + estimate + np.arange(9) * 0.1
        states = np.tile(state, (9, 1)).astype(float)
        states[:, 4] = 2 * times
        states[:, 0] = 2 + 0.1 * times
        gains_at = time + estimate + np.arange(80) * 0.01
        packet = TrajectoryPacket(
            plan_id,
            time,
            time,
            time + estimate,
            time,
            times,
            states,
            np.tile([0.2, 0.0], (8, 1)),
            state,
            states[0],
            "SCRIPTED_ONLY",
            0.001,
            0.002,
            gains_at,
            np.zeros((80, 4)),
        )
        self.last_release = tuple(state)
        self.previous_at_release = tracker.previous.copy()
        return (None if self.fail else packet), {
            "success": not self.fail,
            "status": "SCRIPTED_ONLY",
            "release_time": time,
            "predicted_completion_time": time + estimate,
            "source_state": list(state),
            "planner_total_time": 0.002,
            "planner_cpu_time": 0.001,
        }


def factory():
    return Components(
        SimpleNamespace(solution=None),
        ScriptedPlanner(),
        TrajectoryTracker(None, [-0.4, -3], [0.4, 2]),
        TrajectoryBuffer(),
        RollingDelay(),
        UrgentReplan(),
        SimpleNamespace(length=1000000, sample=lambda s: None),
        lambda state, command: None,
        None,
        {"fixture": "SCRIPTED_ONLY"},
    )


class FakeEndpoint:
    def __init__(self, module):
        self.module, self.applications = module, []
        self.prelaunch_report = None
        self.ended = False

    def latch(self, checked, sample, now):
        if self.ended or checked.stage != "application_checked" or checked.command is None:
            raise ValueError("No eligible endpoint application")
        report = ApplicationReport(
            checked.session,
            self.module.endpoint_id,
            len(self.applications) + 2,
            checked.proposal_id,
            now,
            checked.command,
        )
        self.applications.append(report)
        result = self.module.observe_applied(report, sample, now)
        if result.status != "OBSERVED_BY_CALLER":
            raise ValueError("Application report rejected: " + str(result.reasons))
        return report

    def preposition(self, checked, sample):
        from time import perf_counter

        start = perf_counter()
        if self.ended or self.prelaunch_report is not None or checked.command is None:
            raise ValueError("No eligible prelaunch preposition")
        report = ApplicationReport(
            checked.session, self.module.endpoint_id, 1, 0, 0, checked.command
        )
        self.prelaunch_report = report
        result = self.module.observe_startup_preposition(
            report,
            sample,
            0,
            prelaunch_wall_seconds=perf_counter() - start,
        )
        assert result.status == "OBSERVED_BY_CALLER"

    def end(self):
        self.ended = True
        self.module.close("FAKE_OWNER_CONFIRMED_NO_MORE_EVENTS")


def run():
    module = ControlModule(factory, endpoint_id="fake-model", timing_mode=HELD)
    endpoint, pending, trace = FakeEndpoint(module), None, []
    sample = feedback(0.0, 0)
    assert module.initialize(sample, 0.0, actual_input=(0, 0), actual_input_time=0).status == (
        "INITIALIZED"
    )
    startup = module.begin_preparation(sample, 0.0, startup=True)
    assert module.complete_preparation(startup, sample, 0.0).status == "ACCEPTED"
    endpoint.preposition(module.check_startup_preposition(sample, 0), sample)
    for index in range(31):
        now = index / 100
        if index % 2 == 0:
            sample = feedback(now, index // 2)
        assert module.submit_feedback(sample, now).status == "FEEDBACK_ACCEPTED"
        if pending is not None and now >= pending.available_time - 1e-10:
            result = module.complete_preparation(pending, sample, now)
            trace.append({"event": "completion", "time": now, "status": result.status})
            assert result.status == "ACCEPTED"
            pending = None
        proposed = module.calculate_tvlqr(sample, now)
        assert proposed.command is not None
        trace.append(
            {
                "event": "tvlqr",
                "time": now,
                "capture": sample.time,
                "sample_id": sample.sample_id,
                "command": proposed.command,
                "selected": index % 2 == 0,
            }
        )
        if index % 2 == 0:
            endpoint.latch(module.check_application(proposed, sample, now), sample, now)
        if index and index % 10 == 0:
            pending = module.begin_preparation(sample, now)
            assert isinstance(pending, Preparation)
            trace.append({"event": "release", **asdict(pending)})
    endpoint.end()
    return {
        "scope": "SCRIPTED_FAKE_ENDPOINT_ONLY",
        "trace": trace,
        "applications": [asdict(a) for a in endpoint.applications],
        "prelaunch_application": asdict(endpoint.prelaunch_report),
        "end_confirmed_by_fake_owner": endpoint.ended,
        "late_pending_result_discarded": pending is not None,
    }


if __name__ == "__main__":
    import json

    print(json.dumps(run(), indent=2))
