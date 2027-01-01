"""Run the predecessor-gated extended verification once on the sealed Hybrid revision."""

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from math import cos
from pathlib import Path

import casadi
import numpy as np
from threadpoolctl import threadpool_info, threadpool_limits

from apex.control.hybrid.lite import LiteConfig, LiteTracker
from apex.control.hybrid.session import CONTROLLER, ExternalAuthority, HybridConfig, HybridSession
from apex.control.m1 import profile

from . import corrective, verify

LAP_M = float(
    json.loads((verify.ROOT / profile.REFERENCE / "planning_manifest.json").read_text())[
        "closed_track_length_m"
    ]
)  # independently compared to admitted track below
START_M = 4.5
TERMINALS = (65.0, 65.0, START_M + LAP_M)
KNOTS = (
    (0.0, 2.05),
    (24.5, 2.05),
    (29.5, 1.05),
    (36.5, 1.05),
    (40.5, 2.05),
    (43.5, 2.05),
    (47.5, 1.05),
    (55.0, 1.05),
    (59.0, 2.05),
    (LAP_M, 2.05),
)
REFERENCE_SPEC = {
    "schema": "apex.hybrid.extended-reference/1",
    "base_geometry": profile.REFERENCE_HASH,
    "base_manifest": profile.ASSETS[f"{profile.REFERENCE}/planning_manifest.json"],
    "track": profile.TRACK_HASH,
    "period_m": LAP_M,
    "speed_knots_m_mps": KNOTS,
    "interpolation": "periodic station, cubic smoothstep",
    "reference_effort": "dv/ds times zero-sideslip Frenet progress rate",
}
REFERENCE_ID = hashlib.sha256(
    json.dumps(REFERENCE_SPEC, sort_keys=True, separators=(",", ":")).encode()
).hexdigest()
HYBRID = corrective.HYBRID | {"lite_progress_window_m": (0.0, START_M + LAP_M + 3.0)}
LITE = corrective.LITE
ZONES = ((32.0, 35.0), (48.0, 54.0))
CASES = (
    verify.Case("A-extended-matched", 45 * verify.NS, START_M, 1.35, "LITE"),
    verify.Case(
        "B-extended-mismatch",
        45 * verify.NS,
        START_M,
        1.35,
        "LITE",
        front_stiffness_scale=0.95,
        late_start=True,
    ),
    verify.Case("C-full-lap", 100 * verify.NS, START_M, 1.35, "LITE"),
)
STAGES = ("A", "B", "C")


@dataclass(frozen=True)
class ExtendedReference(corrective.ConservativeReference):
    """Apply one identified numerical speed overlay after frozen factory admission."""

    @staticmethod
    def motion(progress):
        station = progress % LAP_M
        for (start, u), (end, v) in zip(KNOTS, KNOTS[1:]):
            if station <= end:
                a = (station - start) / (end - start)
                return u + (v - u) * a * a * (3 - 2 * a), (v - u) * 6 * a * (1 - a) / (end - start)
        raise ValueError("PERIODIC_REFERENCE")

    def sample(self, progress):
        row = self.base.sample(progress)
        speed, slope = self.motion(progress)
        k = self.track.sample(progress % self.length).curvature
        progress_rate = speed * cos(row["e_psi_ref_rad"]) / (1 - k * row["e_y_ref_m"])
        return dict(row, v_ref_mps=speed, a_ref_mps2=slope * progress_rate)

    def __call__(self, progress):
        return self.motion(progress)[0]


def build_session(case, parameters):
    wire = dict(
        frame=verify.FRAME,
        clock=verify.CLOCK,
        latch_producer=verify.PRODUCER,
        history_capacity=128,
        now_ns=verify.ORIGIN,
    )
    frozen = verify.compose_m1(verify.ROOT, verify.solver, **wire)
    verify.require(frozen.reference.length == LAP_M, "ADMITTED_REFERENCE_PERIOD")
    reference = ExtendedReference(frozen.reference)
    controller = frozen.worker._controller
    controller.racing_reference = reference
    controller.speed_reference = reference
    lite = LiteTracker(
        reference, LiteConfig(wheelbase_m=parameters.wheelbase, cg_to_rear_m=parameters.lr, **LITE)
    )
    session = HybridSession(
        frozen.worker,
        frozen._tracker,
        frozen._eligibility,
        reference,
        lite=lite,
        config=HybridConfig(**HYBRID),
        reference_identity=REFERENCE_ID,
        track_id=verify.TRACK,
        track_hash=profile.TRACK_HASH,
        **wire,
    )
    verify.require(
        session.set_authority(
            ExternalAuthority(
                verify.EPOCH, verify.ORIGIN, verify.ORIGIN + case.duration_ns + verify.TICK, True
            ),
            verify.ORIGIN,
        ),
        "EXTERNAL_AUTHORITY_SETUP",
    )
    return session, CONTROLLER


class ExtendedRun(corrective.CorrectiveRun):
    build_session = staticmethod(build_session)
    hybrid_limits = HYBRID

    def __init__(self, case, journal, parameters, tire):
        self.terminal_progress_m = self.stop_at_progress_m = TERMINALS[CASES.index(case)]
        self.curved_lite_stations = [[], []]
        super().__init__(case, journal, parameters, tire)

    def physical_state(self):
        error = super().physical_state()
        s = self.x[4]
        ref = self.ref.sample(s)
        self.record(
            "tracking_context",
            t=self.now,
            station_m=s,
            applied_mode=self.applied_mode,
            reference_speed=ref["v_ref_mps"],
            reference_curvature=ref["kappa_ref_1pm"],
        )
        if (
            self.applied_mode == "LITE"
            and self.x[0] <= HYBRID["exit_speed"]
            and abs(ref["kappa_ref_1pm"]) >= 0.10
        ):
            for zone, points in zip(ZONES, self.curved_lite_stations, strict=True):
                if zone[0] <= s <= zone[1]:
                    points.append(s)
        return error

    def publish(self):
        try:
            verify.Run.publish(self)
        except (RuntimeError, ValueError):
            self.record(
                "publication_stop",
                t=self.now,
                preparation=self.session._preparation,
                handoff=self.session._handoff,
                active_reserve_s=(
                    self.session._active.horizon_end_time - self.session._seconds(self.now)
                    if self.session._active
                    else None
                ),
                delay_estimate_s=self.session._delay.estimate(),
            )
            raise
        if self.app is not None:
            verify.require(self.session._coverage.reference == REFERENCE_ID, "REFERENCE_IDENTITY")

    def check(self):
        expected = ["DYNAMIC", "LITE", "DYNAMIC", "LITE", "DYNAMIC"]
        verify.require([m for _, m, _ in self.switches] == expected, "SWITCH_SEQUENCE")
        verify.require([m for _, m in self.switched_applications] == expected, "APPLIED_SEQUENCE")
        times = [stamp for stamp, _, _ in self.switches]
        for switch, (applied, _) in zip(times, self.switched_applications, strict=True):
            verify.require(
                0 <= applied - switch <= verify.TICK + verify.APPLICATION_NS,
                "FIRST_SWITCH_APPLICATION_AGE",
            )
        for begin, end in zip(times[::2], [times[1], times[3], self.now], strict=True):
            events = sum(begin <= t < end for t in self.activation_times)
            verify.require(end - begin >= 500_000_000 and events >= 2, "DYNAMIC_RENEWAL_COVERAGE")
        verify.require(all(span >= 2.0 for span in self.corner_coverage()), "LITE_CURVED_COVERAGE")
        verify.require(self.x[4] >= self.terminal_progress_m, "TERMINAL_PROGRESS")
        verify.require(np.all(self.peak_error <= verify.MAX_TRACKING_PEAKS), "PLANNING_TRACKING")
        verify.require(
            self.now - self.latch_ns <= verify.MAX_APPLIED_GAP_NS, "TERMINAL_APPLICATION_GAP"
        )
        verify.require(not self.session._halted, "TERMINAL_DYNAMIC_HALT")
        if self.case.late_start:
            verify.require(
                self.injected is not None
                and self.late_completed_ns is not None
                and self.lite_after_late
                and self.injected not in self.active_plans,
                "STALE_RESULT",
            )

    def corner_coverage(self):
        return [
            max(points) - min(points) if points else 0.0 for points in self.curved_lite_stations
        ]

    def summary(self):
        return dict(super().summary(), curved_lite_span_m=self.corner_coverage())


def predecessor_gate(root, index):
    revision = verify.git_revision()
    for prior in STAGES[:index]:
        rows = [
            json.loads(line) for line in (root / prior / "campaign.jsonl").read_text().splitlines()
        ]
        verify.require(
            rows[0]["git_revision"] == revision
            and rows[0]["reference_id"] == REFERENCE_ID
            and rows[-1]["event"] == "case_complete",
            "PREDECESSOR_GATE",
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("root", type=Path, help="fresh campaign directory shared across stages")
    args = parser.parse_args()
    index = STAGES.index(args.stage)
    if index == 0:
        args.root.mkdir(exist_ok=False)
    predecessor_gate(args.root, index)
    directory = args.root / args.stage
    directory.mkdir(exist_ok=False)
    case = CASES[index]
    with (directory / "campaign.jsonl").open("x") as stream, threadpool_limits(limits=1):
        record = verify.Journal(stream).record
        pools = threadpool_info()
        verify.require(all(p["num_threads"] == 1 for p in pools), "THREAD_POOL_CONFIGURATION")
        record(
            "campaign",
            stage=args.stage,
            git_revision=verify.git_revision(),
            graph=profile.GRAPH,
            assets=profile.ASSETS,
            reference=REFERENCE_SPEC,
            reference_id=REFERENCE_ID,
            case=asdict(case),
            hybrid=HYBRID,
            lite=LITE,
            terminal_m=TERMINALS[index],
            visibility_cycle_ms=verify.DELAYS_MS,
            mapped_native_pools=pools,
            casadi=casadi.__version__,
            numpy=np.__version__,
        )
        params, tire, _, _ = verify.load_configuration(verify.ROOT / profile.VEHICLE)
        try:
            summary = verify.run_case(case, directory, params, tire, run_type=ExtendedRun)
        except Exception as error:
            record("case_failed", failure=f"{type(error).__name__}: {error}")
            raise
        record("case_complete", **summary)


if __name__ == "__main__":
    main()
