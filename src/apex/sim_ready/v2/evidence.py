"""Bounded append-only evidence. Full-history derivation occurs only after execution."""

import csv
import hashlib
import json
import math
import struct
from dataclasses import asdict, is_dataclass
from pathlib import Path

from .wire import STATES

TABLES = {
    "feedback": (
        "session",
        "sample_id",
        "valid_time",
        "event_time",
        "arrival_time",
        "clock_id",
        "frame_id",
        "track_id",
        *STATES,
        "health",
        "uncertainty",
    ),
    "truth": ("time", *STATES, "X", "Y", "psi", "provenance", "physical_observation"),
    "commands": (
        "time",
        "stage",
        "application_id",
        "proposal_id",
        "plan_id",
        "reference_id",
        "reference_sha256",
        "requested_delta",
        "requested_a_cmd",
        "validated_delta",
        "validated_a_cmd",
        "native_latched",
        "translated_command",
        "physical_observation",
        "disposition",
    ),
    "tracking": (
        "time",
        "reference_id",
        "planning_ey_error",
        "planning_epsi_error",
        "planning_vx_error",
        "plan_id",
        *("nominal_" + k + "_error" for k in STATES),
    ),
    "prediction_errors": (
        "plan_id",
        "reference_id",
        "origin",
        "prediction_time",
        "status",
        *(k + "_error" for k in STATES),
    ),
    "localization_errors": ("time", *(k + "_error" for k in STATES)),
    "timing": (
        "time",
        "operation",
        "wall_seconds",
        "cpu_seconds",
        "step_wall_seconds",
        "logical_available_time",
        "transport_wall_seconds",
    ),
    "authority": ("time", "plan_id", "reserve_seconds", "category"),
}


def encode(value):
    if is_dataclass(value):
        return asdict(value)
    if hasattr(value, "tolist"):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(type(value).__name__)


def thaw(value):
    if isinstance(value, tuple):
        if value and all(
            isinstance(x, tuple) and len(x) == 2 and isinstance(x[0], str) for x in value
        ):
            return {k: thaw(v) for k, v in value}
        return [thaw(x) for x in value]
    return value


def preserve_nonfinite(value):
    """Lossless diagnostic JSON tags; this function never supplies controller inputs."""
    if is_dataclass(value):
        value = asdict(value)
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, float) and not math.isfinite(value):
        return {"schema": "apex.ieee754/1", "float64_le_hex": struct.pack("<d", value).hex()}
    if isinstance(value, dict):
        return {key: preserve_nonfinite(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [preserve_nonfinite(item) for item in value]
    return value


class Evidence:
    def __init__(self, directory, manifest, *, max_bytes=134217728, max_packets=1000):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=False)
        self.max_bytes, self.bytes, self.max_packets = max_bytes, 0, max_packets
        self.streams, self.writers, self.packet_arrays, self.packet_index = {}, {}, {}, []
        self.active_samples, self.estimates, self.truth_rows, self.references = [], [], [], {}
        self.finished, self.session = False, None
        self.write_json("manifest.json", {"schema": "apex.evidence/2", **manifest})
        self.write_json(
            "summary.json",
            {
                "status": "OPEN_OR_INTERRUPTED",
                "limitations": ["Execution may be incomplete; inspect raw append-only files."],
            },
        )
        for kind, columns in TABLES.items():
            stream = (self.directory / (kind + ".csv")).open("w", newline="")
            self.streams[kind] = stream
            writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="raise")
            writer.writeheader()
            self.writers[kind] = writer
        for name in ("preparations", "handoffs", "events", "physics", "actuator"):
            self.streams[name] = (self.directory / (name + ".jsonl")).open("w")
        (self.directory / "references").mkdir()
        (self.directory / "plots").mkdir()
        self.write_json(
            "packet_index.json",
            {"schema": "apex.packets/2", "packets": [], "state": "OPEN_OR_INTERRUPTED"},
        )

    def _charge(self, size):
        if self.finished or self.bytes + size > self.max_bytes:
            raise ValueError("EVIDENCE_OUTPUT_LIMIT_OR_CLOSED")
        self.bytes += size

    def write_json(self, name, value):
        text = json.dumps(value, default=encode, allow_nan=False, sort_keys=True, indent=2) + "\n"
        self._charge(len(text.encode()))
        (self.directory / name).write_text(text)

    def json(self, kind, value):
        text = (
            json.dumps(preserve_nonfinite(value), default=encode, allow_nan=False, sort_keys=True)
            + "\n"
        )
        self._charge(len(text.encode()))
        self.streams[kind].write(text)
        self.streams[kind].flush()

    def row(self, kind, value):
        row = {
            k: json.dumps(v, default=encode, allow_nan=False, sort_keys=True)
            if isinstance(v, (dict, list, tuple))
            else v
            for k, v in value.items()
        }
        self._charge(sum(len(str(v)) for v in row.values()) + len(TABLES[kind]) * 4)
        self.writers[kind].writerow(row)
        self.streams[kind].flush()

    def control_event(self, event):
        self.session = event.session
        value = asdict(event)
        value["details"] = thaw(event.details)
        self.json("events", value)
        if event.operation in (
            "offer",
            "completion",
            "release",
            "urgent_replan",
            "availability_scheduled",
        ):
            self.json("handoffs", value)

    def reference(self, reference):
        self.references[reference.sha256] = reference
        self.write_json("references/" + reference.sha256 + ".json", reference.message())

    def received_feedback(self, message):
        try:
            value = json.loads(json.dumps(message, default=encode, allow_nan=False))
        except (TypeError, ValueError):
            value = {"invalid_non_json_representation": repr(message)[:2048]}
        self.json("events", {"operation": "feedback_received", "original_message": value})

    def feedback(self, message):
        self.row(
            "feedback",
            {
                "session": self.session,
                **{
                    k: message.get(k)
                    for k in TABLES["feedback"]
                    if k not in STATES and k != "session"
                },
                **message["state"],
            },
        )
        self.estimates.append((message["valid_time"], tuple(message["state"][k] for k in STATES)))
        if len(self.estimates) > 20001:
            raise ValueError("EVIDENCE_SAMPLE_LIMIT")

    def truth(self, time, state, *, world=None, provenance, physical_observation=None):
        from .wire import number

        time, state = number(time), tuple(number(x) for x in state)
        if len(state) != 6 or time < 0 or self.truth_rows and time <= self.truth_rows[-1][0]:
            raise ValueError("TRUTH_CHRONOLOGY_OR_STATE")
        self.row(
            "truth",
            {
                "time": time,
                **dict(zip(STATES, state)),
                **(world or {}),
                "provenance": provenance,
                "physical_observation": physical_observation,
            },
        )
        self.truth_rows.append((time, state))
        if len(self.truth_rows) > 40001:
            raise ValueError("TRUTH_SAMPLE_LIMIT")

    def command(self, output, reference, packet, diagnostic):
        self.row(
            "commands",
            {
                "time": output.time,
                "stage": output.stage,
                "proposal_id": output.proposal_id,
                "plan_id": output.plan_id,
                "reference_id": reference["reference_id"],
                "reference_sha256": reference["sha256"],
                "requested_delta": output.requested[0],
                "requested_a_cmd": output.requested[1],
                "validated_delta": output.command[0],
                "validated_a_cmd": output.command[1],
                "disposition": "AWAITING_APPLICATION",
            },
        )
        self.row(
            "authority",
            {
                "time": output.time,
                "plan_id": packet.plan_id,
                "reserve_seconds": packet.horizon_end_time - output.time,
                "category": "active",
            },
        )
        nominal = tuple(packet.sample(output.time)[0])
        self.active_samples.append((output.time, reference["sha256"], packet.plan_id, nominal))

    def actuator(self, record):
        """Separate versioned translated/diagnostic records; never native history."""
        self.json("actuator", {"schema": "apex.actuator-evidence/1", "record": record})

    def application(self, message, *, prelaunch):
        self.row(
            "commands",
            {
                "time": message["application_time"],
                "stage": "prelaunch_report" if prelaunch else "application_report",
                "application_id": message["application_id"],
                "proposal_id": message["proposal_id"],
                **{
                    k: message.get(k)
                    for k in (
                        "native_latched",
                        "translated_command",
                        "physical_observation",
                        "disposition",
                    )
                },
            },
        )

    def timing(self, time, operation, wall, step_wall=None, **values):
        self.row(
            "timing",
            {
                "time": time,
                "operation": operation,
                "wall_seconds": wall,
                "step_wall_seconds": step_wall,
                **values,
            },
        )

    def preparation(self, ticket, sample, applied, reference, packet, diagnostic, controller):
        prediction = getattr(controller, "last_prediction", None)
        self.json(
            "preparations",
            {
                "schema": "apex.preparation/2",
                "ticket": asdict(ticket),
                "feedback": asdict(sample),
                "actual_preceding_input": applied,
                "reference": reference.manifest,
                "diagnostics": diagnostic,
                "prediction": prediction,
                "packet_plan_id": None if packet is None else packet.plan_id,
            },
        )
        self.timing(
            ticket.release_time,
            "preparation",
            ticket.wall_seconds,
            cpu_seconds=ticket.cpu_seconds,
            logical_available_time=ticket.available_time,
        )
        if packet is not None:
            if len(self.packet_index) >= self.max_packets:
                raise ValueError("PACKET_LIMIT")
            key = "p" + str(len(self.packet_index))
            arrays, metadata = {}, {}
            for name, value in vars(packet).items():
                if hasattr(value, "shape"):
                    self._charge(value.nbytes * 2)
                    self.packet_arrays[key + "_" + name] = value.copy()
                    arrays[name] = key + "_" + name
                else:
                    metadata[name] = value
            self.packet_index.append(
                {
                    "key": key,
                    "session": ticket.session,
                    "reference": reference.manifest,
                    "arrays": arrays,
                    "metadata": metadata,
                    "disposition": "PENDING",
                }
            )
            # Durable raw packet evidence is retained even if final aggregation is interrupted.
            self.json(
                "preparations",
                {
                    "kind": "original_packet",
                    "key": key,
                    "session": ticket.session,
                    "reference": reference.manifest,
                    "packet": packet.as_dict(),
                },
            )

    def packet_disposition(self, plan_id, status, time, reasons=()):
        for row in reversed(self.packet_index):
            if row["metadata"]["plan_id"] == plan_id and row["session"] == self.session:
                row["disposition"], row["offer_time"], row["reasons"] = status, time, list(reasons)
                break

    def finalize(self, summary):
        if self.finished:
            return
        import numpy as np

        from apex.coordinates.angles import wrap_angle

        np.savez_compressed(self.directory / "packets.npz", **self.packet_arrays)
        self.write_json(
            "packet_index.json",
            {"schema": "apex.packets/2", "packets": self.packet_index, "state": "FINALIZED"},
        )
        times = np.array([t for t, _ in self.truth_rows])
        states = np.array([x for _, x in self.truth_rows])

        def at(t):
            if not len(times) or t < times[0] - 1e-10 or t > times[-1] + 1e-10:
                return None
            result = np.array(
                [
                    np.interp(t, times, np.unwrap(states[:, i]) if i == 3 else states[:, i])
                    for i in range(6)
                ]
            )
            return result

        def errors(actual, nominal):
            result = np.asarray(actual) - nominal
            result[3] = wrap_angle(result[3])
            return result

        localization = []
        for t, x in self.estimates:
            truth = at(t)
            if truth is not None:
                error = errors(x, truth)
                localization.append(error)
                self.row(
                    "localization_errors",
                    {"time": t, **dict(zip((k + "_error" for k in STATES), error))},
                )
        tracking = []
        for t, reference_hash, plan_id, nominal in self.active_samples:
            truth = at(t)
            if truth is None:
                continue
            reference = self.references[reference_hash]
            try:
                ref = reference.sample(truth[4])
            except ValueError:
                continue
            error = errors(truth, nominal)
            row = {
                "time": t,
                "reference_id": reference.reference_id,
                "planning_ey_error": truth[5] - ref["e_y_ref_m"],
                "planning_epsi_error": wrap_angle(truth[3] - ref["e_psi_ref_rad"]),
                "planning_vx_error": truth[0] - ref["v_ref_mps"],
                "plan_id": plan_id,
                **dict(zip(("nominal_" + k + "_error" for k in STATES), error)),
            }
            tracking.append(row)
            self.row("tracking", row)
        predicted, censored = 0, 0
        for packet in self.packet_index:
            arrays = packet["arrays"]
            for t, nominal in zip(
                self.packet_arrays[arrays["timestamps"]], self.packet_arrays[arrays["states"]]
            ):
                truth = at(t)
                row = {
                    "plan_id": packet["metadata"]["plan_id"],
                    "reference_id": packet["reference"]["reference_id"],
                    "origin": packet["metadata"]["planner_release_time"],
                    "prediction_time": t,
                    "status": "CENSORED_NO_TRUTH" if truth is None else "OBSERVED",
                }
                if truth is not None:
                    row.update(zip((k + "_error" for k in STATES), errors(truth, nominal)))
                    predicted += 1
                else:
                    censored += 1
                self.row("prediction_errors", row)
        metrics = {
            "localization_rms": None
            if not localization
            else dict(zip(STATES, np.sqrt(np.mean(np.square(localization), axis=0)).tolist())),
            "planning_lateral_rms_m": None
            if not tracking
            else float(np.sqrt(np.mean([x["planning_ey_error"] ** 2 for x in tracking]))),
            "planning_heading_rms_rad": None
            if not tracking
            else float(np.sqrt(np.mean([x["planning_epsi_error"] ** 2 for x in tracking]))),
        }
        self.write_json(
            "summary.json",
            {
                "schema": "apex.summary/2",
                **summary,
                "feedback_records": len(self.estimates),
                "truth_records": len(self.truth_rows),
                "packets": len(self.packet_index),
                "prediction_observed": predicted,
                "prediction_censored": censored,
                "metrics": metrics,
                "unavailable": [
                    "external Gym actuator state",
                    "measured plant axle tire forces",
                    "full-body physical clearance",
                ],
            },
        )
        self.write_json(
            "plots/availability.json",
            {
                "generated_by": "scripts/sim_ready/v2/plots.py after execution",
                "unavailable": [
                    "Measured tire utilization and footprint clearances require "
                    "independent observations."
                ],
            },
        )
        for stream in self.streams.values():
            stream.close()
        self.finished = True
        files = {
            str(p.relative_to(self.directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in self.directory.rglob("*")
            if p.is_file() and p.name != "CHECKSUMS.sha256"
        }
        (self.directory / "CHECKSUMS.sha256").write_text(
            "".join(h + "  " + n + "\n" for n, h in sorted(files.items()))
        )
