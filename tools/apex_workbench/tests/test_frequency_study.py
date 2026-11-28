"""Bounded configuration/display mechanics; scientific execution stays in an isolated child."""

import copy
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.apex_workbench.frequency import analysis, configuration, latency
from tools.apex_workbench.lap import config


def package():
    # Explicit software fixture, not measured Pi observations.
    raw = '{"timings":{"full/prepare~s":[0.9,0.035,0.155,0.045]}}'
    return {
        "schema": latency.SCHEMA,
        "capture_id": "SOFTWARE_FIXTURE_NOT_PI_EVIDENCE",
        "hardware": "Raspberry Pi 5",
        "measurement": "complete_preparation_wall",
        "units": "s",
        "source_name": "fixture.json",
        "source_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "source_json_utf8": raw,
        "values_pointer": "/timings/full~1prepare~0s",
        "skip_startup_entries": 1,
    }


@pytest.fixture
def study(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "STUDY", True)
    monkeypatch.setattr(config, "frequency", configuration, raising=False)
    monkeypatch.setattr(config, "OUTPUT", tmp_path)
    monkeypatch.setattr(config, "RUNS", tmp_path / "runs")
    return config


@pytest.mark.parametrize("hz", [10, 5, 4, 3])
@pytest.mark.parametrize("profile", ["controlled", "pi5"])
def test_all_eight_configurations_and_limits(study, hz, profile):
    value = study.defaults()
    value["experiment"].update(
        frequency_hz=hz, latency_profile=profile, pi5_trace=package() if profile == "pi5" else None
    )
    assert study.validate(value) == value
    assert study.limits(value)["cpu_s"] == 120
    assert study.limits(study.defaults("full_lap"))["cpu_s"] == 720
    assert 1 / hz == (1 / 3 if hz == 3 else {10: 0.1, 5: 0.2, 4: 0.25}[hz])
    assert study.defaults()["scratch"]["costs"]["lateral"] == 2


@pytest.mark.parametrize("hz", [True, 3.0, 0, 2, 6, None, "3"])
def test_unsupported_frequency_rejects(hz):
    with pytest.raises(ValueError):
        configuration.validate({**configuration.defaults(), "frequency_hz": hz})


def test_pending_pi_has_clear_admission_blocker_and_no_substitution():
    value = {**configuration.defaults(), "latency_profile": "pi5"}
    assert configuration.validate(value) == value
    with pytest.raises(ValueError, match="original ordered"):
        configuration.validate(value, require_trace=True)


@pytest.mark.parametrize(
    "fault",
    [
        "hash",
        "duplicate",
        "units",
        "measurement",
        "negative",
        "boolean",
        "null",
        "startup",
        "escape",
        "summary",
    ],
)
def test_invalid_pi_source_rejects(fault):
    p = package()
    if fault == "hash":
        p["source_sha256"] = "0" * 64
    if fault == "duplicate":
        p["source_json_utf8"] = '{"x":1,"x":2}'
    if fault == "units":
        p["units"] = "ms"
    if fault == "measurement":
        p["measurement"] = "ipopt_solve_only"
    if fault in {"negative", "boolean", "null"}:
        p["source_json_utf8"] = json.dumps(
            {"values": [1, {"negative": -1, "boolean": True, "null": None}[fault]]}
        )
        p["values_pointer"] = "/values"
    if fault == "startup":
        p["skip_startup_entries"] = 4
    if fault == "escape":
        p["values_pointer"] = "/bad~"
    if fault == "summary":
        p["source_json_utf8"] = '{"mean":0.1}'
        p["values_pointer"] = "/mean"
    if fault not in {"hash", "units", "measurement", "startup", "escape"}:
        p["source_sha256"] = hashlib.sha256(p["source_json_utf8"].encode()).hexdigest()
    with pytest.raises((ValueError, KeyError, TypeError, IndexError)):
        latency.values(p)


def test_trace_order_raw_bytes_and_startup_exclusion_preserved():
    p = package()
    old = copy.deepcopy(p)
    assert latency.values(p) == (0.035, 0.155, 0.045)
    assert p == old
    assert latency.identity(p)["recurring_samples"] == 3
    with pytest.raises(ValueError, match="Duplicate"):
        latency.loads('{"x":1,"x":2}')


def test_scheduling_counts_exclude_startup_and_preserve_distinct_clocks():
    raw = {
        "end_time": 1.0,
        "plans": [
            {"startup": True},
            {"startup": False, "release_time": 1 / 3, "completed": True},
            {"startup": False, "release_time": 2 / 3, "completed": False},
        ],
        "releases": [{"urgent": False}, {"urgent": True}],
        "handoffs": [{"accepted": True}, {"accepted": False}],
        "misses": [{}],
    }
    m = analysis.scheduling(raw, {**configuration.defaults(), "frequency_hz": 3})
    assert (m["nominal_release_hz"], m["actual_preparation_hz"], m["accepted_trajectory_hz"]) == (
        3,
        2,
        1,
    )
    assert m["urgent_preparations"] == m["busy_nominal_releases"] == 1
    assert m["release_gap_min_s"] == 1 / 3


def test_pi_snapshot_mismatch_rejects():
    p = package()
    selection = {**configuration.defaults(), "latency_profile": "pi5", "pi5_trace": p}
    resolved = {
        "experiment": selection,
        "simulation": {"planner_dt": 0.1},
        "timing": {
            "mode": "replay",
            "codriver_delay_s": 0.005,
            "pi5_source": latency.identity(p),
            "history_length": 3,
            "planner_pattern_s": None,
        },
    }
    latency.validate_snapshot(selection, resolved)
    resolved["simulation"]["planner_dt"] = 0.2
    with pytest.raises(ValueError, match="frequency"):
        latency.validate_snapshot(selection, resolved)


def test_standard_workbench_defaults_remain_unextended():
    if config.STUDY:
        pytest.skip("Normal mode checked in separate invocation")
    assert "experiment" not in config.defaults()
    assert config.defaults()["schema"] == "apex-lap-configuration/1"


def test_configure_navigation_and_disabled_missing_pi(study, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from tools.apex_workbench import jobs
    from tools.apex_workbench.lap import ui_data

    monkeypatch.setattr(ui_data, "recordings", lambda family=None: [])
    monkeypatch.setattr(jobs, "LEASE_ROOT", study.OUTPUT / "lease")

    def access(value, **kwargs):
        configuration.validate(value["experiment"], require_trace=True)
        return {"stage": "TEST_ONLY"}

    monkeypatch.setattr(study, "access", access)
    app = AppTest.from_file(str(study.ROOT / "tools/apex_workbench/lap/app.py")).run(timeout=20)
    assert not app.exception
    for hz in (5, 4, 3, 10):
        next(s for s in app.selectbox if s.label == "NMPC Release Frequency (Hz)").set_value(
            hz
        ).run(timeout=20)
        assert app.session_state["ui_configuration"]["experiment"]["frequency_hz"] == hz
    next(s for s in app.selectbox if s.label == "Computational latency profile").set_value(
        "pi5"
    ).run(timeout=20)
    next(b for b in app.button if b.label == "Review run setup").click().run(timeout=20)
    assert not app.exception
    assert next(b for b in app.button if b.label == "Run experiment").disabled
    assert any("original ordered" in e.value for e in app.warning)


def test_source_isolated_composition_and_real_scheduler_without_optimizer():
    env = {
        **os.environ,
        "APEX_FREQUENCY_STUDY": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
    }
    done = subprocess.run(
        [sys.executable, "-B", str(Path(__file__).with_name("frequency_mechanics_check.py"))],
        cwd=config.ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    result = json.loads(done.stdout)
    assert result["frequencies_checked"] == [10, 5, 4, 3]
    assert result["genuine_optimizer_calls"] == 0
    assert (
        result["three_hz_off_grid"]
        and result["busy_misses_preserved"]
        and result["pi_replay_exhaustion_preserved"]
    )


def comparison_view(study, hz=10, profile="controlled"):
    value = study.defaults(duration=5)
    value["experiment"].update(
        frequency_hz=hz, latency_profile=profile, pi5_trace=package() if profile == "pi5" else None
    )
    resolved = {
        "effective": copy.deepcopy(value),
        "experiment": copy.deepcopy(value["experiment"]),
        "configuration": {"costs": copy.deepcopy(value["scratch"]["costs"])},
        "simulation": {"planner_dt": 1 / hz},
        "timing": {"profile": profile},
    }
    return {
        "request": {
            "effective": value,
            "capture": {
                "resolved": resolved,
                "producer_sha256": {"software_fixture": "same"},
                "source_sha256": {"software_fixture": "same"},
                "environment": {"software_fixture": True},
            },
        },
        "raw": {"end_time": 5.0, "failure": None},
        "summary": {"coverage_completed": True},
        "status": {
            "state": "completed",
            "scientific_outcome": "completed",
            "evidence_state": "valid",
            "returncode": 0,
        },
    }


@pytest.mark.parametrize("axis", ["frequency", "latency", "weights"])
def test_exactly_one_matched_treatment_is_only_a_candidate(study, axis):
    a = comparison_view(study)
    b = comparison_view(
        study,
        hz=5 if axis == "frequency" else 10,
        profile="pi5" if axis == "latency" else "controlled",
    )
    if axis == "weights":
        b["request"]["effective"]["scratch"]["costs"]["lateral"] = 3.0
        b["request"]["capture"]["resolved"]["effective"]["scratch"]["costs"]["lateral"] = 3.0
        b["request"]["capture"]["resolved"]["configuration"]["costs"]["lateral"] = 3.0
    result = analysis.comparison(a, b)
    assert result["controlled_candidate"] and result["treatment_axes"] == [axis]
    assert result["scientific_adoption"] is False


@pytest.mark.parametrize(
    "fault", ["two_treatments", "no_treatment", "source", "coverage", "failure", "recovery"]
)
def test_unmatched_or_incomplete_comparisons_are_illustrative(study, fault):
    a = comparison_view(study)
    b = comparison_view(
        study,
        hz=10 if fault == "no_treatment" else 5,
        profile="pi5" if fault == "two_treatments" else "controlled",
    )
    if fault == "source":
        b["request"]["capture"]["producer_sha256"]["software_fixture"] = "changed"
    if fault == "coverage":
        b["raw"]["end_time"] = 4.9
    if fault == "failure":
        b["status"].update(state="failed", scientific_outcome="failed", returncode=2)
    if fault == "recovery":
        b["recovery"] = {"mode": "test-only"}
    assert not analysis.comparison(a, b)["controlled_candidate"]


def test_packaging_preserves_exact_original_bytes_and_never_overwrites(tmp_path):
    source = tmp_path / "original.json"
    output = tmp_path / "package.json"
    original = b'{"durations":[0.0,0.17,0.3300000000000001]}\n'
    source.write_bytes(original)
    command = [
        sys.executable,
        "-B",
        "-m",
        "tools.apex_workbench.frequency.latency",
        "--source",
        str(source),
        "--capture-id",
        "SOFTWARE_FIXTURE_NOT_PI_EVIDENCE",
        "--values-pointer",
        "/durations",
        "--skip-startup-entries",
        "1",
        "--output",
        str(output),
    ]
    first = subprocess.run(command, cwd=config.ROOT, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    p = latency.loads(output.read_bytes())
    assert p["source_json_utf8"].encode() == source.read_bytes() == original
    assert latency.values(p) == (0.17, 0.3300000000000001)
    before = output.read_bytes()
    second = subprocess.run(command, cwd=config.ROOT, capture_output=True, text=True)
    assert second.returncode != 0 and output.read_bytes() == before


def test_source_isolated_pi_profile_composition_without_optimizer():
    env = {
        **os.environ,
        "APEX_FREQUENCY_STUDY": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "VECLIB_MAXIMUM_THREADS": "1",
    }
    done = subprocess.run(
        [
            sys.executable,
            "-B",
            str(Path(__file__).with_name("frequency_mechanics_check.py")),
            "--pi-only",
        ],
        cwd=config.ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    result = json.loads(done.stdout)
    assert (
        result["pi_composition"]
        and result["frequency_hz"] == 3
        and result["genuine_optimizer_calls"] == 0
    )


def test_capacity_retains_original_checkout_measurement_guards(study, monkeypatch, tmp_path):
    from types import SimpleNamespace

    from tools.apex_workbench.lap import capacity

    original = tmp_path / "accepted"
    lease = original / "results/apex_workbench_nmpc_weights"
    guard = original / "results/other_campaign/MEASURED_ACTIVE"
    guard.parent.mkdir(parents=True)
    guard.write_text('{"active":true}')
    monkeypatch.setattr(configuration, "expected_lease_root", lambda: lease)
    monkeypatch.setattr(capacity.psutil, "process_iter", lambda *args: [])
    monkeypatch.setattr(
        capacity.psutil, "virtual_memory", lambda: SimpleNamespace(available=3 * 2**30)
    )
    monkeypatch.setattr(capacity.shutil, "disk_usage", lambda root: SimpleNamespace(free=5 * 2**30))
    result = capacity.observe(study.defaults("full_lap"))
    assert result["status"] == "BLOCKED" and str(guard) in result["active_guards"]


def row_package():
    p = package()
    raw = json.dumps(
        [
            {"plan_id": i, "startup": i == 0, "prepare_wall_s": d}
            for i, d in enumerate([0.9, 0.035, 0.155, 0.045])
        ]
    )
    p.update(
        schema=latency.ROW_SCHEMA,
        source_json_utf8=raw,
        source_sha256=hashlib.sha256(raw.encode()).hexdigest(),
        values_pointer="",
        duration_field="prepare_wall_s",
        repeat_observed=True,
        provenance={"classification": "SOFTWARE_FIXTURE_NOT_PI_EVIDENCE"},
    )
    return p


def test_original_rows_project_without_lexeme_or_order_changes():
    p = row_package()
    before = copy.deepcopy(p)
    assert latency.values(p) == (0.035, 0.155, 0.045)
    assert p == before
    assert "SYNTHETIC" in latency.identity(p)["replay_rule"]
    p["repeat_observed"] = False
    assert "no wrap" in latency.identity(p)["replay_rule"]


@pytest.mark.parametrize(
    "fault", ["drop_recurring", "keep_startup", "reorder", "gap", "solve_only", "implicit_repeat"]
)
def test_row_replay_rejects_hidden_exclusion_reordering_or_semantics(fault):
    p = row_package()
    if fault == "drop_recurring":
        p["skip_startup_entries"] = 2
    elif fault == "keep_startup":
        p["skip_startup_entries"] = 0
    elif fault == "solve_only":
        p["duration_field"] = "solve_time"
    elif fault == "implicit_repeat":
        p["repeat_observed"] = 1
    else:
        rows = json.loads(p["source_json_utf8"])
        if fault == "reorder":
            rows[1], rows[2] = rows[2], rows[1]
        if fault == "gap":
            rows[2]["plan_id"] = 50
        p["source_json_utf8"] = json.dumps(rows)
        p["source_sha256"] = hashlib.sha256(p["source_json_utf8"].encode()).hexdigest()
    with pytest.raises(ValueError):
        latency.values(p)


def test_preloaded_pi_controls_preserve_selection_across_navigation(study, monkeypatch):
    from streamlit.testing.v1 import AppTest

    from tools.apex_workbench import jobs, storage
    from tools.apex_workbench.lap import ui_data

    library = study.OUTPUT / "latency_profiles"
    library.mkdir()
    p = row_package()
    p["provenance"]["capture_window"] = "straight"
    storage.write_json(library / "01_straight.json", p)
    monkeypatch.setattr(ui_data, "recordings", lambda family=None: [])
    monkeypatch.setattr(jobs, "LEASE_ROOT", study.OUTPUT / "lease")
    monkeypatch.setattr(
        study,
        "access",
        lambda value, **kwargs: configuration.validate(value["experiment"], require_trace=True),
    )
    app = AppTest.from_file(str(study.ROOT / "tools/apex_workbench/lap/app.py")).run(timeout=20)
    next(s for s in app.selectbox if s.label == "Computational latency profile").set_value(
        "pi5"
    ).run(timeout=20)
    assert (
        not app.exception
        and app.session_state["ui_configuration"]["experiment"]["pi5_trace"]["repeat_observed"]
        is True
    )
    next(
        s for s in app.checkbox if s.label == "Repeat observed sequence for this finite experiment"
    ).uncheck().run(timeout=20)
    next(b for b in app.button if b.label == "Review run setup").click().run(timeout=20)
    assert (
        not app.exception
        and not next(b for b in app.button if b.label == "Run experiment").disabled
    )
    next(b for b in app.button if b.label == "Back to configuration").click().run(timeout=20)
    assert (
        not app.exception
        and app.session_state["ui_configuration"]["experiment"]["pi5_trace"]["repeat_observed"]
        is False
    )
