"""Run the one-shot conservative Hybrid replacement verification fixture."""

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

from . import verify

PLAN = "apex.hybrid.corrective-synthetic/1"
SPEED_KNOTS = ((4.0, 2.05), (6.6, 2.05), (9.0, 1.05), (10.8, 1.05), (13.0, 2.05))
REFERENCE_SPEC = {
    "base_geometry": profile.REFERENCE_HASH,
    "track": profile.TRACK_HASH,
    "speed_knots_m_mps": SPEED_KNOTS,
    "interpolation": "cubic smoothstep, constant beyond outer knots",
    "reference_effort": "dv/ds times zero-sideslip Frenet progress rate",
}
REFERENCE_IDENTITY = hashlib.sha256(
    json.dumps(REFERENCE_SPEC, sort_keys=True, separators=(",", ":")).encode("utf-8")
).hexdigest()
TERMINAL_PROGRESS_M = 16.0
DURATION_NS = 9 * verify.NS
HYBRID = verify.HYBRID | {
    "entry_speed": 1.60,
    "exit_speed": 1.35,
    "transition_effort": None,
    "lite_progress_window_m": (4.0, 18.5),
}
LITE = verify.LITE | {"max_speed_mps": 2.5, "max_target_speed_mps": 2.05}
CASES = (
    verify.Case("corrective-matched", DURATION_NS, 4.5, 1.35, "LITE"),
    verify.Case(
        "corrective-mismatch-late",
        DURATION_NS,
        4.5,
        1.35,
        "LITE",
        front_stiffness_scale=0.95,
        late_start=True,
    ),
)


def speed_and_slope(station):
    for (start, initial), (stop, final) in zip(SPEED_KNOTS, SPEED_KNOTS[1:]):
        if station <= stop:
            u = max(0.0, (station - start) / (stop - start))
            return (
                initial + (final - initial) * u**2 * (3 - 2 * u),
                (final - initial) * 6 * u * (1 - u) / (stop - start),
            )
    return SPEED_KNOTS[-1][1], 0.0


@dataclass(frozen=True)
class ConservativeReference:
    """Keep pinned path geometry and replace only the fixture reference motion."""

    base: object

    @property
    def track(self):
        return self.base.track

    @property
    def length(self):
        return self.base.length

    @property
    def s(self):
        return self.base.s

    def sample(self, progress):
        sample = self.base.sample(progress)
        speed, slope = speed_and_slope(progress)
        curvature = self.track.sample(progress % self.length).curvature
        progress_rate = speed * cos(sample["e_psi_ref_rad"]) / (1 - curvature * sample["e_y_ref_m"])
        return dict(sample, v_ref_mps=speed, a_ref_mps2=progress_rate * slope)

    def __call__(self, progress):
        return speed_and_slope(progress)[0]


def build_session(case, parameters):
    transport = dict(
        frame=verify.FRAME,
        clock=verify.CLOCK,
        latch_producer=verify.PRODUCER,
        history_capacity=128,
        now_ns=verify.ORIGIN,
    )
    frozen = verify.compose_m1(verify.ROOT, verify.solver, **transport)
    reference = ConservativeReference(frozen.reference)
    controller = frozen.worker._controller
    controller.racing_reference = reference
    controller.speed_reference = reference
    config = HybridConfig(**HYBRID)
    lite = LiteTracker(
        reference, LiteConfig(wheelbase_m=parameters.wheelbase, cg_to_rear_m=parameters.lr, **LITE)
    )
    session = HybridSession(
        frozen.worker,
        frozen._tracker,
        frozen._eligibility,
        reference,
        lite=lite,
        config=config,
        reference_identity=REFERENCE_IDENTITY,
        track_id=verify.TRACK,
        track_hash=profile.TRACK_HASH,
        **transport,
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


class CorrectiveRun(verify.Run):
    hybrid_limits = HYBRID
    terminal_progress_m = TERMINAL_PROGRESS_M
    stop_at_progress_m = TERMINAL_PROGRESS_M
    build_session = staticmethod(build_session)

    def observe_activation(self):
        prior = self.mode
        super().observe_activation()
        if prior != self.mode:
            detail = self.session.last_handoff
            verify.require(detail is not None, "HANDOFF_DIAGNOSTICS_ABSENT")
            self.record("handoff_candidates", t=self.now, details=detail)

    def publish(self):
        super().publish()
        if self.app is not None:
            coverage = self.session._coverage
            verify.require(
                coverage is not None and coverage.reference == REFERENCE_IDENTITY,
                "REFERENCE_IDENTITY",
            )

    def apply_due(self):
        pending = self.app
        previous_count = self.applications
        previous_hold = self.u
        prior_mode = self.applied_mode
        super().apply_due()
        if self.applications != previous_count and self.applied_mode != prior_mode:
            self.record(
                "handoff_applied",
                t=self.now,
                mode=self.applied_mode,
                previous_native=previous_hold,
                proposal_stamp_ns=pending[1].stamp_ns,
                proposed_native=pending[1].command,
                applied_native=self.u,
                signed_step=[a - b for a, b in zip(self.u, previous_hold)],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for immutable journal files")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    with (args.output / "campaign.jsonl").open("x") as stream, threadpool_limits(limits=1):
        record = verify.Journal(stream).record
        pools = threadpool_info()
        verify.require(all(pool["num_threads"] == 1 for pool in pools), "THREAD_POOL_CONFIGURATION")
        record(
            "campaign",
            schema=PLAN,
            git_revision=verify.git_revision(),
            casadi=casadi.__version__,
            numpy=np.__version__,
            mapped_native_pools=pools,
            assets=profile.ASSETS,
            graph=profile.GRAPH,
            reference=REFERENCE_SPEC,
            reference_identity=REFERENCE_IDENTITY,
            cases=[asdict(case) for case in CASES],
            terminal_progress_m=TERMINAL_PROGRESS_M,
            hybrid=HYBRID,
            lite=LITE,
            readiness_cycle_ms=verify.DELAYS_MS,
            application_ns=verify.APPLICATION_NS,
            max_applied_gap_ns=verify.MAX_APPLIED_GAP_NS,
            max_switch_delay_ns=verify.MAX_SWITCH_DELAY_NS,
            max_delayed_switch_ns=verify.MAX_DELAYED_SWITCH_NS,
            min_center_clearance=verify.MIN_CLEARANCE_M,
            peak_tracking_limits=verify.MAX_TRACKING_PEAKS,
        )
        parameters, tire, _, _ = verify.load_configuration(verify.ROOT / profile.VEHICLE)
        for case in CASES:
            record("case_start", name=case.name)
            try:
                summary = verify.run_case(
                    case, args.output, parameters, tire, run_type=CorrectiveRun
                )
            except Exception as error:
                record("case_failed", name=case.name, error=f"{type(error).__name__}: {error}")
                raise
            record("case_complete", name=case.name, **summary)
        record("campaign_complete")


if __name__ == "__main__":
    main()
