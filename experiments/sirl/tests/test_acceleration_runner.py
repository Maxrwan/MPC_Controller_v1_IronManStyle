"""Orchestration fixtures only: fabricated reports, never simulated controller evidence."""

from dataclasses import replace

import numpy as np
import pytest

from experiments.sirl.acceleration.adapters import NominalProvider, kinematic_identity
from experiments.sirl.acceleration.config import AccelerationBasis
from experiments.sirl.acceleration.core import Proposal
from experiments.sirl.acceleration.runner import ExecutionGrant, TrialOutcome, prepare_probes, run
from experiments.sirl.acceleration.session import ReferenceBundle
from experiments.sirl.tests.acceleration_fixtures import FlatReference, observations
from experiments.sirl.tests.test_w2a import metrics


def scenario():
    b = AccelerationBasis(12)
    ref = FlatReference()
    provider = NominalProvider(ref, "legacy", (-3, 2), "a" * 40)
    base_a = ReferenceBundle(ref, "A", provider.id, "target", kinematic_id=kinematic_identity(ref))
    base_b = ReferenceBundle(ref, "B", provider.id, "target", kinematic_id=kinematic_identity(ref))
    p = Proposal(
        b.id,
        provider.id,
        tuple(b.zeros()),
        tuple(np.full(b.count, -0.02)),
        "PREPARED",
        {},
        tuple(np.ones(len(b.grid), bool)),
    )
    probes = prepare_probes(provider, b, p)
    calls = []

    class Executor:
        controller_revision = "a" * 40
        historical = False
        bad_coverage = False
        unfavorable = False

        def execute(self, spec, **kwargs):
            calls.append(spec)
            corrective = spec.name.startswith("signed_corrective")
            opposite = spec.name.startswith("signed_opposite")
            rms = 0.009 if corrective else (0.0102 if opposite else 0.01)
            speed = 0.1 if corrective else (0.3 if opposite else 0.2)
            if self.unfavorable and corrective:
                rms = 0.012
            a, _ = observations(b, spec.reference_id)
            a = replace(
                a,
                error_m=np.full(len(b.grid), rms),
                realized_vx_mps=np.full(len(b.grid), 2 + speed),
                utilization=np.full(len(b.grid), 0.88 if corrective else 0.9),
                provenance=replace(a.provenance, record_id=spec.name),
            )
            report = metrics(rms, util=0.9)
            coverage = (
                spec.required_coverage_m[0],
                spec.required_coverage_m[1] - (1 if self.bad_coverage else 0),
            )
            return TrialOutcome(
                "historical" if self.historical else spec.run_id,
                spec.name,
                self.controller_revision,
                spec.reference_id,
                spec.name,
                1.0,
                True,
                coverage,
                report,
                a,
            )

    return b, base_a, base_b, probes, Executor(), calls


def test_runner_default_denied_and_old_controller_never_substituted():
    b, a, c, p, e, calls = scenario()
    with pytest.raises(ValueError):
        run(None, None, a, c, lambda x: p, b, approach_m=1, preview_m=1, exit_m=1)
    grant = ExecutionGrant(
        "48adbdf64d492592d15e23c917aca71fa58aa8a5", "review", "allocation", 100, 10
    )
    with pytest.raises(ValueError):
        run(e, grant, a, c, lambda x: p, b, approach_m=1, preview_m=1, exit_m=1)
    assert not calls


def test_fresh_integrated_signed_full_pairs_cover_support_and_reuse_for_C():
    b, a, c, p, e, calls = scenario()
    grant = ExecutionGrant("a" * 40, "future_review_fixture", "software_fixture_only", 100, 10)
    result = run(e, grant, a, c, lambda x: p, b, approach_m=1, preview_m=2, exit_m=3)
    assert result["retained"] and result["attempts"] == 10
    assert result["retained_reference_id"] == p.corrective_id
    assert result["full_corrective_probes_reused_prospectively_for_C"]
    assert all(s.controller_revision == "a" * 40 for s in calls)
    assert len({s.run_id for s in calls}) == 1
    assert all(s.required_coverage_m == (10.0, 27.0) for s in calls if s.name.startswith("signed_"))
    assert all(s.diagnostic_only for s in calls if s.name.startswith("signed_opposite"))


@pytest.mark.parametrize("failure", ["historical", "bad_coverage", "unfavorable"])
def test_recording_coverage_and_unfavorable_response_stop_without_retention(failure):
    b, a, c, p, e, calls = scenario()
    setattr(e, failure, True)
    result = run(
        e,
        ExecutionGrant("a" * 40, "review_fixture", "fixture", 100, 10),
        a,
        c,
        lambda x: p,
        b,
        approach_m=1,
        preview_m=1,
        exit_m=1,
    )
    assert not result["retained"]


def test_noop_stops_before_any_direction_probes_and_budget_does_not_reset():
    b, a, c, p, e, calls = scenario()
    result = run(
        e,
        ExecutionGrant("a" * 40, "review_fixture", "fixture", 100, 10),
        a,
        c,
        lambda x: None,
        b,
        approach_m=1,
        preview_m=1,
        exit_m=1,
    )
    assert result["outcome"] == "ELIGIBLE_NO_OP" and len(calls) == 6
    with pytest.raises(ValueError):
        ExecutionGrant("a" * 40, "review_fixture", "fixture", 100, 8).validate()


def test_changed_velocity_contour_is_not_an_acceleration_only_comparison():
    b, a, c, p, e, calls = scenario()
    with pytest.raises(ValueError, match="nominal channels"):
        run(
            e,
            ExecutionGrant("a" * 40, "review_fixture", "fixture", 100, 10),
            a,
            replace(c, kinematic_id="changed"),
            lambda x: p,
            b,
            approach_m=1,
            preview_m=1,
            exit_m=1,
        )
    assert not calls
