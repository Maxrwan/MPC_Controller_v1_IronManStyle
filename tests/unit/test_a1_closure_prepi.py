"""Optimizer-free checks for wall-clock timing, protection, eligibility and cleanup."""

from types import SimpleNamespace

import numpy as np
import pytest

from experiments.a1_closure import prepi_guard, prepi_target
from experiments.a1_closure.persistent import Blocked
from experiments.a1_closure.prepi_timing import LiveStitch
from experiments.a1_ext.authority import digest, write


class Timeline:
    def __init__(self):
        self.packet = SimpleNamespace(
            plan_id=7,
            timestamps=np.array([0.0, 0.1, 0.2, 0.3]),
            controls=np.array([[0.1, 0], [0.2, 0], [0.3, 0]]),
        )

    def at(self, time, *, left):
        assert left and time <= 0.3
        return self.packet

    def anchor(self, time):
        index = np.searchsorted(self.packet.timestamps, time - 1e-10) - 1
        return np.ones(6), self.packet.controls[index], self.packet.plan_id

    def commit(self, packet, ready, nominal, stitch):
        assert ready <= stitch and len(nominal) == 6
        return packet


def test_live_estimator_consumes_commit_wall_clock_only():
    policy = LiveStitch(0.1, 0.9)
    timeline = Timeline()
    job = {"id": 8, "time_s": 0.0, **policy.propose(0.0, timeline)}
    assert job["stitch_s"] == pytest.approx(0.190)
    assert job["first_steering_bound_rad"] == pytest.approx(0.081)
    assert not policy.latency.samples
    packet = object()
    ticks = iter((0.130, 0.142))
    assert policy.commit(timeline, packet, job, lambda: next(ticks)) == (packet, 0.142)
    nxt = policy.propose(0.142, TimelineAfter())
    assert nxt["estimated_preparation_s"] == pytest.approx(0.142)
    assert nxt["stitch_s"] == pytest.approx(0.324)


class TimelineAfter(Timeline):
    def at(self, time, *, left):
        assert left and time > 0.30
        self.packet.timestamps = np.array([0.12, 0.22, 0.32, 0.42])
        return self.packet


def test_visible_early_but_commit_late_has_no_authority():
    policy = LiveStitch(0.1, 0.9)
    timeline = Timeline()
    job = {"id": 8, "time_s": 0.0, **policy.propose(0.0, timeline)}
    ticks = iter((0.189, 0.191))
    with pytest.raises(Blocked) as caught:
        policy.commit(timeline, object(), job, lambda: next(ticks))
    assert caught.value.record["id"] == "AC-PREPI-ASAP-DEADLINE-01"
    assert not policy.latency.samples


def test_pi_hardware_flags_and_temperature_stop():
    health = prepi_guard.Health("linux")
    assert health.stop({"throttled_flags": 0, "temperature_c": 61}, 0) is None
    assert health.stop({"throttled_flags": 0x02, "temperature_c": 79}, 5) is None
    assert (
        health.stop({"throttled_flags": 0x02, "temperature_c": 78}, 20)
        == "sustained_hardware_throttling"
    )
    assert health.stop({"throttled_flags": 0x10000, "temperature_c": 50}, 20) == "pi_undervoltage"
    assert health.stop({"throttled_flags": 0, "temperature_c": 80}, 20) == "pi_temperature_limit"
    mac = prepi_guard.Health("darwin")
    assert mac.stop({"thermal_state": 2, "ac": True}, 0) == "macos_serious_thermal_pressure"
    assert mac.stop({"thermal_state": 0, "ac": False}, 0) == "ac_power_lost"


def test_required_hardware_read_loss_terminates_private_child(tmp_path, monkeypatch):
    import os
    import sys

    good = {"ac": True, "thermal_state": 0, "cpu_limit_percent": None}
    sequence = iter([good, good])

    def probe():
        return next(sequence, None) or unavailable()

    def unavailable():
        raise OSError("hardware telemetry unavailable")

    monkeypatch.setattr(prepi_guard, "mac_health", probe)
    monkeypatch.setattr(prepi_guard, "SAMPLE_S", 0)
    result = prepi_guard.supervise(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        tmp_path,
        env=dict(os.environ),
        cwd=tmp_path,
        wall=5,
        platform="darwin",
    )
    assert result["reason"] == "monitoring_unavailable"
    assert result["returncode"] != 0
    assert "telemetry unavailable" in result["error"]


def test_assignment_one_cannot_authorize_target():
    with pytest.raises(ValueError, match="not finalized"):
        prepi_target.authorize({"status": "PROPOSED_ASSIGNMENT1"}, {}, "revision", "sha")
    with pytest.raises(ValueError, match="missing exact"):
        prepi_target.authorize({"status": "READY_FOR_ASSIGNMENT2"}, {}, "revision", "sha")


def test_failed_reserve_build_keeps_both_a_jit_runs(tmp_path, monkeypatch):
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    primary = tmp_path / "PRIMARY"
    primary.write_text("software test")
    proposal = tmp_path / "PLAN"
    proposal.write_text("software test")
    monkeypatch.setattr(prepi_target, "TARGET", tmp_path)
    monkeypatch.setattr(prepi_target, "GRANT", primary)
    monkeypatch.setattr(prepi_target, "PLAN", proposal)
    monkeypatch.setattr(prepi_target, "workload", lambda _: [])
    monkeypatch.setattr("builtins.input", lambda _: "")
    stages = []

    def phase(workspace, leaf, action, claim):
        leaf.mkdir(parents=True)
        stages.append((str(leaf.relative_to(workspace)), action))
        if action == "build" and claim["method"] == "ASAP-R-JIT":
            (leaf / "failed.log").write_text("controlled build rejection")
            return False
        if action == "build":
            artifact = leaf / "artifact"
            artifact.mkdir()
            (artifact / "test.o").write_text("unneeded binary")
        write(leaf / "result.json", {"passed": True, "seal": "dummy"})
        return True

    monkeypatch.setattr(prepi_target, "one_phase", phase)
    plan = {
        "locally_eligible": ["A-JIT", "ASAP-R-JIT"],
        "parity_sha256": "fixture",
        "traces": {"A-JIT": "trace"},
    }
    grant = {
        "installation_mode": "temporary",
        "reuse_campaign": None,
        "departmental_workloads": [{"label": "approved work"}],
    }
    assert prepi_target.campaign_run(campaign, {"revision": "fake"}, plan, grant, {}) == 0
    assert ("idle/A-JIT", "replay") in stages and ("departmental/A-JIT", "replay") in stages
    assert not (campaign / "temporary").exists()
    import tarfile

    with tarfile.open(tmp_path / "campaign-results.tar.gz") as payload:
        names = payload.getnames()
    assert "temporary/install/ASAP-R-JIT/failed.log" in names
    assert not any(name.endswith(".o") for name in names)


def test_persistent_cleanup_retains_only_bound_runtime_payloads(tmp_path, monkeypatch):
    monkeypatch.setattr(prepi_target, "TARGET", tmp_path)
    campaign = tmp_path / "campaign"
    artifact = campaign / "persistent/install/A-JIT/artifact"
    artifact.mkdir(parents=True)
    code = artifact / "native.c"
    code.write_text("source")
    (artifact / "discard.o").write_text("object")
    write(artifact / "artifact.json", {"artifacts": {"native.c": {"sha256": digest(code)}}})
    archive = prepi_target.archive(campaign)
    prepi_target.owned_cleanup(
        campaign, {"mode": "persistent"}, {"A-JIT": {"directory": str(artifact)}}
    )
    assert archive.is_file() and (artifact / "artifact.json").is_file() and code.is_file()
    assert not (artifact / "discard.o").exists()


def test_reserve_worker_sets_and_restores_request_bound(monkeypatch):
    from experiments.a1_closure import persistent, prepi_parity, target_replay

    problem = SimpleNamespace(
        model=None,
        config=SimpleNamespace(dt=0.1, substeps=4),
        parameters=SimpleNamespace(maximum_speed=20),
        lbg=np.array([-0.09, -0.09]),
        ubg=np.array([0.09, 0.09]),
    )
    controller = SimpleNamespace(problem=problem)
    seen = []
    sent = []
    request = {
        "id": 8,
        "time_s": 0.2,
        "lead_s": 0.17,
        "startup": False,
        "state": np.zeros(6),
        "applied": np.array([0.8, 0.0]),
        "anchor": (np.ones(6), np.array([0.16, 0.0]), 7),
        "first_steering_bound_rad": 0.023,
    }

    class Packet:
        controls = np.array([[0.18, 0.0]])

        def as_dict(self):
            return {"controls": self.controls.tolist()}

    class Planner:
        gain_builder = None

        def prepare(self, plan, state, time, lead, buffer, tracker, *, startup):
            assert np.array_equal(tracker.previous, request["applied"])
            assert np.array_equal(self.predictor.anchor[1], request["anchor"][1])
            seen.append((problem.lbg.copy(), problem.ubg.copy()))
            return Packet(), {"success": True}

    replies = iter((request, None))
    send = SimpleNamespace(send=sent.append, close=lambda: None)
    recv = SimpleNamespace(recv=lambda: next(replies), close=lambda: None)
    monkeypatch.setattr(target_replay, "configured_controller", lambda _: (controller, None, None))
    monkeypatch.setattr(target_replay, "TrajectoryPlanner", lambda *_: Planner())
    monkeypatch.setattr(
        target_replay, "tracker_for", lambda _: SimpleNamespace(previous=np.zeros(2))
    )
    monkeypatch.setattr(target_replay, "dense_step", lambda *_: None)
    monkeypatch.setattr(target_replay, "environment", lambda: {})
    monkeypatch.setattr(persistent, "load", lambda *_: SimpleNamespace(construction_seconds=0.0))
    monkeypatch.setattr(prepi_parity, "reserve_row", lambda _: 0)

    target_replay.planner_service(send, recv, "ASAP-R-JIT", None, None)
    assert sent[0]["ready"]
    assert sent[1]["event"]["first_steering_increment_rad"] == pytest.approx(0.02)
    np.testing.assert_array_equal(seen[0][0], [-0.023, -0.09])
    np.testing.assert_array_equal(seen[0][1], [0.023, 0.09])
    np.testing.assert_array_equal(problem.lbg, [-0.09, -0.09])
    np.testing.assert_array_equal(problem.ubg, [0.09, 0.09])


def test_exclusion_preserves_sibling_checkout_lease(tmp_path, monkeypatch):
    root = tmp_path / "APEX-new" / "repository"
    marker = tmp_path / "APEX-prior" / "repository" / "results" / "old" / "MEASURED_ACTIVE"
    marker.parent.mkdir(parents=True)
    monkeypatch.setattr(prepi_target, "ROOT", root)
    monkeypatch.setattr(prepi_target, "preflight", lambda *_, **__: {"passed": True})
    write(marker, {"active": False})
    assert prepi_target.exclusion()["passed"]
    write(marker, {"pid": 17})
    with pytest.raises(ValueError, match="conflicting benchmark lease"):
        prepi_target.exclusion()


def test_final_plan_requires_exact_temporary_grant():
    plan = {
        **prepi_target.target_scope(),
        "status": "READY_FOR_ASSIGNMENT2",
        "campaign": "apex-test",
    }
    grant = {
        "schema": "apex.prepi.target.authorization/1",
        "status": "AUTHORIZED_ASSIGNMENT2",
        "source_revision": "revision",
        "plan_sha256": "sha",
        "campaign": "apex-test",
        "installation_mode": "temporary",
        "reuse_campaign": None,
        "departmental_workloads": [
            {"label": "test-only", "process_name": "fake", "argv_token": "fake"}
        ],
    }
    prepi_target.authorize(plan, grant, "revision", "sha")
    with pytest.raises(ValueError, match="installation mode"):
        prepi_target.authorize(
            plan, {**grant, "installation_mode": "persistent"}, "revision", "sha"
        )
    with pytest.raises(ValueError, match="campaign identity"):
        prepi_target.authorize(plan, {**grant, "campaign": "another"}, "revision", "sha")
    with pytest.raises(ValueError, match="representative workload"):
        prepi_target.authorize(plan, {**grant, "departmental_workloads": []}, "revision", "sha")


def test_missing_grant_stops_before_target_preflight(tmp_path, monkeypatch):
    monkeypatch.setattr(prepi_target, "GRANT", tmp_path / "PRIMARY_AUTHORIZATION.json")
    monkeypatch.setattr(prepi_target, "target_preflight", lambda: pytest.fail("preflight reached"))
    with pytest.raises(ValueError, match="waiting for Primary"):
        prepi_target.launch()


def test_recovery_archives_interrupted_case_and_preserves_unrelated(tmp_path, monkeypatch):
    import os
    import tarfile

    target = tmp_path / "results"
    name = "interrupted-test"
    campaign = target / name
    leaf = campaign / "temporary/load/A-JIT"
    leaf.mkdir(parents=True)
    other = target / "unrelated.txt"
    other.write_text("preserve")
    pid = os.getpid()
    write(
        campaign / "campaign.json",
        {"mode": "temporary", "owner_pid": pid, "owner_started_at": -1.0},
    )
    write(target / "MEASURED_ACTIVE", {"owner": pid, "campaign": name})
    (leaf / "partial.jsonl").write_text("one observed sample")
    (leaf / "intermediate.o").write_text("temporary")
    monkeypatch.setattr(prepi_target, "TARGET", target)
    monkeypatch.setattr(prepi_target, "host", lambda: None)

    prepi_target.recover(name)
    assert other.read_text() == "preserve"
    assert not (campaign / "temporary").exists()
    assert not (target / "MEASURED_ACTIVE").exists()
    archive = target / f"{name}-results.tar.gz"
    assert digest(archive) == prepi_target.read(campaign / "archived.json")["sha256"]
    with tarfile.open(archive) as result:
        assert (
            result.extractfile("temporary/load/A-JIT/partial.jsonl").read()
            == b"one observed sample"
        )


def test_guard_counts_output_outside_current_worker_leaf(tmp_path, monkeypatch):
    import os
    import sys

    leaf = tmp_path / "worker"
    leaf.mkdir()
    (tmp_path / "existing_cache").write_bytes(b"cache" * 100)
    monkeypatch.setattr(
        prepi_guard,
        "pi_health",
        lambda: {"throttled_flags": 0, "temperature_c": 51},
    )
    receipt = prepi_guard.supervise(
        [sys.executable, "-c", "import time; time.sleep(10)"],
        leaf,
        env=dict(os.environ),
        cwd=tmp_path,
        wall=5,
        platform="linux",
        output_root=tmp_path,
        output_cap=300,
    )
    assert receipt["reason"] == "output_cap"
    assert receipt["returncode"] != 0
