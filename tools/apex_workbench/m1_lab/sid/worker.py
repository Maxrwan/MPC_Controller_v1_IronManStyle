"""Bounded offline task process. No online control or actuation path."""

import fcntl
import json
import resource
import signal
import sys
from pathlib import Path
from time import monotonic

# Set a ceiling before loading numerical dependencies.
PROCESS_STARTED = monotonic()
signal.alarm(180)
sys.path.append(str(Path(__file__).resolve().parents[4]))

from threadpoolctl import threadpool_limits

from tools.apex_workbench.m1_lab.sandbox import RESULTS
from tools.apex_workbench.m1_lab.sid import execution, jobs


class Cancelled(Exception):
    pass


class WallLimit(Exception):
    pass


def deadline(_signum, _frame):
    raise WallLimit


def main(folder):
    start = PROCESS_STARTED
    if folder.parent != jobs.SID_RESULTS or folder.is_symlink() or not folder.is_dir():
        raise ValueError("Expected an isolated SID run folder")
    submission = json.loads((folder/"request.json").read_text())
    limit = submission["wall_s"]
    if type(limit) is not int or not 1 <= limit <= jobs.MAX_WALL:
        raise ValueError("Invalid worker wall allocation")
    def write(name, value):
        part = folder/(name + ".tmp")
        part.write_text(json.dumps(value, allow_nan=False))
        part.replace(folder/name)
    def guard():
        if (folder/"action").read_text().split()[0] == "cancel":
            raise Cancelled
    def notify(text):
        write("progress.json", {"activity": text, "worker_wall_s": monotonic()-start})

    with (RESULTS/".worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if submission["policy"] != jobs.policy():
            raise ValueError("SID submission policy differs")
        resource.setrlimit(resource.RLIMIT_FSIZE, (64*2**20, 64*2**20))
        signal.signal(signal.SIGALRM, deadline)
        signal.setitimer(signal.ITIMER_REAL, max(.01, limit-(monotonic()-start)))
        result = {"disposition": "Worker interrupted"}
        try:
            with threadpool_limits(limits=1):
                result = execution.run(submission["request"], guard, write, notify)
        except Cancelled:
            result = {"disposition": "Cancelled"}
        except WallLimit:
            result = {"disposition": "Wall budget exhausted"}
        except (ValueError, KeyError, TypeError, RuntimeError, ArithmeticError) as error:
            result = {"disposition": "Input or execution failure", "reason": str(error)}
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            write("status.json", dict(result, worker_wall_s=monotonic()-start))


if __name__ == "__main__":
    main(Path(sys.argv[1]).absolute())
