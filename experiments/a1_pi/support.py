"""Portable read-only provenance, bounded statistics serialization and source gates."""

import hashlib
import importlib.metadata
import json
import math
import os
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/computation/a1_pi"


def safe(value):
    if isinstance(value, dict):
        return {str(k): safe(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None  # Original solver float64 bits remain in the backend evidence.
    if hasattr(value, "tolist"):
        return safe(value.tolist())
    return value


def write(path, payload):
    with Path(path).open("x") as stream:
        json.dump(safe(payload), stream, indent=2, allow_nan=False)
        stream.write("\n")


def verify():
    counts = {}
    for name in (
        "docs/physics_refinement_v2/gamma2_20261205/FREEZE_PROPOSAL.json",
        "docs/computation/a1_pi/source_manifest.json",
    ):
        d = json.loads((ROOT / name).read_text())
        hashes = d.get("execution_source_sha256", d.get("files", {}))
        if not hashes:
            raise ValueError("Missing source manifest")
        for relative, expected in hashes.items():
            actual = hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()
            if actual != expected:
                raise ValueError("Source/fixture mismatch: " + relative)
        counts[name] = len(hashes)
    return counts


def environment():
    import psutil
    from threadpoolctl import threadpool_info

    files = (
        list(Path("/sys/class/thermal").glob("thermal_zone*/temp"))
        + list(Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_governor"))
        + list(Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_cur_freq"))
    )
    observations = {}
    for path in files:
        try:
            observations[str(path)] = path.read_text().strip()
        except OSError:
            observations[str(path)] = None
    vc = {}
    for command in ("measure_temp", "get_throttled"):
        try:
            result = subprocess.run(
                ["vcgencmd", command], capture_output=True, text=True, timeout=2, check=False
            )
            vc[command] = dict(exit_code=result.returncode, stdout=result.stdout.strip())
        except (FileNotFoundError, subprocess.TimeoutExpired):
            vc[command] = None
    p = psutil.Process()
    pools = threadpool_info()
    if p.num_threads() != 1 or any(pool["num_threads"] != 1 for pool in pools):
        raise RuntimeError("Observed process/backend violates native SINGLE")
    return dict(
        platform=platform.platform(),
        machine=platform.machine(),
        hardware_identity={
            str(p): p.read_text(errors="replace").strip("\x00\n")
            for p in (
                Path("/proc/device-tree/model"),
                Path("/etc/os-release"),
                Path("/proc/cpuinfo"),
            )
            if p.is_file()
        },
        python=platform.python_version(),
        cpu_count=os.cpu_count(),
        cpu_affinity=p.cpu_affinity() if hasattr(p, "cpu_affinity") else None,
        process_threads=p.num_threads(),
        threadpools=pools,
        thread_environment={
            k: os.environ.get(k)
            for k in (
                "OPENBLAS_NUM_THREADS",
                "OMP_NUM_THREADS",
                "MKL_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS",
                "BLIS_NUM_THREADS",
            )
        },
        versions={
            k: importlib.metadata.version(k)
            for k in ("numpy", "scipy", "casadi", "pandas", "psutil", "threadpoolctl")
        },
        sysfs=observations,
        vcgencmd=vc,
        thermal_scope=(
            "Sampled before/after each preparation fixture and each mode; not continuous maxima."
        ),
    )
