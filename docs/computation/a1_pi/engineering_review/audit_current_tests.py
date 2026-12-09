"""Independent one-use optimizer-free review check on the exact current sources."""
import contextlib
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
start = perf_counter()
from physics_refinement_v2.run import preflight
from threading_study.config import configure_accelerate

checked = preflight(ROOT, aggregate_limit=3 * 2**30)
native = configure_accelerate(1)
import pytest
import psutil
from threadpoolctl import threadpool_info

selection = [
    "-ra", "-q", "-p", "no:cacheprovider",
    "--basetemp=" + str(OUT / "audit_test_tmp"),
    "tests/unit/test_a1_pi.py", "-k", "not test_C_chronology_with_unchanged_runner",
]
record = dict(
    reviewed_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
    selection=selection, command=sys.argv, preflight=checked, native=native,
    scope="Focused independent optimizer-free review check. All four physical chronology fixtures excluded.",
    solver_or_plant_invocations="Forbidden by the current test module autouse guard; chronology exception deselected.",
    environment={k: os.environ.get(k) for k in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "PYTHONDONTWRITEBYTECODE", "PYTEST_DISABLE_PLUGIN_AUTOLOAD")},
    versions={n: importlib.metadata.version(n) for n in ("numpy", "scipy", "casadi", "pandas", "psutil", "threadpoolctl", "pytest")},
)
with (OUT / "audit_current_pytest.log").open("x") as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
    code = int(pytest.main(selection))
record["exit_code"] = code
record["imported_repository_sources"] = {
    name: {"path": str(Path(m.__file__).resolve().relative_to(ROOT)), "sha256": hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()}
    for name, m in tuple(sys.modules.items())
    if getattr(m, "__file__", None) and Path(m.__file__).is_file() and Path(m.__file__).resolve().is_relative_to(ROOT)
}
record["actual_process_threads"] = psutil.Process().num_threads()
record["actual_threadpools"] = threadpool_info()
record["free_disk_bytes"] = shutil.disk_usage(ROOT).free
record["elapsed_s"] = perf_counter() - start
assert record["actual_process_threads"] == 1
assert all(p["num_threads"] == 1 for p in record["actual_threadpools"])
with (OUT / "audit_current_result.json").open("x") as stream:
    json.dump(record, stream, indent=2)
    stream.write("\n")
print(json.dumps({k: record[k] for k in ("exit_code", "elapsed_s", "actual_process_threads", "free_disk_bytes")}))
raise SystemExit(code)
