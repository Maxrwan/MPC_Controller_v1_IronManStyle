"""Immutable supported Frenet references, sharing the authoritative track corridor."""

import hashlib
import json
import math
from copy import deepcopy

from .wire import InterfaceError, fields, identity, number

COLUMNS = ("s_abs_m", "e_y_ref_m", "e_psi_ref_rad", "kappa_ref_1pm", "vx_ref_mps", "a_ref_mps2")


class ExternalReference:
    def __setattr__(self, name, value):
        if getattr(self, "_sealed", False):
            raise AttributeError("IMMUTABLE_REFERENCE")
        object.__setattr__(self, name, value)

    def __init__(self, message, track, *, frame):
        fields(
            message,
            (
                "schema",
                "reference_id",
                "track_id",
                "frame_id",
                "semantics",
                "coverage",
                "activation",
                "samples",
                "provenance",
            ),
        )
        if message["schema"] != "apex.reference/2":
            raise InterfaceError("REFERENCE_SCHEMA")
        identity(message["reference_id"])
        identity(message["provenance"])
        if message["track_id"] != track.track_id or message["frame_id"] != frame:
            raise InterfaceError("REFERENCE_IDENTITY_MISMATCH")
        if message["semantics"] != {
            "coordinates": "centerline_frenet_left_positive",
            "velocity": "body_longitudinal_mps",
            "corridor": "authoritative_track",
            "interpolation": "linear_unwrapped_heading",
            "dynamic_reference": "zero_sideslip_geometric",
        }:
            raise InterfaceError("REFERENCE_SEMANTICS_UNSUPPORTED")
        coverage = fields(message["coverage"], ("kind", "start_m", "end_m"))
        kind, start, end = coverage["kind"], number(coverage["start_m"]), number(coverage["end_m"])
        if kind not in ("finite", "periodic") or start < 0 or end <= start:
            raise InterfaceError("REFERENCE_COVERAGE")
        if kind == "periodic" and (start != 0 or abs(end - track.length) > 1e-10):
            raise InterfaceError("PERIOD_MISMATCH")
        activation = fields(message["activation"], ("valid_from", "valid_until"))
        begins = number(activation["valid_from"])
        expires = activation["valid_until"]
        if begins < 0 or expires is not None and number(expires) <= begins:
            raise InterfaceError("REFERENCE_ACTIVATION")
        rows = message["samples"]
        if not isinstance(rows, list) or not 2 <= len(rows) <= 20000:
            raise InterfaceError("REFERENCE_SAMPLE_LIMIT")
        table = []
        for row in rows:
            fields(row, COLUMNS)
            values = [number(row[k]) for k in COLUMNS]
            s, ey, epsi, curvature, vx, acceleration = values
            g = track.sample(s % track.length)
            if not 0.5 <= vx <= 6 or abs(epsi) > math.pi or math.cos(epsi) <= 0.2:
                raise InterfaceError("REFERENCE_FORWARD_DOMAIN")
            if (
                1 - g.curvature * ey <= 0.1
                or not -g.right_width + 0.08 <= ey <= g.left_width - 0.08
            ):
                raise InterfaceError("REFERENCE_CORRIDOR_OR_FRENET_DOMAIN")
            if acceleration != 0:
                raise InterfaceError("ONLY_EXPLICIT_ZERO_FORCE_REFERENCE_SUPPORTED")
            if table and (s <= table[-1][0] or abs(epsi - table[-1][2]) > math.pi):
                raise InterfaceError("REFERENCE_DISCONTINUOUS_OR_REORDERED")
            table.append(tuple(values))
        if (
            table[0][0] != start
            or (kind == "finite" and table[-1][0] != end)
            or (kind == "periodic" and not table[-1][0] < end)
        ):
            raise InterfaceError("REFERENCE_ENDPOINTS")
        gaps = [b[0] - a[0] for a, b in zip(table, table[1:])]
        if kind == "periodic":
            gaps.append(end - table[-1][0])
            if abs(table[-1][2] - table[0][2]) > math.pi:
                raise InterfaceError("REFERENCE_SEAM_HEADING")
        if max(gaps) > 0.0501:
            raise InterfaceError("REFERENCE_TOO_SPARSE")
        self._json = json.dumps(
            deepcopy(message), allow_nan=False, sort_keys=True, separators=(",", ":")
        )
        self.sha256 = hashlib.sha256(self._json.encode()).hexdigest()
        self.reference_id = message["reference_id"]
        self.kind, self.start, self.end = kind, start, end
        self.valid_from, self.valid_until = begins, expires
        self._table, self.track = tuple(table), track
        self._sealed = True

    @property
    def manifest(self):
        return {
            "reference_id": self.reference_id,
            "sha256": self.sha256,
            "kind": self.kind,
            "dynamic_feasibility": "NOT_ESTABLISHED",
        }

    def message(self):
        return json.loads(self._json)

    def valid_at(self, now):
        if now < self.valid_from or self.valid_until is not None and now >= self.valid_until:
            raise InterfaceError("REFERENCE_NOT_ACTIVE_OR_EXPIRED")

    def sample(self, s_abs):
        from bisect import bisect_right

        if isinstance(s_abs, bool):
            raise InterfaceError("FINITE_NUMBER_REQUIRED")
        s = float(s_abs)
        if not math.isfinite(s):
            raise InterfaceError("FINITE_NUMBER_REQUIRED")
        if self.kind == "periodic":
            s %= self.end
        elif s < self.start or s > self.end:
            raise InterfaceError("FINITE_REFERENCE_PREVIEW_EXHAUSTED")
        rows = self._table
        index = min(max(0, bisect_right([x[0] for x in rows], s) - 1), len(rows) - 1)
        left = rows[index]
        right = (
            rows[index + 1]
            if index + 1 < len(rows)
            else ((self.end, *rows[0][1:]) if self.kind == "periodic" else left)
        )
        ratio = 0 if left[0] == right[0] else (s - left[0]) / (right[0] - left[0])
        values = [a + ratio * (b - a) for a, b in zip(left[1:], right[1:])]
        return dict(
            zip(("e_y_ref_m", "e_psi_ref_rad", "kappa_ref_1pm", "v_ref_mps", "a_ref_mps2"), values)
        )

    def __call__(self, s_abs):
        return self.sample(s_abs)["v_ref_mps"]


def levine_message(root, track, provider, *, reference_id="levine-conservative-v1"):
    from pathlib import Path

    from apex.preintegration.profile import sha
    from apex.sim_ready.reference import RESOURCE

    rows = [{k: float(v) for k, v in zip(COLUMNS, [*row[:4], row[4], 0])} for row in provider.table]
    return {
        "schema": "apex.reference/2",
        "reference_id": reference_id,
        "track_id": track.track_id,
        "frame_id": "map",
        "semantics": {
            "coordinates": "centerline_frenet_left_positive",
            "velocity": "body_longitudinal_mps",
            "corridor": "authoritative_track",
            "interpolation": "linear_unwrapped_heading",
            "dynamic_reference": "zero_sideslip_geometric",
        },
        "coverage": {"kind": "periodic", "start_m": 0, "end_m": track.length},
        "activation": {"valid_from": 0, "valid_until": None},
        "samples": rows,
        "provenance": sha(
            Path(root) / RESOURCE / "LEVINE_DATA_EXPORT/reference/planning_reference.csv"
        ),
    }
