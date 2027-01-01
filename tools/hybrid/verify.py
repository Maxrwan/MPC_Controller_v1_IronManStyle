"""Bounded exact-native Hybrid synthetic verification with immutable logical clocks."""

import argparse
import hashlib
import itertools
import json
import subprocess
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from time import monotonic

import casadi
import numpy as np
from psutil import Process
from threadpoolctl import threadpool_info, threadpool_limits

from apex.control.m1 import profile
from apex.control.m1.factory import compose as compose_m1
from apex.control.m1.ports import ExactNativeSimulationPort
from apex.control.m1.session import Selection
from apex.control.m1.simulation_wire import SCHEMA, STATES
from apex.coordinates.angles import wrap_angle
from apex.optimization.solvers.ipopt import IpoptSolver
from apex.physics_v2.config import load_configuration
from apex.physics_v2.plant import DynamicBicycleV2
from apex.supervision.native import NS, NativeLatch

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = NS
TICK = profile.TRACKER_NS
APPLICATION_NS = round(profile.APPLICATION_DELAY * NS)
FRAME, CLOCK, TRACK = "map", "hybrid-synthetic", "synthetic_grand_prix_v1"
PRODUCER, ENDPOINT, EPOCH = "hybrid-exact-native", "exact-native", "synthetic"
DELAYS_MS = (143, 164, 136, 167, 152, 146, 161, 138)
HYBRID = dict(
    entry_speed=3.3,
    exit_speed=2.85,
    steering_limit=0.4,
    steering_rate=1.0,
    effort_min=-3.0,
    effort_max=2.0,
    transition_delta=0.02,
    transition_effort=0.70,
    dwell_ns=150_000_000,
    coverage_ns=TICK,
    stopping_decel_mps2=1.5,
    lite_progress_window_m=(0.0, 55.0),
)
LITE = dict(
    lookahead_m=0.70,
    kp_per_s=2.0,
    min_speed_mps=0.5,
    max_speed_mps=4.2,
    max_target_speed_mps=3.9,
    max_abs_lateral_error_m=0.22,
    max_abs_heading_error_rad=0.35,
    max_abs_curvature_1pm=1.4,
    max_lateral_demand_mps2=10.0,
)
MAX_APPLIED_GAP_NS = 35_000_000
MAX_SWITCH_DELAY_NS = 500_000_000
MAX_DELAYED_SWITCH_NS = 700_000_000
MIN_CLEARANCE_M = 0.15
MAX_TRACKING_PEAKS = (0.22, 0.35, 3.10)  # m, rad, m/s against Planning
PLAN = "apex.hybrid.synthetic/1"


@dataclass(frozen=True)
class Case:
    name: str
    duration_ns: int
    progress_m: float
    speed_mps: float
    initial_mode: str
    stock: bool = False
    front_stiffness_scale: float = 1.0
    late_start: bool = False


CASES = (
    Case("stock-short", 1_200_000_000, 6.0, 4.25, "DYNAMIC", stock=True),
    Case("hybrid-dynamic-short", 1_200_000_000, 6.0, 4.25, "DYNAMIC"),
    Case("matched", 8_500_000_000, 0.0, 2.9, "LITE"),
    Case(
        "mismatch-late",
        8_500_000_000,
        0.0,
        2.9,
        "LITE",
        front_stiffness_scale=0.95,
        late_start=True,
    ),
)


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


class Journal:
    """Write originals immediately and compare only deterministic logical evidence."""

    def __init__(self, stream):
        self.stream = stream
        self.digest = hashlib.sha256()

    def record(self, event, *, compare=False, **data):
        row = dict(event=event, **data)
        encoded = json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n"
        self.stream.write(encoded)
        self.stream.flush()
        if compare:
            self.digest.update(encoded.encode("utf-8"))


def git_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()


def solver(graph):
    return IpoptSolver(graph, {"ipopt.warm_start_init_point": "yes"})


def make_session(case, parameters):
    transport = dict(
        frame=FRAME, clock=CLOCK, latch_producer=PRODUCER, history_capacity=128, now_ns=ORIGIN
    )
    if case.stock:
        return compose_m1(ROOT, solver, **transport), profile.PROFILE
    from apex.control.hybrid.factory import compose
    from apex.control.hybrid.lite import LiteConfig
    from apex.control.hybrid.session import CONTROLLER, ExternalAuthority, HybridConfig

    session = compose(
        ROOT,
        solver,
        config=HybridConfig(**HYBRID, startup_mode=case.initial_mode),
        lite_config=LiteConfig(
            wheelbase_m=parameters.wheelbase, cg_to_rear_m=parameters.lr, **LITE
        ),
        **transport,
    )
    # The simulation authority owner is independent of internal controller choice.
    # Its lease extends past the last event. Every concrete output still needs selection.
    require(
        session.set_authority(
            ExternalAuthority(EPOCH, ORIGIN, ORIGIN + case.duration_ns + TICK, True), ORIGIN
        ),
        "EXTERNAL_AUTHORITY_SETUP",
    )
    return session, CONTROLLER


def observed_state(port, now, x):
    stamp = now / NS
    return port.observe_feedback(
        dict(
            schema=SCHEMA,
            sample_id=(now - ORIGIN) // TICK,
            valid_time=stamp,
            event_time=stamp,
            arrival_time=stamp,
            clock_id=CLOCK,
            frame_id=FRAME,
            track_id=TRACK,
            state=dict(zip(STATES, x.tolist())),
            health=dict(valid=True, status="healthy"),
        ),
        now,
    )


class Run:
    hybrid_limits = HYBRID
    terminal_progress_m = 28.0
    stop_at_progress_m = None
    build_session = staticmethod(make_session)

    def __init__(self, case, journal, parameters, tire):
        self.case, self.record = case, journal.record
        self.session, self.controller_id = self.build_session(case, parameters)
        self.ref = self.session.reference
        plant_params = replace(
            parameters,
            front_cornering_stiffness=parameters.front_cornering_stiffness
            * case.front_stiffness_scale,
        )
        self.plant = DynamicBicycleV2(plant_params, self.ref.track, tire_physics=tire)
        self.port = ExactNativeSimulationPort(
            self.session,
            clock=CLOCK,
            frame=FRAME,
            track_id=TRACK,
            producer=PRODUCER,
            epoch=EPOCH,
            endpoint_id=ENDPOINT,
        )
        target = self.ref.sample(case.progress_m)
        self.x = np.array(
            [
                case.speed_mps,
                0.0,
                case.speed_mps * target["kappa_ref_1pm"],
                target["e_psi_ref_rad"],
                case.progress_m,
                target["e_y_ref_m"],
            ]
        )
        self.u = (0.0, 0.0)
        self.port.observe_external_latch(
            NativeLatch(
                PRODUCER, EPOCH, 0, ORIGIN, ORIGIN + 250_000_000, CLOCK, "EXTERNAL", None, *self.u
            ),
            ORIGIN,
        )
        self.now = self.tick = self.latch_ns = ORIGIN
        self.last_estimate = self.x
        self.app = self.pending = self.packet = self.injected = None
        self.late_completed_ns = None
        self.lite_after_late = False
        self.delays = itertools.cycle(DELAYS_MS)
        self.mode = self.applied_mode = case.initial_mode
        self.applications = self.tracker_slots = self.cancellations = 0
        self.active_plans = []
        self.activation_times = []
        self.switches = []
        self.switched_applications = []
        self.crossing_ns = None
        self.peak_error = np.zeros(3)
        self.integrated = np.zeros(3)
        self.min_clearance, self.max_utilization = None, 0.0
        self.min_reserve = None
        self.measurements = []
        self.owner_wall = []
        self.process = Process()
        self.observed_threads = self.process.num_threads()
        self.controller_session = self.session.session_id
        self.record("initial", state=self.x.tolist(), hold=self.u, plant=asdict(plant_params))

    def physical_state(self):
        d = self.plant.diagnostics(self.x, self.u)
        geo = self.ref.track.sample(self.x[4])
        clearance = min(geo.left_width - self.x[5], geo.right_width + self.x[5])
        utilization = max(d.front_combined_utilization, d.rear_combined_utilization)
        target = self.ref.sample(self.x[4])
        error = np.array(
            [
                self.x[5] - target["e_y_ref_m"],
                wrap_angle(self.x[3] - target["e_psi_ref_rad"]),
                self.x[0] - target["v_ref_mps"],
            ]
        )
        self.peak_error = np.maximum(self.peak_error, abs(error))
        self.min_clearance = (
            clearance if self.min_clearance is None else min(self.min_clearance, clearance)
        )
        self.max_utilization = max(self.max_utilization, utilization)
        self.record(
            "state",
            compare=True,
            t=self.now,
            x=self.x.tolist(),
            hold=self.u,
            plan=self.packet.plan_id if self.packet else None,
            mode=self.mode,
            error=error.tolist(),
            clearance=clearance,
            utilization=utilization,
        )
        require(clearance >= MIN_CLEARANCE_M and utilization <= 1 + 1e-9, "PLANT_ENVELOPE")
        return error

    def apply_due(self):
        if not self.app or self.app[0] != self.now:
            return
        _, proposal, mode = self.app
        self.app = None
        if self.now >= proposal.valid_until_ns:
            self.cancellations += 1
            self.record(
                "lease_cancel",
                compare=True,
                t=self.now,
                stamp=proposal.stamp_ns,
                plan=proposal.plan_id,
                cutoff=proposal.valid_until_ns,
            )
            return
        started = monotonic()
        output = self.port.prepare_application(self.now)
        self.owner_wall.append(("application", monotonic() - started))
        native = tuple(output["command"][key] for key in ("delta", "a_cmd"))
        require(output["proposal_id"] == proposal.stamp_ns, "APPLICATION_OFFER_SUBSTITUTION")
        require(self.session.session_id == self.controller_session, "EXTERNAL_SESSION_CHANGED")
        elapsed = self.now - self.latch_ns
        step = [abs(v - prev) for v, prev in zip(native, self.u)]
        require(step[0] <= elapsed / NS * profile.PHYSICAL_RATE + 1e-10, "NATIVE_STEERING_SLEW")
        require(
            all(lo <= v <= hi for v, lo, hi in zip(native, profile.LOWER, profile.UPPER)),
            "NATIVE_COMMAND_BOX",
        )
        require(self.applications == 0 or elapsed <= MAX_APPLIED_GAP_NS, "APPLIED_OPPORTUNITY_GAP")
        require(self.now - proposal.estimate_key[1] == APPLICATION_NS, "APPLICATION_STATE_AGE")
        receipt = {k: v for k, v in output.items() if k not in ("time", "command")}
        receipt.update(
            application_time=self.now / NS,
            disposition="exact_native_latch",
            native_latched=dict(zip(("delta", "a_cmd"), native)),
        )
        # This changes the independent plant's actual held input and admits its receipt.
        self.u, self.latch_ns = native, self.now
        self.port.acknowledge(receipt, valid_until_ns=self.now + 50_000_000)
        self.applications += 1
        if mode == "LITE" and self.late_completed_ns is not None:
            self.lite_after_late = True
        self.record("application", t=self.now, received=receipt)
        self.record(
            "native",
            compare=True,
            t=self.now,
            plan=proposal.plan_id,
            mode=mode,
            prior_hold_elapsed_ns=elapsed,
            delta_abs=step,
            native=native,
            source_state_stamp=proposal.estimate_key[1],
        )
        if mode != self.applied_mode:
            self.applied_mode = mode
            self.switched_applications.append((self.now, mode))
            self.record(
                "first_switched_application",
                t=self.now,
                mode=mode,
                plan=proposal.plan_id,
                delta_abs=step,
            )
            require(step[0] <= self.hybrid_limits["transition_delta"] + 1e-10, "HANDOFF_DELTA_STEP")
            effort_limit = self.hybrid_limits["transition_effort"]
            if effort_limit is not None:
                require(step[1] <= effort_limit + 1e-10, "HANDOFF_EFFORT_STEP")

    def service(self):
        if self.pending and self.pending[0] == self.now:
            _, result = self.pending
            self.pending = None
            token = self.session.complete(result, self.now, lambda: self.now)
            if result.request.plan_id == self.injected:
                require(
                    result.packet is not None
                    and self.now > result.request.stitch_ns
                    and self.session.mode == "LITE",
                    "MISMATCH_LATE_RESULT_NOT_EXERCISED",
                )
                self.late_completed_ns = self.now
            self.record(
                "completion",
                compare=True,
                t=self.now,
                plan=result.request.plan_id,
                reason=result.reason,
                status=self.session._preparation,
                late=self.now > result.request.stitch_ns,
            )
            return token
        return self.session.service(self.now)

    def observe_activation(self):
        mode = "DYNAMIC" if self.case.stock else self.session.mode
        if mode != self.mode:
            delay = self.now - self.crossing_ns if self.crossing_ns is not None else None
            self.switches.append((self.now, mode, delay))
            self.record(
                "switch",
                t=self.now,
                outgoing=self.mode,
                incoming=mode,
                x=self.x.tolist(),
                gate_wait_ns=delay,
            )
            self.mode, self.crossing_ns = mode, None
            limit = (
                MAX_DELAYED_SWITCH_NS
                if self.case.late_start and len(self.switches) == 1
                else MAX_SWITCH_DELAY_NS
            )
            require(delay is not None and delay <= limit, "HANDOFF_GATE_WAIT")
        packet = self.session._active
        if packet is not self.packet and packet is not None:
            t = (self.now - ORIGIN) / NS
            self.active_plans.append(packet.plan_id)
            self.activation_times.append(self.now)
            nominal, _, _ = packet.sample(t)
            estimate_error = self.last_estimate - nominal
            actual_error = self.x - nominal
            estimate_error[3], actual_error[3] = (
                wrap_angle(estimate_error[3]),
                wrap_angle(actual_error[3]),
            )
            reserve = packet.horizon_end_time - t
            self.min_reserve = (
                reserve if self.min_reserve is None else min(self.min_reserve, reserve)
            )
            self.record(
                "activation",
                compare=True,
                t=self.now,
                plan=packet.plan_id,
                packet_start=packet.timestamps[0],
                reserve_s=reserve,
                estimate_error=estimate_error.tolist(),
                actual_error=actual_error.tolist(),
            )
            require(reserve >= profile.HANDOFF_RESERVE, "ACTIVATION_RESERVE")
            require(np.all(abs(estimate_error) <= profile.CONTINUITY), "ACTIVATION_CONTINUITY")
            require(packet.plan_id != self.injected, "LATE_ACTIVATION")
        self.packet = packet

    def observe_tick(self):
        self.tracker_slots += 1
        self.last_estimate = self.x.copy()
        require(observed_state(self.port, self.now, self.x), "FEEDBACK_REJECTED")
        qualified = (
            self.x[0] >= self.hybrid_limits["entry_speed"]
            if self.mode == "LITE"
            else self.x[0] <= self.hybrid_limits["exit_speed"]
        )
        if qualified and self.crossing_ns is None:
            self.crossing_ns = self.now
        elif not qualified:
            self.crossing_ns = None
        self.tick += TICK

    def publish(self):
        started = monotonic()
        publication = self.session.publication(self.now)
        self.owner_wall.append(("publication", monotonic() - started))
        self.observe_activation()
        if publication is None or publication.proposal is None:
            reasons = publication.health.reasons if publication else ()
            self.record("skipped_slot", compare=True, t=self.now, mode=self.mode, reasons=reasons)
            return
        output = self.session.take_publication(publication, self.now)
        require(output is not None and output.proposal is not None, "PUBLICATION_REJECTED")
        require(self.app is None and output.health.nominal_ready, "PUBLICATION_AUTHORITY")
        proposal, health = output.proposal, output.health
        require(
            health.session == self.controller_session and health.controller == self.controller_id,
            "EXTERNAL_IDENTITY_CHANGED",
        )
        require(
            proposal.stamp_ns == self.now and self.now < proposal.valid_until_ns,
            "PUBLICATION_STAMP",
        )
        require(
            self.mode != "DYNAMIC" or proposal.plan_id != self.injected, "LATE_PLAN_PUBLICATION"
        )
        selection = Selection(
            health.session,
            self.now,
            self.now,
            proposal.valid_until_ns,
            "nominal",
            FRAME,
            health.controller,
            "NOMINAL",
        )
        require(self.session.observe_selection(selection, self.now), "SELECTION_REJECTED")
        self.record(
            "selected_proposal",
            compare=True,
            t=self.now,
            mode=self.mode,
            plan=proposal.plan_id,
            command=proposal.command,
            lease=proposal.valid_until_ns,
        )
        self.app = self.now + APPLICATION_NS, proposal, self.mode

    def release(self, token):
        if token is None:
            return
        require(self.pending is None, "CONCURRENT_PREPARATIONS")
        startup = token.predecessor is None
        ready = self.now + (DELAYS_MS[0] if startup else next(self.delays)) * 1_000_000
        if self.case.late_start and self.injected is None and startup:
            require(self.mode == "LITE" and self.applications > 0, "MID_LITE_DELAY_EXPOSURE")
            self.injected = token.plan_id
            ready = token.stitch_ns + 20_000_000
        self.record(
            "release",
            compare=True,
            t=self.now,
            plan=token.plan_id,
            predecessor=token.predecessor,
            stitch=token.stitch_ns,
            logical_ready=ready,
            anchor=token.anchor,
            previous=token.previous,
            first_bound=token.first_bound,
        )
        start = monotonic()
        result = self.session.worker.prepare(token)
        elapsed = monotonic() - start
        self.measurements.append(elapsed)
        self.observed_threads = max(self.observed_threads, self.process.num_threads())
        self.record("preparation_wall", t=self.now, plan=token.plan_id, wall_s=elapsed)
        packet = result.packet
        self.record(
            "prepared",
            compare=True,
            t=self.now,
            plan=token.plan_id,
            reason=result.reason,
            state=packet.states.tolist() if packet is not None else None,
            input=packet.controls.tolist() if packet is not None else None,
            gains=packet.gains.tolist() if packet is not None else None,
            seed=result.warm_seed.hex() if result.warm_seed is not None else None,
        )
        self.pending = ready, result

    def loop(self):
        finish = ORIGIN + self.case.duration_ns
        while self.now < finish and (
            self.stop_at_progress_m is None or self.x[4] < self.stop_at_progress_m
        ):
            error = self.physical_state()
            self.apply_due()
            sample = self.now == self.tick
            if sample:
                self.observe_tick()
            started = monotonic()
            token = self.service()
            self.owner_wall.append(("service", monotonic() - started))
            self.observe_activation()
            if sample:
                self.publish()
            self.release(token)
            candidates = [
                self.now + APPLICATION_NS,
                self.tick,
                finish,
                self.session.next_service_ns(),
            ]
            candidates += [entry[0] for entry in (self.app, self.pending) if entry is not None]
            following = min(v for v in candidates if v is not None and v > self.now)
            dt = (following - self.now) / NS
            after = self.plant.step(self.x, self.u, dt)
            require(after[4] >= self.x[4], "PROGRESS")
            self.integrated += dt * error**2
            self.x, self.now = after, following
        self.physical_state()

    def check(self):
        require(self.applications > 0 and self.active_plans, "APPLICATION_OR_ACTIVATION_ABSENT")
        require(np.all(self.peak_error <= MAX_TRACKING_PEAKS), "PLANNING_TRACKING")
        require(self.now - self.latch_ns <= MAX_APPLIED_GAP_NS, "TERMINAL_APPLICATION_GAP")
        require(not self.session._halted, "TERMINAL_DYNAMIC_HALT")
        if self.case.initial_mode == "LITE":
            require(
                [mode for _, mode, _ in self.switches] == ["DYNAMIC", "LITE", "DYNAMIC"],
                "REQUIRED_SWITCH_COVERAGE",
            )
            require(self.applied_mode == self.mode == "DYNAMIC", "TERMINAL_SWITCH_UNAPPLIED")
            require(
                len(self.switched_applications) == len(self.switches), "SWITCH_APPLICATION_COUNT"
            )
            for (stitch, selected_mode, _), (application, applied_mode) in zip(
                self.switches, self.switched_applications, strict=True
            ):
                require(
                    selected_mode == applied_mode
                    and 0 <= application - stitch <= TICK + APPLICATION_NS,
                    "FIRST_SWITCH_APPLICATION_AGE",
                )
            require(
                self.x[4] >= self.terminal_progress_m
                and self.now - self.switches[-1][0] >= 500_000_000,
                "POST_SWITCH_SETTLING_COVERAGE",
            )
            require(
                sum(self.switches[-1][0] <= t for t in self.activation_times) >= 2,
                "NO_POST_SWITCH_RENEWAL",
            )
        else:
            require(not self.switches, "ORDINARY_DYNAMIC_MODE_CHANGED")
        if self.case.late_start:
            require(
                self.injected is not None and self.injected not in self.active_plans,
                "LATE_COMPLETION_NOT_DISTINGUISHED",
            )
            require(
                self.late_completed_ns is not None and self.lite_after_late,
                "LATE_COMPLETION_INCUMBENT_NOT_PRESERVED",
            )

    def summary(self):
        return dict(
            elapsed_ns=self.now - ORIGIN,
            pending_preparation=bool(self.pending),
            pending_application=bool(self.app),
            switches=self.switches,
            switched_applications=self.switched_applications,
            active_plans=self.active_plans,
            tracker_slots=self.tracker_slots,
            native_applications=self.applications,
            cancellations=self.cancellations,
            skipped_or_censored_slots=self.tracker_slots - self.applications - self.cancellations,
            injected_late_plan=self.injected,
            late_completion_ns=self.late_completed_ns,
            lite_after_late=self.lite_after_late,
            peak_tracking=self.peak_error.tolist(),
            rms_tracking=(self.integrated / max(1e-9, (self.now - ORIGIN) / NS)) ** 0.5,
            min_center_clearance=self.min_clearance,
            worst_utilization=self.max_utilization,
            min_activation_reserve=self.min_reserve,
            plant_progress_m=float(self.x[4]),
            preparation_wall_s=self.measurements,
            owner_wall_s={
                name: [value for phase, value in self.owner_wall if phase == name]
                for name in ("service", "publication", "application")
            },
            observed_threads=self.observed_threads,
        )


def run_case(case, directory, parameters, tire, *, run_type=Run):
    with (directory / f"{case.name}.jsonl").open("x") as stream:
        journal = Journal(stream)
        run = run_type(case, journal, parameters, tire)
        failure = None
        try:
            run.loop()
            run.check()
        except Exception as error:
            failure = f"{type(error).__name__}: {error}"
            raise
        finally:
            summary = run.summary()
            summary["rms_tracking"] = summary["rms_tracking"].tolist()
            summary.update(logical_digest=journal.digest.hexdigest(), failure=failure)
            journal.record("summary", **summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for immutable journal files")
    args = parser.parse_args()
    args.output.mkdir(parents=False, exist_ok=False)
    with (args.output / "campaign.jsonl").open("x") as stream, threadpool_limits(limits=1):
        journal = Journal(stream)
        pools = threadpool_info()
        require(all(pool["num_threads"] == 1 for pool in pools), "THREAD_POOL_CONFIGURATION")
        journal.record(
            "campaign",
            schema=PLAN,
            git_revision=git_revision(),
            casadi=casadi.__version__,
            numpy=np.__version__,
            mapped_native_pools=pools,
            assets=profile.ASSETS,
            graph=profile.GRAPH,
            cases=[asdict(case) for case in CASES],
            hybrid=HYBRID,
            lite=LITE,
            readiness_cycle_ms=DELAYS_MS,
            application_ns=APPLICATION_NS,
            max_applied_gap_ns=MAX_APPLIED_GAP_NS,
            max_switch_delay_ns=MAX_SWITCH_DELAY_NS,
            max_delayed_switch_ns=MAX_DELAYED_SWITCH_NS,
            min_center_clearance=MIN_CLEARANCE_M,
            peak_tracking_limits=MAX_TRACKING_PEAKS,
        )
        parameters, tire, _, _ = load_configuration(ROOT / profile.VEHICLE)
        baseline_digest = None
        for case in CASES:
            journal.record("case_start", name=case.name)
            summary = run_case(case, args.output, parameters, tire)
            journal.record("case_complete", name=case.name, **summary)
            if case.stock:
                baseline_digest = summary["logical_digest"]
            elif case.name == "hybrid-dynamic-short":
                require(summary["logical_digest"] == baseline_digest, "ORDINARY_M1_DIVERGENCE")
        journal.record("campaign_complete")


if __name__ == "__main__":
    main()
