"""Shared native request parity, isolated service measurements and prospective calibration."""

import multiprocessing as mp
from contextlib import contextmanager
from time import monotonic

import numpy as np
from task007d.forensics import packet_from_record

from apex.control.trajectory.planner import TrajectoryPlanner
from apex.control.trajectory.prediction import RollingDelay
from experiments.a1.analysis import decode
from experiments.a1.runtime import constraint_labels
from experiments.a1_ext.authority import ROOT, write
from experiments.a1_ext.jit_recovery import FIXTURES
from experiments.a1_pi.benchmark import distribution

from .prepi_contract import require
from .prepi_timing import LiveStitch
from .qualification import configured_controller, read
from .steering_time import preceding_step
from .stitch import DenseGains, Timeline, dense, dense_step
from .target_replay import FixedNominal, accepted_packet, planner_service, tracker_for
from .tracking_recovery import preview_limit

A = "A-JIT"
P = "ASAP Preview"
LEADS = (0.017, 0.05, 0.1, 0.15, 0.2)


@contextmanager
def steering_bounds(problem, first):
    ids = [
        i
        for i, label in enumerate(constraint_labels(problem))
        if label.endswith(".steering_increment")
    ]
    require(
        len(ids) == 8 and (first is None or 0 < first <= 0.09 + 1e-10), "invalid time-aware bounds"
    )
    old = problem.lbg[ids].copy(), problem.ubg[ids].copy()
    limits = np.full(8, 0.9 * problem.config.dt)
    if first is not None:
        limits[0] = first
    try:
        problem.lbg[ids], problem.ubg[ids] = -limits, limits
        yield
    finally:
        problem.lbg[ids], problem.ubg[ids] = old


class LivePreview(LiveStitch):
    def __init__(self, settings):
        super().__init__(0.1, 0.9)
        self.latency = RollingDelay(initial=settings["initial"], window=5)
        self.margin = settings["margin"]

    def propose(self, release_s, timeline):
        estimate = self.latency.estimate()
        lead = estimate + self.margin
        stamp = release_s + lead
        step = preceding_step(timeline, stamp, self.interval)
        anchor = timeline.anchor(stamp)
        require(np.array_equal(anchor[1], step.previous), "left limit mismatch")
        return dict(
            anchor=anchor,
            lead_s=lead,
            estimated_preparation_s=estimate,
            stitch_s=stamp,
            prior_knot_s=step.knot_s,
            prior_knot_packet_id=step.packet_id,
            first_steering_bound_rad=0.9 * step.elapsed_s,
        )


def preview_planner(c, track):
    planner = TrajectoryPlanner(c, track)
    planner.predictor = FixedNominal()
    planner.gain_builder = DenseGains(
        planner.gain_builder, dense_step(c.problem.model, track), 0.025, c.parameters.maximum_speed
    )
    return planner


def prior_packet(data, c, track):
    return dense(
        packet_from_record(data["prior"]),
        dense_step(c.problem.model, track),
        0.025,
        c.parameters.maximum_speed,
    )


def preview_context(name, c, track):
    data = read(ROOT / "docs/computation/pi_v2/preview.json")[name]
    timeline = Timeline((prior_packet(data, c, track),))
    stitch = LivePreview(dict(initial=data["lead"] - 0.04, margin=0.04))
    return dict(
        id=data["pid"],
        time_s=data["time"],
        seed=data["seed"],
        state=data["state"],
        **stitch.propose(data["time"], timeline),
    )


def calibrate(method, rows):
    """No track outcomes enter this rule. Never extrapolate A beyond measured support."""
    grouped = {}
    for row in rows:
        grouped.setdefault(row["lead_s"], []).append(row["complete_s"])
    require(all(len(x) >= 20 for x in grouped.values()) and grouped, "insufficient samples")
    if method == A:
        require(set(grouped) == set(LEADS), "missing delay bin")
        med = np.array([np.median(grouped[t]) for t in LEADS])
        require(np.isfinite(med).all() and (med > 0).all(), "invalid observations")
        offset = med - LEADS
        require(offset[0] >= 0 and offset[-1] <= 0, "unsupported A fixed point")
        j = next(i for i in range(1, len(LEADS)) if offset[i] <= 0)
        slope = (med[j] - med[j - 1]) / (LEADS[j] - LEADS[j - 1])
        require(abs(slope) < 1, "unstable local timing fit")
        return dict(
            initial=float(LEADS[j - 1] + offset[j - 1] / (1 - slope)), window=10, slope=float(slope)
        )
    values = np.array([r["complete_s"] for r in rows])
    require(
        np.isfinite(values).all() and min(values) > 0 and max(values) <= 0.3,
        "outside estimator domain",
    )
    initial = float(np.median(values))
    # Cover measured positive residuals plus one service tick. Keep accepted minimum.
    errors = [
        v - (np.median(values[max(0, i - 5) : i]) if i else initial) for i, v in enumerate(values)
    ]
    margin = max(0.04, float(max(errors)) + 0.01)
    require(
        initial + margin < 0.75 and margin < min(values),
        "insufficient horizon or overlapping stitch risk",
    )
    return dict(initial=initial, margin=margin, window=5)


def profile(method, artifact, seal, folder, reps=20):
    c, track, initial = configured_controller("shared")
    fixtures = {
        r["id"]: r
        for r in read(ROOT / "docs/computation/a1_pi/fixtures/snapshots.json")["snapshots"]
    }
    retained = read(ROOT / "docs/computation/pi_v2/preview.json")
    ctx = mp.get_context("spawn")
    replies, send = ctx.Pipe(False)
    recv, requests = ctx.Pipe(False)
    child = ctx.Process(target=planner_service, args=(send, recv, method, artifact, seal))
    child.start()
    send.close()
    recv.close()
    rows = []

    def request(payload):
        requests.send(payload)
        require(replies.poll(30), "planner timeout")
        result = replies.recv()
        accepted_packet(result)
        return result

    try:
        require(replies.poll(90), "load timeout")
        boot = replies.recv()
        write(folder / "loaded.json", boot)
        require(boot.get("ready"), "service failed load")
        first = request(
            dict(id=0, state=initial, time_s=0.0, lead_s=0.0, startup=True, applied=np.zeros(2))
        )
        write(folder / "startup.json", first)
        step = dense_step(c.problem.model, track)
        for rep in range(reps):
            for name in FIXTURES:
                f = fixtures[name]
                release = decode(f["release"])
                buffer, tracker = release.forecast_inputs()
                data = retained[name]
                if method == P:
                    packet = prior_packet(data, c, track)
                    buffer.active = packet
                    timeline = Timeline((packet,))
                    live = LivePreview(dict(initial=data["lead"] - 0.04, margin=0.04))
                for lead in LEADS if method == A else (round(data["lead"], 6),):
                    if method == A:
                        t = release.prefix.release_time
                        state = release.state
                        previous = np.array(f["release"]["tracker_previous"])
                        req = dict(
                            id=release.plan_id,
                            state=state,
                            time_s=t,
                            lead_s=lead,
                            seed=f["warm_seed"],
                            applied=previous,
                            startup=False,
                        )
                    else:
                        t = data["time"]
                        req = dict(
                            id=data["pid"],
                            time_s=t,
                            state=data["state"],
                            seed=data["seed"],
                            startup=False,
                            applied=np.zeros(2),
                        )
                    requests.send(dict(seed=req.pop("seed")))
                    require(
                        replies.poll(30) and replies.recv() == "seeded", "fixture initialization"
                    )
                    start = monotonic()
                    if method == P:
                        req.update(live.propose(t, timeline))
                    else:
                        req["active"] = buffer.active.as_dict()
                    lookup = monotonic() - start
                    result = request(req)
                    unpack = monotonic()
                    candidate = packet_from_record(result["original"])
                    if method == P:
                        candidate = dense(candidate, step, 0.025, c.parameters.maximum_speed)
                        future = timeline.commit(candidate, t, req["anchor"][0], req["stitch_s"])
                    end = monotonic()
                    if method == P:
                        sample = packet.timestamps[0] + 0.01
                        state = packet.sample(sample)[0]
                        tracker = tracker_for(c)
                        tracker.previous = packet.controls[0].copy()
                    else:
                        sample = t
                        tracker.previous = previous.copy()
                    prev = tracker.previous[0]
                    tick = monotonic()
                    _, trace = tracker.update(state, buffer, sample)
                    feedback = monotonic()
                    if method == P:
                        preview_limit(
                            future, sample, prev, trace["desired"][0], tracker, 0.005, 0.2
                        )
                    projected = monotonic()
                    e = result["event"]
                    rows.append(
                        dict(
                            fixture=name,
                            lead_s=lead,
                            repeat=rep,
                            complete_s=end - start,
                            worker_s=result["worker_duration_s"],
                            coordination_s=unpack - start - lookup - result["worker_duration_s"],
                            lookup_s=lookup,
                            unpack_commit_s=end - unpack,
                            feedback_s=feedback - tick,
                            projection_s=projected - feedback if method == P else 0.0,
                            **{
                                k: e[k]
                                for k in (
                                    "prediction_time",
                                    "gain_time",
                                    "solve_time",
                                    "iterations",
                                    "preview_geometry_time",
                                    "reference_generation_time",
                                    "postprocessing_time",
                                    "optimizer_admission_wall_s",
                                    "worker_cpu_s",
                                )
                            },
                        )
                    )
            write(folder / "rows.json", rows)
        summary = {}
        for name in FIXTURES:
            for lead in sorted({r["lead_s"] for r in rows}):
                group = [r for r in rows if r["fixture"] == name and r["lead_s"] == lead]
                summary[f"{name}/{lead}"] = {
                    k: distribution([r[k] for r in group]) for k in list(rows[0])[3:]
                }
        write(folder / "distribution.json", summary)
    finally:
        write(folder / "rows.json", rows)
        if child.is_alive():
            requests.send(None)
            child.join(3)
            if child.is_alive():
                child.kill()
                child.join()
        requests.close()
        replies.close()
    return rows
