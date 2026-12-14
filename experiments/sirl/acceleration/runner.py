"""Reusable, default-denied experiment runner for a subsequently reviewed integrated controller.

No subprocess, source selection, controller construction or legacy budget file access lives here.
The consolidated-controller executor supplies real execution and authoritative recording adapters.
"""

from dataclasses import asdict, dataclass
from time import perf_counter
from uuid import uuid4

import numpy as np

from ..config import SOURCE
from ..w2a.acceptance import nondegradation
from .adapters import kinematic_identity
from .config import AccelerationConfig
from .core import admit
from .evaluation import evaluate_candidate
from .reference import overlay

V2_REVIEW = "2d8697ed5ccb0decc8ec02979328808ae48e1c74"


@dataclass(frozen=True)
class ExecutionGrant:
    integrated_revision: str
    review_id: str
    allocation_id: str
    maximum_wall_s: float
    maximum_attempts: int

    def validate(self):
        if (
            len(self.integrated_revision) != 40
            or any(c not in "0123456789abcdef" for c in self.integrated_revision)
            or self.integrated_revision in (SOURCE, V2_REVIEW)
            or not self.review_id
            or not self.allocation_id
            or not np.isfinite(self.maximum_wall_s)
            or self.maximum_wall_s <= 0
            or self.maximum_attempts < 10
        ):
            raise ValueError(
                "Subsequently reviewed integrated revision and fresh adequate allocation required"
            )


@dataclass(frozen=True)
class TrialSpec:
    run_id: str
    name: str
    controller_revision: str
    reference_id: str
    reference: object
    kind: str
    required_coverage_m: tuple
    diagnostic_only: bool = False


@dataclass(frozen=True)
class TrialOutcome:
    run_id: str
    name: str
    controller_revision: str
    reference_id: str
    record_id: str
    wall_s: float
    eligible: bool
    coverage_m: tuple
    report: dict
    observation: object = None


@dataclass(frozen=True)
class ProbePair:
    corrective: object
    corrective_id: str
    opposite: object
    opposite_id: str
    mask: tuple
    weights: tuple
    length_m: float
    support_m: tuple


def prepare_probes(provider, basis, proposal):
    if (
        proposal.status != "PREPARED"
        or proposal.provider_id != provider.id
        or proposal.basis_id != basis.id
    ):
        raise ValueError("Admitted acceleration proposal required")
    old = np.asarray(proposal.previous)
    delta = np.asarray(proposal.weights) - old
    admit(basis, proposal.weights, provider.envelope(basis), old)
    opposite = old - delta
    admit(basis, opposite, provider.envelope(basis), old, diagnostic=True)
    correct_ref = overlay(provider, basis, proposal.weights, previous=old)
    other_ref = overlay(provider, basis, opposite, previous=old, diagnostic=True)
    # Every basis span with a numerically resolvable contribution is included. Full-lap
    # probes deliberately cover all supports and downstream effects, including lap seam.
    curve = basis.spline(delta)
    from ..velocity.polynomial import bernstein

    b = bernstein(curve, curve.x)
    selected = np.any(abs(b) > basis.config.tolerance, axis=1)
    support = tuple(
        (float(a), float(b)) for a, b, active in zip(curve.x[:-1], curve.x[1:], selected) if active
    )
    return ProbePair(
        correct_ref,
        correct_ref.reference_id,
        other_ref,
        other_ref.reference_id,
        proposal.mask,
        proposal.weights,
        basis.length,
        support,
    )


def run(
    executor,
    grant,
    baseline_a,
    baseline_b,
    prepare_candidate,
    basis,
    *,
    approach_m,
    preview_m,
    exit_m,
    preparation_wall_s=0.0,
):
    """A/B fresh health+pairs, equal/opposite full pairs, C retention of corrective pair.

    Corrective full probes are prospectively the C candidate records, avoiding duplicate
    laps. Opposite probes are diagnostic only and can never become the retained reference.
    """
    if grant is None or executor is None:
        raise ValueError("Execution deferred: integrated review/executor/allocation absent")
    grant.validate()
    if basis.config != AccelerationConfig():
        raise ValueError("Changed research settings require a separately reviewed protocol")
    if (
        not baseline_a.kinematic_id
        or baseline_a.kinematic_id != baseline_b.kinematic_id
        or baseline_a.original_target_id != baseline_b.original_target_id
    ):
        raise ValueError("A/B original target or non-acceleration nominal channels differ")
    if executor.controller_revision != grant.integrated_revision:
        raise ValueError("Executor source differs from integrated review")
    if (
        not np.isfinite([approach_m, preview_m, exit_m]).all()
        or min(approach_m, preview_m, exit_m) <= 0
    ):
        raise ValueError("Explicit integrated approach/preview/exit coverage required")
    run_id = uuid4().hex
    records = []
    seen = set()
    if not np.isfinite(preparation_wall_s) or preparation_wall_s < 0:
        raise ValueError("Measured reference preparation cost required")
    spent = float(preparation_wall_s)
    attempts_started = 0
    forecast = None
    summary = dict(
        status="WORK_COMPLETE_PENDING_REVIEW",
        controller_revision=grant.integrated_revision,
        run_id=run_id,
        records=records,
        learning_config=asdict(basis.config),
        retained_reference_id=baseline_b.reference_id,
        retained=False,
        real_time_qualified=False,
    )
    length = basis.length
    required = (max(0, length - max(approach_m, preview_m)), 2 * length + exit_m)

    def execute(name, bundle, kind, diagnostic=False):
        nonlocal spent, forecast, attempts_started
        if attempts_started >= grant.maximum_attempts or spent >= grant.maximum_wall_s:
            raise ValueError("Authorized allocation exhausted")
        if forecast is not None and spent + forecast > grant.maximum_wall_s:
            raise ValueError("Measured throughput does not admit next trial")
        spec = TrialSpec(
            run_id,
            name,
            grant.integrated_revision,
            bundle.reference_id,
            bundle.reference,
            kind,
            required if kind == "full" else (0.0, max(approach_m, preview_m) + exit_m),
            diagnostic,
        )
        attempts_started += 1
        started = perf_counter()
        try:
            result = executor.execute(spec, remaining_wall_s=grant.maximum_wall_s - spent)
        except Exception as error:
            spent += perf_counter() - started
            records.append(dict(name=name, failure=str(error), request=spec))
            raise RuntimeError("Executor failed; preserve its partial/raw record") from error
        elapsed = perf_counter() - started
        if isinstance(result, TrialOutcome) and np.isfinite(result.wall_s) and result.wall_s >= 0:
            spent += max(elapsed, result.wall_s)
        else:
            spent += elapsed
            records.append(
                dict(name=name, failure="Invalid resource/outcome receipt", receipt=result)
            )
            raise ValueError("Missing actual resource consumption")
        records.append(result)
        if (
            (result.run_id, result.name, result.controller_revision, result.reference_id)
            != (run_id, name, grant.integrated_revision, bundle.reference_id)
            or not result.record_id
            or result.record_id in seen
        ):
            raise ValueError(
                "Fresh current-controller recording authority failed; historical reuse forbidden"
            )
        seen.add(result.record_id)
        if spent > grant.maximum_wall_s:
            raise ValueError("Executor exceeded authorized wall allocation")
        if not result.eligible or not result.report.get("eligible", False):
            raise ValueError("Independent health gate failed")
        if (
            result.coverage_m[0] > spec.required_coverage_m[0]
            or result.coverage_m[1] < spec.required_coverage_m[1]
        ):
            raise ValueError("Probe/baseline upstream and downstream coverage incomplete")
        if kind == "full":
            if (
                result.observation is None
                or not result.observation.provenance.complete_lap
                or not result.observation.provenance.validated
                or not result.observation.provenance.eligible
                or result.observation.reference_id != bundle.reference_id
                or result.observation.provenance.record_id != result.record_id
            ):
                raise ValueError("Validated complete-lap learning observation required")
            forecast = max(result.wall_s * 1.25, forecast or 0)
        return result

    try:
        pairs = {}
        for label, bundle in [("A", baseline_a), ("B", baseline_b)]:
            execute(label + "_health", bundle, "health")
            pairs[label] = [execute(f"{label}_{i}", bundle, "full") for i in (1, 2)]
        from ..velocity.observations import validate_pair
        from ..w2a.acceptance import comparable_across_references

        for values in pairs.values():
            validate_pair(values[0].observation, values[1].observation, basis)
        comparable_across_references(pairs["A"][0].observation, pairs["B"][0].observation)
        for a in pairs["A"]:
            for b in pairs["B"]:
                if not nondegradation(a.report, b.report)["eligible"]:
                    raise ValueError("Nominal feedforward nondegradation failed")
        prepared_at = perf_counter()
        try:
            probe = prepare_candidate([r.observation for r in pairs["B"]])
        finally:
            spent += perf_counter() - prepared_at
        if probe is None:
            summary["outcome"] = "ELIGIBLE_NO_OP"
            return summary
        if (
            not isinstance(probe, ProbePair)
            or not getattr(probe.opposite, "diagnostic_only", False)
            or getattr(probe.corrective, "diagnostic_only", False)
        ):
            raise ValueError(
                "Opposite probe must remain diagnostic; conservative candidate required"
            )
        if (
            kinematic_identity(probe.corrective) != baseline_b.kinematic_id
            or kinematic_identity(probe.opposite) != baseline_b.kinematic_id
        ):
            raise ValueError("Acceleration probes changed velocity or other nominal channels")
        if (
            spent + 4 * (forecast or 0) > grant.maximum_wall_s
            or len(records) + 4 > grant.maximum_attempts
        ):
            raise ValueError(
                "Allocation/throughput insufficient for both repeated signed responses"
            )
        from .session import ReferenceBundle

        correct = ReferenceBundle(
            probe.corrective,
            probe.corrective_id,
            baseline_b.nominal_provider_id,
            baseline_b.original_target_id,
            kinematic_id=baseline_b.kinematic_id,
        )
        opposite = ReferenceBundle(
            probe.opposite,
            probe.opposite_id,
            baseline_b.nominal_provider_id,
            baseline_b.original_target_id,
            kinematic_id=baseline_b.kinematic_id,
        )
        corrective = [execute(f"signed_corrective_{i}", correct, "full") for i in (1, 2)]
        diagnostic = [execute(f"signed_opposite_{i}", opposite, "full", True) for i in (1, 2)]
        mask = np.asarray(probe.mask, bool)
        base = [r.observation for r in pairs["B"]]
        correction = [r.observation for r in corrective]
        result = evaluate_candidate(
            base,
            correction,
            [r.report for r in pairs["B"]],
            [r.report for r in corrective],
            mask,
            basis,
        )
        # Signed response: opposite sign must worsen target error beyond the same floor
        # and positive speed excess, not merely fail candidate retention by chance.
        base_rms = max(r.report["target_error"]["rms"] for r in pairs["B"])
        signed = all(
            r.report["target_error"]["rms"]
            > base_rms + max(0.0001, 2 * result["baseline_error_scatter_m"])
            for r in diagnostic
        )
        base_speed = max(result["baseline_speed_excess_rms_mps"])
        signed &= all(
            float(
                np.sqrt(
                    np.mean(
                        np.maximum(
                            r.observation.realized_vx_mps[mask]
                            - r.observation.requested_speed_mps[mask],
                            0,
                        )
                        ** 2
                    )
                )
            )
            > base_speed + 0.005
            for r in diagnostic
        )
        # Opposite diagnostics also preserve independent physical/nondegradation limits.
        signed &= all(
            nondegradation(b.report, r.report)["eligible"] for b in pairs["B"] for r in diagnostic
        )
        from ..velocity.observations import validate_pair

        validate_pair(diagnostic[0].observation, diagnostic[1].observation, basis)
        repeat = float(
            np.sqrt(
                np.mean(
                    (diagnostic[0].observation.error_m - diagnostic[1].observation.error_m) ** 2
                )
            )
        )
        signed &= repeat <= basis.config.repeatability_m
        signed &= (
            np.max(
                abs(
                    diagnostic[0].observation.utilization[mask]
                    - diagnostic[1].observation.utilization[mask]
                )
            )
            <= basis.config.utilization_repeatability
        )
        summary.update(
            outcome="RETAINED" if signed and result["retain"] else "SCIENTIFIC_REJECTION",
            retained=bool(signed and result["retain"]),
            evaluation=result,
            signed_response=bool(signed),
            full_corrective_probes_reused_prospectively_for_C=True,
        )
        if summary["retained"]:
            summary["retained_reference_id"] = probe.corrective_id
        return summary
    except (ValueError, RuntimeError) as error:
        summary.update(outcome="STOPPED_AT_GATE", reason=str(error))
        return summary
    finally:
        summary.update(wall_s=spent, attempts=attempts_started, allocation_id=grant.allocation_id)
