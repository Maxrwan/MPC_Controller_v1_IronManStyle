"""Serialized simulation facade around frozen M1, including its native permit port."""

import itertools
import threading
from dataclasses import dataclass
from time import monotonic, monotonic_ns, process_time
from types import SimpleNamespace

from apex.control.m1 import profile
from apex.control.m1.ports import ExactNativeSimulationPort, stamp
from apex.control.m1.prepare import PreparationWorker
from apex.control.m1.runtime import AsyncPreparation
from apex.control.m1.session import Selection
from apex.control.m1.simulation_wire import feedback, fields, number
from apex.supervision.adapter import ESTIMATE_SCHEMA
from apex.supervision.native import NS, NativeLatch

from .composition import compose
from .integrity import SDK_ID

TRACK = "levine"
TRACK_HASH = "a44e46d238cf50c2"
CLOCK = "nominal-simulation"
FRAME = "map"
ENDPOINT = "gym-native"
STARTUP_HOLD_NS = 250_000_000
APPLIED_HOLD_NS = 50_000_000
APP_OFFSET_NS = round(profile.APPLICATION_DELAY * NS)
DELAYS_MS = (143, 164, 136, 167, 152, 146, 161, 138)
ESTIMATE_STATE = ("vx_mps", "vy_mps", "r_radps", "e_psi_rad", "s_abs_m", "e_y_m")


@dataclass(frozen=True)
class Offer:
    configuration: str
    session: str
    stamp_ns: int
    valid_until_ns: int
    plan_id: int
    delta_rad: float
    a_cmd_mps2: float


class LoggedPreparation(PreparationWorker):
    def __init__(self, controller, log):
        super().__init__(controller)
        self.__log = log

    def prepare(self, request):
        start = monotonic()
        cpu = process_time()
        result = super().prepare(request)
        self.__log(
            "prepare_result",
            plan_id=request.plan_id,
            release_ns=request.release_ns,
            stitch_ns=request.stitch_ns,
            completion_wall_ns=monotonic_ns(),
            wall_s=monotonic() - start,
            process_cpu_s=process_time() - cpu,
            seed_supplied=request.warm_seed is not None,
            packet_valid=result.packet is not None and bool(result.packet.valid),
            reason=result.reason,
        )
        return result


class FixturePreparation(AsyncPreparation):
    """Withhold real results to the accepted logical availability floor."""

    def __init__(self, session, clock, wake_owner, log):
        super().__init__(session, clock, wake_owner)
        self.delays = itertools.cycle(DELAYS_MS)
        self.visible_after = None
        self.log = log

    def dispatch(self, request):
        delay_ms = DELAYS_MS[0] if request.predecessor is None else next(self.delays)
        self.visible_after = request.release_ns + delay_ms * 1_000_000
        self.log(
            "dispatch", plan_id=request.plan_id, release_ns=request.release_ns,
            stitch_ns=request.stitch_ns, visible_after_ns=self.visible_after,
            predecessor=request.predecessor,
        )
        super().dispatch(request)

    def service(self, now):
        if self.visible_after is not None and now < self.visible_after:
            if self.session.service(now) is not None:
                raise RuntimeError("UNEXPECTED_RELEASE_WHILE_PREPARATION_OCCUPIED")
        else:
            self.visible_after = None
            super().service(now)


class Simulation:
    """One immutable configuration and one owner thread per endpoint epoch."""

    def __init__(self, *, now_ns, epoch, frame=FRAME, clock=CLOCK, endpoint_id=ENDPOINT,
                 latch_producer=ENDPOINT, feedback_source="ground_truth", wake_owner=None,
                 log=None, _solver_factory=None):
        if type(now_ns) is not int or now_ns < 0:
            raise ValueError("SDK_INVALID_ORIGIN")
        if not all(isinstance(value, str) and value for value in (epoch, clock, endpoint_id, latch_producer)):
            raise ValueError("SDK_EXPLICIT_ENDPOINT_IDENTITIES_REQUIRED")
        if frame != FRAME or feedback_source not in ("ground_truth", "localization"):
            raise ValueError("SDK_FRAME_OR_FEEDBACK_MODE_UNSUPPORTED")
        self.__origin = self.__now = now_ns
        self.__owner = threading.get_ident()
        self.__clock = clock
        self.__frame = frame
        self.__epoch = epoch
        self.__producer = latch_producer
        self.__source = feedback_source
        self.__closed = False
        self.__seeded = False
        self.__offer = None
        self.__application_ns = None
        self.__fresh = False
        self.__log = log or (lambda *args, **kwargs: None)
        self.__session, self.__clearance = compose(
            clock=clock, frame=frame, producer=latch_producer, now_ns=now_ns,
            worker_type=lambda controller: LoggedPreparation(controller, self.__log),
            solver_factory=_solver_factory,
        )
        self.__port = ExactNativeSimulationPort(
            self.__session, clock=clock, frame=frame, track_id=TRACK,
            producer=latch_producer, epoch=epoch, endpoint_id=endpoint_id,
        )
        self.__runtime = FixturePreparation(
            self.__session, lambda: self.__now, wake_owner or (lambda: None), self.__log
        )

    @property
    def session_id(self):
        return self.__session.session_id

    def __owner_time(self, now):
        if threading.get_ident() != self.__owner:
            raise RuntimeError("SDK_WRONG_OWNER_THREAD")
        if type(now) is not int or now < self.__now:
            raise ValueError("SDK_CLOCK_REGRESSION")

    def __advance(self, now):
        self.__owner_time(now)
        if self.__closed:
            raise ValueError("SDK_EPOCH_CLOSED")
        # An issued permit is tied to the exact application event.
        if self.__application_ns is not None and now != self.__application_ns:
            self.close(now)
            raise ValueError("SDK_MISSING_OR_LATE_APPLICATION_RECEIPT")
        due = self.next_event_ns()
        if due is not None and now > due:
            self.close(now)
            raise ValueError("SDK_REQUIRED_EVENT_SKIPPED")
        self.__now = now

    def observe_startup_hold(self, readback, now_ns):
        self.__advance(now_ns)
        if self.__seeded or now_ns != self.__origin:
            raise ValueError("SDK_STARTUP_HOLD_WRONG_EPOCH_OR_TIME")
        fields(readback, ("time_ns", "application_id", "native_latched"))
        if (type(readback["time_ns"]) is not int or readback["time_ns"] != now_ns
                or type(readback["application_id"]) is not int or readback["application_id"] != 0):
            raise ValueError("SDK_STARTUP_ENDPOINT_READBACK_MISMATCH")
        native = fields(readback["native_latched"], ("delta", "a_cmd"))
        self.__port.observe_external_latch(
            NativeLatch(self.__producer, self.__epoch, 0, now_ns, now_ns + STARTUP_HOLD_NS,
                        self.__clock, "EXTERNAL", None, number(native["delta"]), number(native["a_cmd"])),
            now_ns,
        )
        self.__seeded = True

    def observe_ground_truth(self, wire, now_ns):
        self.__advance(now_ns)
        if self.__source != "ground_truth" or not self.__seeded:
            raise ValueError("SDK_GROUND_TRUTH_SOURCE_UNAVAILABLE")
        try:
            state = feedback(wire, clock=self.__clock, frame=self.__frame, track=TRACK)
            if round(wire["valid_time"] * NS) != now_ns or (now_ns - self.__origin) % profile.TRACKER_NS:
                raise ValueError("SDK_TRUTH_ACQUISITION_TIME_MISMATCH")
            estimate = SimpleNamespace(
                header=SimpleNamespace(stamp=stamp(now_ns), frame_id=self.__frame),
                track_id=TRACK, track_hash=TRACK_HASH, sequence_id=wire["sample_id"],
                schema_version=ESTIMATE_SCHEMA, stamp_us=now_ns // 1000, publish_us=now_ns // 1000,
                mode=1, flags=0, valid_for_ms=10, **dict(zip(ESTIMATE_STATE, state)),
            )
        except (TypeError, ValueError, KeyError):
            self.__fresh = False
            self.__session.invalidate_estimate(now_ns)
            raise
        accepted = self.__session.observe_estimate(estimate, now_ns)
        self.__fresh = self.__fresh or accepted
        return accepted

    def observe_estimate(self, message, now_ns, *, clock_id):
        """Accept the original typed StateEstimate with its unchanged source timestamps."""
        self.__advance(now_ns)
        if self.__source != "localization" or clock_id != self.__clock or not self.__seeded:
            raise ValueError("SDK_ESTIMATOR_SOURCE_OR_CLOCK_UNAVAILABLE")
        accepted = self.__session.observe_estimate(message, now_ns)
        self.__fresh = self.__fresh or accepted
        return accepted

    def service(self, now_ns):
        self.__advance(now_ns)
        if self.__application_ns is not None:
            raise ValueError("SDK_AWAITING_APPLICATION_RECEIPT")
        self.__runtime.service(now_ns)
        if not self.__fresh:
            return None
        self.__fresh = False
        if not self.__session.active_available(now_ns):
            return None
        output = self.__session.publication(now_ns)
        if output is None:
            return None
        self.__offer = None
        if output.proposal is None or not output.health.nominal_ready:
            return None
        if self.__session.take_publication(output, now_ns) is None:
            return None
        proposal = output.proposal
        self.__offer = Offer(SDK_ID, self.session_id, proposal.stamp_ns, proposal.valid_until_ns,
                             proposal.plan_id, *proposal.command)
        return self.__offer

    def select(self, offer, now_ns, *, valid_until_ns, driver="nominal", state="NOMINAL"):
        """Record the external selector's decision for this SDK offer."""
        self.__advance(now_ns)
        if type(valid_until_ns) is not int or offer is None or offer != self.__offer:
            raise ValueError("SDK_SELECTION_OFFER_MISMATCH")
        return self.__session.observe_selection(
            Selection(self.session_id, offer.stamp_ns, now_ns, valid_until_ns,
                      driver, self.__frame, profile.PROFILE, state),
            now_ns,
        )

    def prepare_application(self, now_ns):
        self.__advance(now_ns)
        if (now_ns - self.__origin) % profile.TRACKER_NS != APP_OFFSET_NS:
            raise ValueError("SDK_WRONG_APPLICATION_BOUNDARY")
        permit = self.__port.prepare_application(now_ns)
        self.__application_ns = now_ns
        return permit

    def acknowledge(self, receipt, now_ns):
        self.__advance(now_ns)
        if self.__application_ns != now_ns:
            raise ValueError("SDK_NO_MATCHING_APPLICATION_EVENT")
        self.__application_ns = None
        try:
            self.__port.acknowledge(receipt, valid_until_ns=now_ns + APPLIED_HOLD_NS)
        except (TypeError, ValueError, KeyError):
            self.close(now_ns)
            raise

    def next_event_ns(self):
        if self.__closed:
            return None
        times = (self.__session.next_service_ns(), self.__runtime.visible_after)
        return min((time for time in times if time is not None), default=None)

    def diagnostics(self):
        # The frozen release provides publication health on sample events.
        # These pinned scalar reads also cover fractional service without publishing.
        return {
            "source": self.__source,
            "active": not self.__closed and self.__session.active_available(self.__now),
            "halted": self.__closed or self.__session._halted,
            "status": "CLOSED" if self.__closed else self.__session._preparation,
            "next_ns": self.next_event_ns(),
            "active_plan_id": (
                self.__session._active.plan_id if self.__session._active is not None else None
            ),
            "handoff": self.__session._handoff,
            "sampled_reference_clearance_m": self.__clearance,
        }

    def reset(self, now_ns):
        """Revoke immediately. A new session and endpoint epoch must be opened."""
        self.__owner_time(now_ns)
        if not self.__closed:
            self.__port.reset(now_ns)
            self.close(now_ns)

    def close(self, now_ns):
        self.__owner_time(now_ns)
        if not self.__closed:
            self.__now = now_ns
            self.__closed = True
            self.__offer = self.__application_ns = None
            self.__runtime.close(now_ns)
