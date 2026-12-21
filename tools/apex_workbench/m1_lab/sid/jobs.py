"""SID uses the same worker lock and independent process controls as WB-M3."""

import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime
from time import monotonic
from uuid import uuid4

from .. import jobs as racing
from ..sandbox import RESULTS, ROOT, THREAD_ENV, digest, verify
from .estimate import MAX_EVAL

HERE = Path(__file__).resolve().parent
SID_RESULTS = RESULTS / "system-identification"
MAX_WALL = 180


def policy():
    base = verify()
    binding = json.loads((HERE / "policy.json").read_text())
    for name, expected in binding["files"].items():
        if digest(HERE/name) != expected:
            raise ValueError(f"WB-SID source identity differs for {name}")
    if binding["racing_policy_sha256"] != digest(HERE.parent/"policy_m3.json"):
        raise ValueError("Frozen WB-M3 dependency policy differs")
    return binding | {"frozen_release": base["frozen_release"], "evaluation_cap": MAX_EVAL}


def start(request, *, wall_s=MAX_WALL):
    if type(wall_s) is not int or not 1 <= wall_s <= MAX_WALL:
        raise ValueError("Invalid worker wall allocation")
    SID_RESULTS.mkdir(parents=True, exist_ok=True)
    folder = SID_RESULTS / (datetime.now().strftime("%Y%m%d-%H%M%S-")+uuid4().hex[:8])
    folder.mkdir()
    (folder/"request.json").write_text(json.dumps(
        dict(request=request, evidence="SCRATCH", wall_s=wall_s, policy=policy()), allow_nan=False
    ))
    racing.action(folder, "run")
    env = os.environ | dict.fromkeys(THREAD_ENV, "1")
    started = monotonic()
    with (folder/"worker.log").open("x") as log:
        worker = subprocess.Popen(
            [sys.executable, "-I", "-B", str(HERE/"worker.py"), str(folder)],
            env=env, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
        )
    return folder, worker, started
