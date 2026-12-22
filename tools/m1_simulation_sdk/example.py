"""Standalone bounded Levine demo with a genuine hold in an independent NumPy plant."""

import argparse
import json
import math
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path

from apex_sdk_ipc import Peer, receive

ROOT = Path(__file__).resolve().parent
NS = 1_000_000_000
SAMPLE_NS = 10_000_000
OFFSET_NS = 5_000_000
ORIGIN_NS = 10_000_000
WALL_CAP_S = 65


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Plant:
    """Own the state and held native command. The worker sees only observations."""

    def __init__(self, session, track, reference):
        import numpy as np
        from apex.physics_v2.config import load_configuration
        from _apex_sdk._vendor.fixture_plant import DynamicBicycleV2

        params, tire, _, _ = load_configuration(ROOT / "_apex_sdk/assets/vehicle.json")
        self.model = DynamicBicycleV2(params, track, tire_physics=tire)
        self.track = track
        geometry, line = track.sample(8.0), reference.sample(8.0)
        e_y = line["e_y_ref_m"]
        # Use the managed Bridge's initial world pose and genuine Frenet projection.
        s, _, ey, epsi, _ = track._track.project(
            geometry.x - math.sin(geometry.heading) * e_y,
            geometry.y + math.cos(geometry.heading) * e_y,
            geometry.heading + line["e_psi_ref_rad"],
        )
        self.state = np.array([1., 0., line["kappa_ref_1pm"], epsi, s, ey])
        self.session, self.now = session, ORIGIN_NS
        self.held = (0.0, 0.0)
        self.hold_until = self.now + 250_000_000
        self.application_id, self.applied_ns = 0, self.now
        self.last_proposal = -1
        self.steps = 0
        self.min_clearance = math.inf
        self.max_utilization = self.max_slew = self.max_vx = self.max_scalar = 0.0

    def hold_report(self):
        return dict(time_ns=self.now, application_id=self.application_id,
                    native_latched=dict(zip(("delta", "a_cmd"), self.held)))

    def sample(self):
        state = ("vx", "vy", "r", "e_psi", "s_abs", "e_y")
        stamp = self.now / NS
        return dict(schema="apex.control/2", sample_id=(self.now - ORIGIN_NS) // SAMPLE_NS,
                    valid_time=stamp, event_time=stamp, arrival_time=stamp,
                    clock_id="nominal-simulation", frame_id="map", track_id="levine",
                    state=dict(zip(state, map(float, self.state))),
                    health=dict(valid=True, status="healthy"))

    def advance(self, target):
        require(0 < target - self.now <= OFFSET_NS and target <= self.hold_until, "PLANT_HOLD_OR_STEP")
        self.state = self.model.step(self.state, self.held, (target - self.now) / NS)
        self.now = target
        self.steps += 1
        g = self.track.sample(float(self.state[4]))
        clearance = min(g.left_width - self.state[5], g.right_width + self.state[5])
        self.min_clearance = min(self.min_clearance, float(clearance))
        d = self.model.diagnostics(self.state, self.held)
        self.max_utilization = max(
            self.max_utilization, d.front_combined_utilization, d.rear_combined_utilization
        )
        self.max_vx = max(self.max_vx, float(self.state[0]))
        self.max_scalar = max(self.max_scalar, math.hypot(*self.state[:2]))
        require(clearance > 0 and self.max_utilization <= 1 + 1e-9, "PLANT_CORRIDOR_OR_GRIP")

    def apply(self, permit, selection_expiry):
        require(permit["schema"] == "apex.control/2" and permit["session"] == self.session
                and permit["endpoint_id"] == "gym-native"
                and permit["time"] == self.now / NS
                and permit["application_id"] == self.application_id + 1
                and self.last_proposal < permit["proposal_id"] <= self.now
                and self.now < min(selection_expiry, self.hold_until), "PLANT_PERMIT")
        delta, a_cmd = (permit["command"][name] for name in ("delta", "a_cmd"))
        require(-.4 <= delta <= .4 and -3 <= a_cmd <= 2, "PLANT_NATIVE_BOX")
        change = abs(delta - self.held[0])
        elapsed = (self.now - self.applied_ns) / NS
        require(change <= elapsed + 1e-10, "PLANT_STEERING_SLEW")
        self.max_slew = max(self.max_slew, change / elapsed)
        self.model.diagnostics(self.state, (delta, a_cmd))
        self.held = (delta, a_cmd)
        self.applied_ns, self.application_id = self.now, permit["application_id"]
        self.last_proposal = permit["proposal_id"]
        self.hold_until = self.now + 50_000_000
        result = {key: permit[key] for key in ("schema", "session", "endpoint_id", "application_id", "proposal_id")}
        return dict(result, application_time=self.applied_ns / NS, disposition="exact_native_latch",
                    native_latched=self.hold_report()["native_latched"])


def run(seconds, output):
    from apex_sim import _set_single_thread
    from _apex_sdk.integrity import verify_installation

    _set_single_thread()
    manifest = verify_installation()
    from _apex_sdk.composition import admit_reference

    track, reference, _ = admit_reference()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    with (output / "journal.jsonl").open("w", buffering=1) as stream, (
        output / "worker.log"
    ).open("w") as worker_log:
        def log(event, **details):
            print(json.dumps(dict(event=event, **details), allow_nan=False), file=stream)

        peer = Peer()
        peer.seq, peer.epoch, peer.log = 0, uuid.uuid4().hex, log
        peer.sock, child = socket.socketpair(socket.AF_UNIX)
        peer.sock.settimeout(20)
        try:
            peer.process = subprocess.Popen(
                [sys.executable, "-EBs", str(ROOT / "apex_sim.py"),
                 "--fd", str(child.fileno()), "--epoch", peer.epoch, "--origin", str(ORIGIN_NS),
                 "--synthetic-selector"],
                pass_fds=(child.fileno(),), stdout=worker_log, stderr=subprocess.STDOUT,
            )
        except BaseException:
            peer.sock.close()
            raise
        finally:
            child.close()
        try:
            ready = receive(peer.sock)
            require(ready["ready"] is True and ready["epoch"] == peer.epoch
                    and ready["identity"] == manifest["wire_identity"], "WORKER_IDENTITY")
            peer.sock.settimeout(2)
            log("ready", **ready)
            plant = Plant(ready["session"], track, reference)
            now = next_sample = ORIGIN_NS
            end = now + round(seconds * NS)
            peer.call("hold", now, hold=plant.hold_report())
            pace_start = time.monotonic()
            application = None
            active = False
            cancellations = 0
            while True:
                # Keep host computation separate from logical time, using the
                # pinned visibility fixture and the managed route's 12x pacing.
                pace = pace_start + 12 * (now - ORIGIN_NS) / NS
                wait = pace - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                require(time.monotonic() - started < WALL_CAP_S, "WORKER_WALL_CAP")
                if application is not None and now >= application[1]:
                    cancellations += 1
                    log("selection_expired", time_ns=now, application_ns=application[0])
                    application = None
                if application is not None and now == application[0]:
                    permit = peer.call("permit", now)
                    ack = plant.apply(permit, application[1])
                    log("native_applied", time_ns=now, receipt=ack)
                    peer.call("receipt", now, receipt=ack)
                    application = None
                feedback = None
                if now == next_sample:
                    feedback = plant.sample()
                    log("ground_truth", time_ns=now, feedback=feedback)
                    next_sample += SAMPLE_NS
                tick = peer.call("tick", now, feedback=feedback)
                require(not tick["halted"] and (not active or tick["active"]), tick["status"])
                active = active or tick["active"]
                if tick["selected_until_ns"] is not None:
                    application = (now + OFFSET_NS, tick["selected_until_ns"])
                    if now >= application[1]:
                        cancellations += 1
                        application = None
                if now == end:
                    break
                candidates = (end, next_sample, now + OFFSET_NS, tick["next_ns"],
                              application[0] if application else None)
                target = min(t for t in candidates if t is not None and t > now)
                plant.advance(target)
                now = plant.now
            require(active and plant.application_id > 0, "NO_EXACT_NATIVE_CLOSED_LOOP")
            peer.call("close", now)
        finally:
            peer.cleanup()
        require(peer.process.returncode == 0, "WORKER_EXIT")
        summary = dict(
            result="pass", simulated_s=seconds, worker_wall_s=time.monotonic() - started,
            steps=plant.steps, native_receipts=plant.application_id, cancelled=cancellations,
            min_centerline_clearance_m=plant.min_clearance, max_axle_utilization=plant.max_utilization,
            max_abs_steering_rate_rad_s=plant.max_slew, max_vx_mps=plant.max_vx,
            max_scalar_speed_mps=plant.max_scalar,
        )
        log("summary", **summary)
    print(json.dumps(summary, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", default=.35, type=float)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    # Keep this example within the original SDK smoke envelope.
    if not .35 <= args.seconds <= 5:
        parser.error("choose 0.35–5.0 simulated seconds for this wall-paced example")
    run(args.seconds, args.output)


if __name__ == "__main__":
    main()
