"""Offline quasi-steady enrichment; immutable provenance-bound periodic cache."""

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import least_squares

from apex.physics_v2.config import identity
from apex.physics_v2.plant import DynamicBicycleV2
from apex.physics_v2.tire import TirePhysicsV2
from apex.state import StateIndex as S

VERSION = "apex.quasi_steady_reference.v2.1"
CHANNELS = ["vy_ref_mps", "r_ref_radps", "e_psi_ref_rad", "delta_ref_rad", "a_ref_mps2"]
DEFECT_SCALES = np.array([1, 1, 5, 1, 1, 1])


def binding(source, parameters, tire, configuration):
    model_root = Path(__file__).parent
    package = model_root.parent
    dependencies = sorted(
        set(model_root.glob("*.py"))
        | set((package / "models").rglob("*.py"))
        | set((package / "track").glob("*.py"))
        | set((package / "coordinates").glob("*.py"))
        | {package / "state.py", package / "control/mpc/symbolic_model.py"}
    )
    return dict(
        schema=VERSION,
        model={
            "version": "physics-refinement-v2.1",
            "sha256": {
                str(path.relative_to(package)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in dependencies
            },
        },
        source=identity(
            dict(
                manifest=source.manifest,
                channels=source.frame.to_dict(orient="list"),
                interpolation={
                    name: {"knots": spline.x.tolist(), "coefficients": spline.c.tolist()}
                    for name, spline in source.splines.items()
                    if hasattr(spline, "x") and hasattr(spline, "c")
                },
            )
        ),
        track=source.manifest["track_sha256"],
        vehicle=identity(asdict(parameters)),
        tire=identity(asdict(tire)),
        configuration=configuration,
    )


class EnrichedReference:
    def __init__(self, source, payload, expected_binding):
        if payload["binding"] != expected_binding:
            raise ValueError("Stale enriched reference; regenerate before motion")
        if payload["sha256"] != identity({k: v for k, v in payload.items() if k != "sha256"}):
            raise ValueError("Corrupt enriched reference cache")
        self.source, self.payload = source, payload
        self.length, self.track = source.length, source.track
        self.manifest = {
            **source.manifest,
            "enrichment": payload["binding"],
            "heading_semantics": "body heading = course heading - beta",
        }
        self.s = np.asarray(payload["s_m"], float)
        self.values = np.asarray(payload["values"], float)
        if self.s[0] != 0 or self.s[-1] != self.length or np.any(np.diff(self.s) <= 0):
            raise ValueError("Invalid enriched cache grid")
        if self.values.shape != (len(self.s), len(CHANNELS)) or not np.isfinite(self.values).all():
            raise ValueError("Invalid enriched cache channels")
        self.spline = CubicSpline(self.s, self.values, bc_type="periodic")
        self.s.setflags(write=False)
        self.values.setflags(write=False)

    def sample(self, progress):
        result = self.source.sample(progress)
        result.update(zip(CHANNELS, map(float, self.spline(progress % self.length))))
        result["beta_ref_rad"] = float(np.arctan2(result["vy_ref_mps"], result["v_ref_mps"]))
        return result

    def __call__(self, progress):
        return self.source(progress)

    def save(self, path):
        path = Path(path)
        with path.open("x") as stream:
            json.dump(self.payload, stream, indent=2, allow_nan=False)
            stream.write("\n")


def load_cache(path, source, parameters, tire, *, max_spacing=0.1):
    configuration = dict(method="quasi_steady", max_spacing_m=max_spacing)
    return EnrichedReference(
        source, json.loads(Path(path).read_text()), binding(source, parameters, tire, configuration)
    )


def reference_state(source, parameters, progress):
    ref = source.sample(progress)
    return np.array(
        [
            ref["v_ref_mps"],
            ref.get("vy_ref_mps", 0),
            ref.get("r_ref_radps", ref["v_ref_mps"] * ref["kappa_ref_1pm"]),
            ref["e_psi_ref_rad"],
            progress,
            ref["e_y_ref_m"],
        ]
    ), np.array(
        [
            ref.get("delta_ref_rad", np.arctan(parameters.wheelbase * ref["kappa_ref_1pm"])),
            ref["a_ref_mps2"],
        ]
    )


def defects(reference, parameters, tire, progress):
    """Compare actual spatial reference derivatives with independent plant f."""
    plant = DynamicBicycleV2(parameters, reference.track, tire_physics=tire)
    defects, utilizations, rates = [], [], []
    h = 1e-4
    for s in progress:
        x, u = reference_state(reference, parameters, s)
        dx = plant.derivative(x, u)
        xp, up = reference_state(reference, parameters, s + h)
        xm, um = reference_state(reference, parameters, s - h)
        desired = (xp - xm) / (2 * h) * dx[S.S_ABS]
        residual = dx - desired
        d = plant.diagnostics(x, u)
        defects.append(residual)
        utilizations.append(max(d.front_combined_utilization, d.rear_combined_utilization))
        rates.append(abs((up[0] - um[0]) / (2 * h) * dx[S.S_ABS]))
    residual = np.asarray(defects)
    return dict(
        rms_by_channel=np.sqrt(np.mean(residual**2, axis=0)).tolist(),
        max_abs_by_channel=np.max(abs(residual), axis=0).tolist(),
        normalized_rms=float(np.sqrt(np.mean((residual / DEFECT_SCALES) ** 2))),
        max_utilization=float(max(utilizations)),
        max_steering_rate_radps=float(max(rates)),
    )


def preprocess(source, parameters, tire=TirePhysicsV2(), *, max_spacing=0.1):
    if source.manifest["speed_semantics"] != "body_longitudinal_mps":
        raise ValueError("Unreviewed Planning speed semantics")
    if not np.isfinite(max_spacing) or not 0.01 <= max_spacing <= 0.1:
        raise ValueError("Reference grid spacing outside studied range")
    p = parameters
    plant = DynamicBicycleV2(p, source.track, tire_physics=tire)
    grid = np.linspace(0, source.length, max(8, int(np.ceil(source.length / max_spacing))) + 1)
    rows = []
    last = np.zeros(2)
    for s in grid[:-1]:
        ref = source.sample(s)
        vx, kr = ref["v_ref_mps"], ref["kappa_ref_1pm"]
        g = source.track.sample(s)
        vxs = float(source.splines["v_ref_mps"](s, 1))

        def candidate(z):
            beta, delta = z
            vy = vx * np.tan(beta)
            r = vx / np.cos(beta) * kr
            epsi = ref["e_psi_ref_rad"] - beta
            ds = (
                vx
                / np.cos(beta)
                * np.cos(ref["e_psi_ref_rad"])
                / (1 - g.curvature * ref["e_y_ref_m"])
            )
            a = vxs * ds - r * vy
            return np.array([vx, vy, r, epsi, s, ref["e_y_ref_m"]]), np.array([delta, a])

        def residual(z):
            x, u = candidate(z)
            return plant.derivative(x, u)[[S.VY, S.YAW_RATE]] / [1, 5]

        solution = least_squares(
            residual,
            last,
            bounds=([-0.3, -p.maximum_steering_angle], [0.3, p.maximum_steering_angle]),
            xtol=1e-11,
            ftol=1e-11,
            gtol=1e-11,
            max_nfev=80,
        )
        if not solution.success or np.max(abs(solution.fun)) > 1e-7:
            raise ValueError(f"Infeasible quasi-steady reference at s={s:.6g}: {solution.message}")
        x, u = candidate(solution.x)
        rows.append([x[S.VY], x[S.YAW_RATE], x[S.E_PSI], u[0], u[1]])
        last = solution.x
    rows.append(rows[0])
    configuration = dict(method="quasi_steady", max_spacing_m=max_spacing)
    record = dict(binding=binding(source, p, tire, configuration), s_m=grid.tolist(), values=rows)
    record["sha256"] = identity(record)
    result = EnrichedReference(source, record, record["binding"])
    dense = np.sort(np.r_[grid[:-1], (grid[:-1] + grid[1:]) / 2])
    record.pop("sha256")
    record["diagnostics"] = defects(result, p, tire, dense)
    record["geometric_diagnostics"] = defects(source, p, tire, dense)
    ratio = record["diagnostics"]["normalized_rms"] / max(
        record["geometric_diagnostics"]["normalized_rms"], 1e-15
    )
    record["mathematical_gate_pass"] = bool(
        ratio <= 0.7
        and record["diagnostics"]["max_steering_rate_radps"] <= p.maximum_steering_rate
        and record["diagnostics"]["max_utilization"] <= 1 + 1e-12
    )
    record["defect_ratio"] = ratio
    record["sha256"] = identity(record)
    return EnrichedReference(source, record, record["binding"])
