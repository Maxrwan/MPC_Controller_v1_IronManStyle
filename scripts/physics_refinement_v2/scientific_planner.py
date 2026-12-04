"""V2 scientific preparation stops and early evidence; no change to planner mathematics."""

from dataclasses import replace
from time import perf_counter

import psutil

from apex.control.trajectory.planner import TrajectoryPlanner
from physics_refinement_v2.completion import number


class ScientificPlanner(TrajectoryPlanner):
    def __init__(self, controller, track, evidence):
        super().__init__(controller, track, optimizer_observer=evidence.optimizer)
        self.evidence, self.journal, self.observed_threads = evidence, [], []

    def prepare(self, plan_id, state, time, estimate, buffer, tracker, **kwargs):
        self.evidence.append(
            "preparation_started",
            dict(
                plan_id=plan_id,
                physical_time=time,
                source_state=state,
                active_plan_id=buffer.active_plan_id,
            ),
        )
        start = perf_counter()
        packet, event = super().prepare(plan_id, state, time, estimate, buffer, tracker, **kwargs)
        self.journal.append(event)
        writing = perf_counter()
        self.evidence.append(
            "preparation",
            dict(
                event=event,
                candidate=None if packet is None else packet.as_dict(),
            ),
        )
        event["evidence_write_time"] += perf_counter() - writing
        self.observed_threads.append(psutil.Process().num_threads())
        event["planner_total_time"] = perf_counter() - start
        event["preparation_excluding_evidence_s"] = (
            event["planner_total_time"] - event["evidence_write_time"]
        )
        slack = event.get("max_slack")
        if packet is None or not number(slack) or slack > 1e-5:
            raise ValueError("V2 planner/slack scientific stop: " + str(event.get("status")))
        return replace(packet, total_computation_duration=event["planner_total_time"]), event
