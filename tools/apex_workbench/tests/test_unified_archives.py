"""Optimizer-free checks on the exact retained archive content and native cursor."""

import pytest

from tools.apex_workbench.m1_lab import archive, replay
from tools.apex_workbench.m1_lab.higher_fidelity.readback import moment_parts


@pytest.mark.parametrize(("key", "end", "applications", "lap", "failure"), [
    ("5-v2-lap", 59.455, 5731, 59.451445308, None),
    ("4-final-lap", 59.455, 5731, 59.451193843, None),
    ("C2-SPOOL-retained", .302461482, 14, None, "IN_FLIGHT: ACTIVATION_STATE_MISMATCH"),
    ("1-open-smoke", 3., 275, None, "Object of type bool is not JSON serializable"),
])
def test_original_archives_preserve_native_states_and_disposition(
    key, end, applications, lap, failure,
):
    record = archive.load(key)
    assert record.planning_sha256 == replay.GAMMA_ONE
    assert record.states[-1]["time"] == end
    assert len(record.applications) == applications
    assert (record.summary or {}).get("lap_s") == lap
    assert (record.failure or {}).get("reason") == failure
    assert record.packets[1]["completion"] == record.packets[1]["commitment"]
    activation = next(e for e in record.events if e["kind"] == "activation")
    assert activation["active"] == 1
    if len(record.wheel_samples):
        sample = record.dynamics_at()
        assert sample["t"] == round(end * replay.NS)
        assert sample["stage"]["motion"] == sample["truth"][:3]
        assert sample["world"][:2] == [record.states[-1][axis] for axis in ("x", "y")]
        assert abs(sample["stage"]["body_fx"] - sample["requested_body_force_n"]) <= 1e-6
        moment = sum(moment_parts(sample["stage"], record.plant_parameters))
        assert moment == pytest.approx(sample["stage"]["yaw_moment"], abs=1e-10)
        assert moment / record.plant_parameters["yaw_inertia_kg_m2"] == pytest.approx(
            sample["stage"]["dr"], abs=1e-8,
        )
    else:
        assert record.dynamics_at() is None


def test_replay_cursor_never_looks_ahead_to_a_later_same_timestamp_wheel_sample():
    record = replay.Recording("same-time")
    record.append({"event": "selection", "t": 5})
    record.append({"event": "slipx_sample", "t": 5, "stage": {"status": "ok"}})
    record.append({"event": "selection", "t": 5})
    assert record.dynamics_at(0) is None
    assert record.dynamics_at(1) == record.wheel_samples[0]


def test_archived_upload_admission_binds_bytes_and_published_common_support():
    source = archive.SOURCES["C2-SPOOL-retained"]
    raw = (source.folder / source.journal).read_bytes()
    assert archive.source_for_upload(raw) == "C2-SPOOL-retained"
    with pytest.raises(ValueError, match="differ"):
        archive.source_for_upload(raw + b"corrupt")
    common = archive.analysis()["comparisons"]["__".join(archive.PAIR)]
    assert common["common_time_s"]["finish"] == 59.451193843
    assert common["common_progress_m"]["finish"] == pytest.approx(154.7634549263)
    yaw_rms = common["common_progress_m"]["rms_actual_state_delta"][2]
    assert yaw_rms == pytest.approx(.00645268016677)
