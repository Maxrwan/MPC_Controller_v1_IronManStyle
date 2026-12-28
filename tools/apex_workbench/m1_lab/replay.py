"""Adapt M1 journals to the V2 viewer without running an optimizer."""

import csv
import gzip
import json
from bisect import bisect_right
from functools import lru_cache
from math import cos, sin

from apex.control.m1 import profile
from apex.control.m1.assets import installed_assets

from apex.coordinates.angles import wrap_angle
from apex.coordinates.frenet import frenet_to_global
from apex.planning_reference.reference import PlanningReference
from apex.planning_reference.track import load_track

from .sandbox import ASSETS, ROOT, digest

NS = 10**9
GAMMA_ONE = "f1c582bb0667ae7aa8393c66eb0b811ad45ae9cdd9e496634f7c06015fdd27c4"
HISTORIES = {
    "Accepted M1 1.0.1 · corrected startup": "accepted",
    "Original M1 1.0.0 · activation rejected": "failed",
}


@lru_cache(maxsize=3)
def geometry(planning_sha256=profile.REFERENCE_HASH):
    if planning_sha256 == GAMMA_ONE:
        folder = ROOT / "configs/planning/task007b/gamma_1p000"
        feasibility = "strict"
    elif planning_sha256 == profile.REFERENCE_HASH:
        folder = installed_assets() / profile.REFERENCE
        feasibility = "advisory"
    else:
        raise ValueError(f"Replay requires a supported Planning reference SHA-256: {planning_sha256}")
    if (digest(folder / "planning_reference.csv") != planning_sha256
            or digest(folder / "track_source.json") != profile.TRACK_HASH):
        raise ValueError("Replay track or Planning reference differs from its pinned identity")
    track, _, identity = load_track(folder / "track_source.json")
    reference = PlanningReference(folder, track, identity, feasibility_policy=feasibility)
    boundaries = {k: [] for k in ("center", "left", "right")}
    for i in range(721):
        g = track.sample(track.length * i / 720)
        normal = (-sin(g.heading), cos(g.heading))
        boundaries["center"].append([g.x, g.y])
        boundaries["left"].append([g.x + g.left_width*normal[0], g.y + g.left_width*normal[1]])
        boundaries["right"].append([g.x - g.right_width*normal[0], g.y - g.right_width*normal[1]])
    with (folder / "planning_reference.csv").open() as stream:
        line = [[float(r["x_ref_m"]), float(r["y_ref_m"])] for r in csv.DictReader(stream)]
    return track, reference, boundaries, line


def node(state, planning_sha256=profile.REFERENCE_HASH):
    track, reference, _, _ = geometry(planning_sha256)
    _, _, _, heading, progress, lateral = state
    ref = reference.sample(progress)
    target = frenet_to_global(track, progress, ref["e_y_ref_m"], ref["e_psi_ref_rad"])
    actual = frenet_to_global(track, progress, lateral, heading)
    return dict(
        predicted_xy=[actual.x, actual.y], reference_xy=[target.x, target.y],
        lateral_error_m=lateral-ref["e_y_ref_m"],
        heading_error_rad=wrap_angle(heading-ref["e_psi_ref_rad"]),
        predicted_heading_rad=actual.psi, reference_heading_rad=target.psi,
    )


class Recording:
    def __init__(self, stem, prefix=None):
        self.stem = stem
        self.prefix = prefix or {}
        self.states = []
        self.events = []
        self.packets = {}
        self.requests = {}
        self.optimizer = {}
        self.preparations = {}
        self.activations = []
        self.disturbances = []
        self.jumps = []
        self.failure = None
        self.initial = None
        self.proposals = []
        self.applications = []
        self.crossings = []
        self.active = None
        self.queued = []
        self.last_time = 0
        self.offset = 0
        self.last_proposal = None
        self.stop = "Recording in progress"
        self.summary = None
        self.worker_wall_s = None
        self.planning_sha256 = profile.REFERENCE_HASH
        self.plant_parameters = {}
        self.wheel_times = []
        self.wheel_samples = []

    def add_wheel_sample(self, row):
        time = row["t"]
        if self.wheel_times and time < self.wheel_times[-1]:
            raise ValueError("Wheel telemetry is out of native order")
        self.wheel_times.append(time)
        self.wheel_samples.append(row)

    def dynamics_at(self, event_index=None):
        """Lookup the last available Mode A wheel sample at a recorded event."""
        if not self.events or not self.wheel_times:
            return None
        event = self.events[event_index if event_index is not None else -1]
        sample = event["wheel"]
        return self.wheel_samples[sample] if sample >= 0 else None

    def state(self, row, time):
        x = row["x"]
        vx, vy, yaw_rate, heading, progress, lateral = x
        track, reference, _, _ = geometry(self.planning_sha256)
        # Double-track journals carry the actual integrated world pose at
        # the same endpoint. Other journals use the canonical Frenet projection.
        wheel = self.wheel_samples[-1] if self.wheel_samples else {}
        if wheel.get("t") == round(time * NS) and wheel.get("truth") == x and "world" in wheel:
            px, py, psi = wheel["world"]
        else:
            pose = frenet_to_global(track, progress, lateral, heading)
            px, py, psi = pose.x, pose.y, pose.psi
        ref = reference.sample(progress)
        grip = row.get("grip", {})
        self.states.append(dict(
            time=time, x=px, y=py, psi=psi, vx=vx, vy=vy, r=yaw_rate,
            s_abs=progress, e_y=lateral, e_psi=heading,
            error_y=lateral-ref["e_y_ref_m"], error_psi=wrap_angle(heading-ref["e_psi_ref_rad"]),
            error_vx=vx-ref["v_ref_mps"], target_vx=ref["v_ref_mps"], active_nominal=row.get("active_nominal"),
            delta=row["u"][0], a_cmd=row["u"][1],
            max_utilization=row["utilization"], clearance=row["clearance"], grip=grip,
            front_utilization=grip.get("front") if not self.plant_parameters else None,
            rear_utilization=grip.get("rear") if not self.plant_parameters else None,
            jump_before=bool(self.jumps and time == self.jumps[-1]),
        ))

    def append(self, row):
        kind = row["event"]
        if kind == "slipx_sample":
            self.add_wheel_sample(row)
            return
        native_ns = row.get("t", row.get("endpoint_ns"))
        if native_ns is not None:
            if native_ns < self.last_time:
                raise ValueError("M1 journal is out of native order")
            self.last_time = native_ns
        t = self.last_time / NS
        plan = row.get("plan")
        displayed = {k: v for k, v in row.items() if k not in ("seed", "states", "controls")}
        if kind == "initial":
            self.initial = row
            self.planning_sha256 = row.get("planning_sha256", profile.REFERENCE_HASH)
            register = row.get("plant_register") or {}
            if register.get("quantities"):
                self.plant_parameters = register["quantities"]
        elif kind == "slipx_initial":
            self.plant_parameters = row["parameters"]
        elif kind == "optimizer_inspection":
            self.optimizer[plan] = row
            displayed = {k: v for k, v in displayed.items() if k != "observation"}
        elif kind in ("plant_state_kick", "observation_disturbance"):
            self.disturbances.append(dict(row, time=t))
            if kind == "plant_state_kick":
                self.jumps.append(t)
        elif kind == "state":
            self.state(row, t)
            displayed = None  # The complete native state is available from the state index.
        elif kind == "release":
            self.requests[plan] = row
        elif kind == "prepared":
            self.preparations[plan] = {"time": t, "preparation_wall_s": row["wall_s"]}
            stitch = self.requests[plan]["stitch"]
            nodes = [node(x, self.planning_sha256) for x in row["states"]]
            self.packets[plan] = dict(
                id=plan, completion=None, commitment=None, valid=True,
                xy=[n["predicted_xy"] for n in nodes], microscope=nodes,
                states=row["states"], controls=row["controls"],
                times=[(stitch + i*round(profile.NODE_PERIOD*NS))/NS for i in range(len(nodes))],
                diagnostics={"preparation_wall_s": row["wall_s"]},
            )
        elif kind == "completion":
            self.packets[plan]["completion"] = t
        elif kind == "commitment":
            self.packets[plan]["commitment"] = t
            self.queued.append(plan)
        elif kind == "activation":
            self.activations.append(dict(time=t, plan=plan, actual_error=row["actual_error"]))
            self.active = plan
            self.queued = [candidate for candidate in self.queued if candidate > plan]
        elif kind == "proposal":
            displayed.pop("tracker", None)
            trace = self.prefix.get(self.last_time, {})
            command = row["command"]
            nominal = row.get("nominal")
            tracker = row.get("tracker")
            self.last_proposal = dict(
                time=t, plan=plan, requested_delta=command[0], requested_a_cmd=command[1],
                nominal_delta=nominal[0] if nominal is not None else trace.get("nom_delta"),
                nominal_a_cmd=nominal[1] if nominal is not None else None,
                desired_delta=(tracker or {}).get("desired", [trace.get("desired")])[0],
                preview_interval_rad=(tracker or {}).get("preview_rad", trace.get("interval")),
                tracker_error=(tracker or {}).get("error", row.get("active_error", trace.get("error"))),
                tracker=tracker, lease_ns=row["lease"],
                reserve_s=row.get("reserve_s"),
            )
            self.proposals.append(self.last_proposal)
        elif kind == "application":
            receipt = row["receipt"]
            if self.last_proposal is None or round(self.last_proposal["time"] * NS) != receipt["proposal_id"]:
                raise ValueError("Actual receipt does not match its proposal")
            self.applications.append(dict(
                **{k: v for k, v in self.last_proposal.items() if k != "tracker"},
                application_time=t, **receipt["native_latched"],
            ))
        elif kind == "finish":
            self.state(dict(x=row["endpoint_x"], u=[self.states[-1]["delta"], self.states[-1]["a_cmd"]]
                            if not self.applications else [self.applications[-1]["delta"],
                            self.applications[-1]["a_cmd"]], **{k:row[k] for k in ("clearance", "utilization")}), t)
            crossing = row["crossing_ns"] / NS
            self.crossings.append(dict(time_s=crossing, interval_s=crossing, complete_circuit=True))
        elif kind in ("failure", "run_failed", "authority_stop", "slipx_interval_rejected", "cancelled"):
            self.stop = row.get("reason") or row.get("handoff", "Cancelled at native event boundary")
            if kind != "cancelled":
                self.failure = row
            self.active = None
            self.queued = []
        elif kind == "summary":
            self.summary = row
            self.stop = row.get("stop_reason", "Recorded lap completed")
        elif kind == "worker_exit":
            self.worker_wall_s = row["worker_wall_s"]
        self.events.append(dict(
            time=t, native_ns=native_ns, kind=kind, raw=displayed,
            state=len(self.states)-1, active=self.active, queued=self.queued[:],
            proposal=len(self.proposals)-1, application=len(self.applications)-1,
            wheel=bisect_right(self.wheel_times, self.last_time)-1,
        ))

    def tail(self, path):
        if not path.is_file():
            return
        with path.open("rb") as stream:
            stream.seek(self.offset)
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                self.append(json.loads(line))
                self.offset += len(line)

    def payload(self, label):
        track, _, boundaries, planning = geometry(self.planning_sha256)
        contact_keys = ("lf_m", "lr_m", "front_track_m", "rear_track_m")
        footprint = {key: self.plant_parameters[key] for key in contact_keys if key in self.plant_parameters}
        return dict(
            run_id=self.stem, states=self.states, events=self.events, proposals=self.proposals,
            controls=self.applications, packets=list(self.packets.values()), jumps=self.jumps,
            track=boundaries, planning_reference=planning,
            coverage=dict(samples=len(self.states), stop_reason=self.stop),
            meta=dict(
                m1=True, label=label, track_length_m=track.length, native_samples_total=len(self.states),
                sectors=[], lap_crossings=self.crossings,
                grip_kind="wheel" if self.plant_parameters else "axle",
                footprint=footprint if len(footprint) == len(contact_keys) else None,
                microscope_status="Reconstructed XY and Planning errors from retained Frenet states",
                disturbances=[row for row in self.disturbances if row["first"]],
                limits=dict(
                    steering_rad=[profile.LOWER[0], profile.UPPER[0]],
                    fx_over_m_mps2=[profile.LOWER[1], profile.UPPER[1]],
                    steering_slew_rad_s=profile.PHYSICAL_RATE, peak_combined_utilization=1.0,
                    min_cg_clearance_m=0.0, activation_error_bounds_si=profile.CONTINUITY,
                    command_period_s=profile.TRACKER_PERIOD,
                ),
            ),
        )


@lru_cache(maxsize=2)
def history(stem):
    trace = "corrected-prefix" if stem == "accepted" else "failed-tracking"
    with gzip.open(ASSETS / f"{trace}.jsonl.gz", "rt") as stream:
        prefix = {round(row["t"]*NS): row for row in map(json.loads, stream)}
    recording = Recording(stem, prefix)
    with gzip.open(ASSETS / f"{stem}.jsonl.gz", "rt") as stream:
        for line in stream:
            recording.append(json.loads(line))
    return recording
