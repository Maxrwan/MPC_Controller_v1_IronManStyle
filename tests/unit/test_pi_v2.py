"""No target access. Exercise staging, calibration, archive and time contracts."""

import json
import tarfile
from importlib.util import module_from_spec, spec_from_file_location

import numpy as np
import pytest

from experiments.a1_closure import pi_campaign as campaign
from experiments.a1_closure.persistent import Blocked
from experiments.a1_closure.pi_profile import LEADS, A, LivePreview, P, calibrate, steering_bounds
from experiments.a1_ext.authority import ROOT


def test_calibration():
    rows = [dict(lead_s=t, complete_s=0.05 + 0.5 * t) for t in LEADS for _ in range(60)]
    assert calibrate(A, rows)["initial"] == pytest.approx(0.1)
    with pytest.raises(ValueError):
        calibrate(A, [dict(r, complete_s=0.25) for r in rows])
    rows = [dict(lead_s=0.192, complete_s=t) for t in [0.11, 0.12, 0.14] * 20]
    assert calibrate(P, rows)["initial"] == 0.12
    assert calibrate(P, rows)["margin"] == 0.04
    with pytest.raises(ValueError):
        calibrate(P, rows[:10])


def test_isolate_and_gate():
    def call(step, slug):
        return (step, slug) != ("lap", "a")

    results = campaign.stages(call, True)
    assert "idle-a" not in results and results["departmental-preview"]
    assert campaign.stages(call, False)["departmental"].startswith("unverified")


def test_commit_check_both_clocks_and_adaptation():
    from types import SimpleNamespace

    live = LivePreview(dict(initial=0.15, margin=0.04))
    timeline = SimpleNamespace(commit=lambda *a: "candidate")
    job = dict(stitch_s=0.19, id=1, time_s=0, anchor=[None])
    with pytest.raises(Blocked):
        live.commit(timeline, None, job, iter([0.185, 0.191]).__next__)
    assert live.latency.estimate() == 0.15
    assert live.commit(timeline, None, job, iter([0.11, 0.121]).__next__) == ("candidate", 0.121)
    assert live.latency.estimate() == 0.121


def test_request_scope(monkeypatch):
    from types import SimpleNamespace

    import experiments.a1_closure.pi_profile as profile

    monkeypatch.setattr(
        profile, "constraint_labels", lambda p: [f"input{i}.steering_increment" for i in range(8)]
    )
    p = SimpleNamespace(config=SimpleNamespace(dt=0.1), lbg=np.full(8, -0.1), ubg=np.full(8, 0.1))
    with pytest.raises(RuntimeError), steering_bounds(p, 0.0198):
        np.testing.assert_allclose(p.ubg, [0.0198] + [0.09] * 7)
        np.testing.assert_allclose(p.lbg, -p.ubg)
        raise RuntimeError
    np.testing.assert_allclose(p.ubg, 0.1)


def test_operator_partial_and_resume(tmp_path, monkeypatch):
    spec = spec_from_file_location("fatma", ROOT / "docs/computation/pi_v2/run.py")
    op = module_from_spec(spec)
    spec.loader.exec_module(op)
    op.ROOT = tmp_path
    op.OUT = tmp_path / "observations"
    monkeypatch.setattr(op.sys, "argv", ["run.py"])

    def fail():
        raise RuntimeError("interrupted")

    monkeypatch.setattr(op, "launch", fail)
    assert op.main() == 1
    path = next(tmp_path.glob("*.tar.gz"))
    assert op.sha(path) in path.name
    with tarfile.open(path) as tar:
        assert "launcher.log" in json.load(tar.extractfile("SHA256.json"))
    monkeypatch.setattr(op.sys, "argv", ["run.py", "--resume"])
    monkeypatch.setattr(op, "launch", lambda: 0)
    assert op.main() == 0


def test_resume_skips_consumed_stages(tmp_path, monkeypatch):
    monkeypatch.setattr(campaign, "OUT", tmp_path)
    leaf = tmp_path / "profile-a"
    leaf.mkdir()
    (leaf / "outcome.json").write_text(json.dumps(dict(status="completed", source="id", hashes={})))
    (leaf / "claim.json").write_text(json.dumps(dict(seal="good")))
    monkeypatch.setattr(campaign, "validate_cache", lambda: "good")
    assert campaign.dispatch("profile", "a", "id", [], 0)
    monkeypatch.setattr(campaign, "validate_cache", lambda: "changed")
    with pytest.raises(ValueError):
        campaign.dispatch("profile", "a", "id", [], 0)
    with pytest.raises(ValueError):
        campaign.dispatch("profile", "a", "changed", [], 0)
    (tmp_path / "lap-preview").mkdir()
    with pytest.raises(RuntimeError):
        campaign.dispatch("lap", "preview", "id", [], 0)


def test_transfer_driver_with_synthetic_host_and_worker_receipts(tmp_path, monkeypatch):
    """Exercise the real stage driver twice, without any solver or host dispatch."""
    from types import SimpleNamespace

    home = tmp_path / "home"
    out = tmp_path / "observations"
    out.mkdir()
    manifest = tmp_path / "package.json"
    manifest.write_text(
        json.dumps(
            dict(
                files={},
                revision="local",
                workloads=[dict(label="department", process_name="fake", argv_token="fake")],
            )
        )
    )
    for key, value in dict(
        ROOT=tmp_path,
        OUT=out,
        HOME=home,
        ART=home / "shared",
        SEAL=home / "seal",
        host=lambda: None,
        environment=lambda: {},
        condition=lambda step, specs: [],
        pi_health=lambda: dict(core_frequency_khz={"0": 1}, temperature_c=50, throttled_flags=0),
    ).items():
        monkeypatch.setattr(campaign, key, value)
    monkeypatch.setattr(
        campaign.shutil, "disk_usage", lambda path: SimpleNamespace(free=20 * 2**30)
    )
    monkeypatch.setattr(
        campaign.psutil, "virtual_memory", lambda: SimpleNamespace(available=2 * 2**30)
    )
    monkeypatch.setattr(campaign.shutil, "which", lambda name: "fake")
    calls = []

    def fake(cmd, leaf, **kwargs):
        calls.append(leaf.name)
        if leaf.name == "install-shared":
            campaign.ART.mkdir()
            artifact = campaign.ART / "artifact.json"
            campaign.write(
                artifact,
                dict(
                    toolchain=dict(flags=campaign.SHARED_FLAGS),
                    generated_c_comparison=dict(sha256=campaign.CODE["shared"]),
                ),
            )
            campaign.write(leaf / "built.json", dict(seal=campaign.digest(artifact)))
            assert not campaign.SEAL.exists()
        return dict(reason="worker_exit", returncode=0)

    monkeypatch.setattr(campaign, "supervise", fake)
    assert campaign.main() == 0
    assert len(calls) == 11
    assert campaign.main() == 0
    assert len(calls) == 11


def test_duplicate_department_process_is_ineligible(monkeypatch):
    monkeypatch.setattr(campaign, "matches", lambda spec: dict(pid=123))
    with pytest.raises(ValueError, match="duplicate PIDs"):
        campaign.condition("departmental", ["first", "second"])
