"""One bounded process, with controls independent of browser playback."""

import json
import os
import subprocess
import sys
import uuid
from datetime import datetime
from time import monotonic

from .sandbox import LAB, RESULTS, THREAD_ENV, verify
from .weights import baseline, parse


def action(folder, mode):
    temporary = folder / f".{uuid.uuid4().hex}.action"
    temporary.write_text(f"{mode} {uuid.uuid4().hex}\n")
    temporary.replace(folder / "action")


def start(seconds, configuration=None, note=None):
    configuration = baseline() if configuration is None else configuration
    parse(configuration)
    policy = verify()
    RESULTS.mkdir(parents=True, exist_ok=True)
    folder = RESULTS / (datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:8])
    folder.mkdir()
    (folder / "request.json").write_text(json.dumps(
        dict(evidence="SCRATCH", stop_ns=round(seconds * 1e9), policy=policy,
             configuration=configuration, note=note or {}), indent=2
    ))
    action(folder, "run")
    env = os.environ | dict.fromkeys(THREAD_ENV, "1")
    started = monotonic()
    with (folder / "worker.log").open("x") as log:
        process = subprocess.Popen(
            [sys.executable, "-I", "-B", str(LAB / "worker.py"), str(folder)],
            env=env, cwd=folder, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
        )
    return folder, process, started
