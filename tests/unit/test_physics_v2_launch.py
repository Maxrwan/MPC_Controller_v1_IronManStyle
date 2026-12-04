"""No computation may overlap a different measurement guard owner."""

import os

import pytest
from physics_refinement_v2.worker import check_guards


def test_guard_owner(tmp_path, monkeypatch):
    directory = tmp_path / "results/physics_refinement_v2"
    directory.mkdir(parents=True)
    guard = directory / "MEASURED_ACTIVE"
    check_guards(tmp_path)
    guard.write_text(f"owner_pid={os.getppid()}\n")
    with pytest.raises(ValueError, match="Conflicting"):
        check_guards(tmp_path)
    monkeypatch.setenv("APEX_PHYSICS_V2_GUARD_OWNER", str(os.getppid()))
    check_guards(tmp_path)
    guard.write_text("owner_pid=unrelated\n")
    with pytest.raises(ValueError, match="Conflicting"):
        check_guards(tmp_path)
    guard.unlink()
    other = tmp_path / "results/other"
    other.mkdir()
    (other / "D3_ACTIVE").write_text("preserve me")
    with pytest.raises(ValueError, match="Conflicting"):
        check_guards(tmp_path)
