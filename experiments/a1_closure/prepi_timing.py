"""Wall-clock use of the accepted time-aware reserve stitching contract."""

from apex.control.trajectory.prediction import RollingDelay

from .persistent import check
from .steering_time import ESTIMATOR_WINDOW, INITIAL_ESTIMATE_S, MARGIN_S, preceding_step
from .stitch import TOL


class LiveStitch:
    def __init__(self, interval, rate):
        self.interval, self.rate = interval, rate
        self.latency = RollingDelay(initial=INITIAL_ESTIMATE_S, window=ESTIMATOR_WINDOW)

    def propose(self, release_s, timeline):
        estimate = self.latency.estimate()
        lead = estimate + MARGIN_S
        deadline = release_s + lead
        prior = preceding_step(timeline, deadline, self.interval)
        anchor = timeline.anchor(deadline)
        return {
            "anchor": anchor,
            "lead_s": lead,
            "estimated_preparation_s": estimate,
            "stitch_s": deadline,
            "prior_knot_s": prior.knot_s,
            "prior_knot_packet_id": prior.packet_id,
            "first_steering_bound_rad": self.rate * prior.elapsed_s,
        }

    def check_deadline(self, job, timestamp):
        check(
            timestamp <= job["stitch_s"] + TOL,
            "AC-PREPI-ASAP-DEADLINE-01",
            "time-aware wall-clock stitch",
            {"plan_id": job["id"], "deadline_s": job["stitch_s"]},
            {"observed_s": timestamp, "slack_s": job["stitch_s"] - timestamp},
            "reject the overdue candidate and retain prior authority",
        )

    def commit(self, timeline, packet, job, clock):
        start = clock()
        self.check_deadline(job, start)
        proposed = timeline.commit(packet, start, job["anchor"][0], job["stitch_s"])
        committed = clock()
        self.check_deadline(job, committed)
        self.latency.observe(committed - job["time_s"])
        return proposed, committed
