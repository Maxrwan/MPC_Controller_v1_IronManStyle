"""Offline extracted-package exercise. Host, installation and supervised workers are doubles."""

import json
import sys
import tarfile
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import run

from experiments.a1_closure import pi_campaign as c

orig = run.subprocess.Popen
root = run.ROOT
home = root / "test-home"
calls = []


def worker(cmd, leaf, **kw):
    calls.append(leaf.name)
    if leaf.name == "install-shared":
        c.ART.mkdir()
        f = c.ART / "artifact.json"
        c.write(
            f,
            dict(
                toolchain=dict(flags=c.SHARED_FLAGS),
                generated_c_comparison=dict(sha256=c.CODE["shared"]),
            ),
        )
        c.write(leaf / "built.json", dict(seal=c.digest(f)))
    return dict(reason="worker_exit", returncode=0)


class Child:
    stdout = ["synthetic worker host\n"]

    def __enter__(self):
        self.code = c.main()
        return self

    def wait(self):
        return self.code

    def __exit__(self, *a):
        pass


def fake(cmd, *args, **kwargs):
    if "experiments.a1_closure.pi_campaign" in cmd:
        return Child()
    return orig(cmd, *args, **kwargs)


host = root / "model"
host.write_text("Raspberry Pi 5")
native = Path.read_text
with ExitStack() as s:
    for k, v in dict(
        HOME=home,
        ART=home / "shared",
        SEAL=home / "seal",
        condition=lambda *a: [],
        supervise=worker,
        host=lambda: None,
        environment=lambda: {},
        pi_health=lambda: dict(temperature_c=30, throttled_flags=0, core_frequency_khz={"0": 123}),
    ).items():
        s.enter_context(patch.object(c, k, v))
    home.mkdir()
    c.write(
        home / "approved-workloads.json",
        [dict(label="double", process_name="test", argv_token="test")],
    )
    s.enter_context(patch.object(run.platform, "system", lambda: "Linux"))
    s.enter_context(patch.object(run.platform, "machine", lambda: "aarch64"))
    s.enter_context(
        patch.object(
            Path,
            "read_text",
            lambda p, *a, **k: native(host if str(p) == "/proc/device-tree/model" else p, *a, **k),
        )
    )
    s.enter_context(patch.object(run.shutil, "which", lambda x: "/dummy"))
    s.enter_context(
        patch.object(run.shutil, "disk_usage", lambda path: SimpleNamespace(free=20 * 2**30))
    )
    s.enter_context(
        patch.object(c.psutil, "virtual_memory", lambda: SimpleNamespace(available=2 * 2**30))
    )
    s.enter_context(patch.object(run.subprocess, "Popen", fake))
    assert run.main() == 0 and len(calls) == 11
    sys.argv.append("--resume")
    assert run.main() == 0 and len(calls) == 11
for archive in root.glob("APEX-results-*.tar.gz"):
    assert run.sha(archive) in archive.name
    with tarfile.open(archive) as t:
        assert all(json.load(t.extractfile("coverage.json")).values())
print("synthetic operator workflow and no-repeat resume passed")
