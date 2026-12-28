"""Dispatch unified experiments through the existing single-worker lease."""

import json
import os
import subprocess
import sys
import uuid
from datetime import datetime
from time import monotonic

from .jobs import action
from .sandbox import LAB, MAX_SIM_S, RESULTS, THREAD_ENV, WORKER_WALL_S, verify
from .unified_configuration import finite_number, validate_scenario
from .unified_worker import MIN_DURATION_NS, NS, source_binding
from .weights import baseline


def start(seconds, configuration=None, note=None, *, scenario, start_paused=False, wall_s=None):
    configuration = baseline() if configuration is None else configuration
    if not finite_number(seconds) or not MIN_DURATION_NS / NS <= seconds <= MAX_SIM_S:
        raise ValueError("Experiment duration must be within the Workbench sandbox")
    wall_limit = WORKER_WALL_S if wall_s is None else wall_s
    if not finite_number(wall_limit) or not 0 < wall_limit <= WORKER_WALL_S:
        raise ValueError("Worker wall limit must be within the Workbench sandbox")
    if type(start_paused) is not bool:
        raise ValueError("Start-paused setting must be Boolean")
    policy = verify()
    scenario = validate_scenario(scenario, configuration)
    request = dict(
        evidence="SCRATCH",
        stop_ns=round(seconds * NS),
        wall_limit_s=wall_limit,
        policy=policy,
        configuration=configuration,
        scenario=scenario,
        note=note or {},
        start_paused=start_paused,
        adapter_sources=source_binding(),
    )
    RESULTS.mkdir(parents=True, exist_ok=True)
    folder = RESULTS / (datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
    folder.mkdir()
    (folder / "request.json").write_text(json.dumps(request, indent=2, allow_nan=False))
    action(folder, "pause" if start_paused else "run")
    env = os.environ | dict.fromkeys(THREAD_ENV, "1")
    started = monotonic()
    with (folder / "worker.log").open("x") as log:
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", str(LAB / "unified_worker.py"), str(folder)],
            env=env,
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    return folder, process, started
