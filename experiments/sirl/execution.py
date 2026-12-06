"""Serial subprocess admission and the two-hour numerical wall budget."""

import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from .config import LearningConfig, Protocol, identity
from .history import write
from .source import export, sha, verify

ROOT = Path(__file__).resolve().parents[2]


def producer_hashes():
    return {
        str(p.relative_to(ROOT)): sha(p) for p in sorted((ROOT / "experiments/sirl").rglob("*.py"))
    }


class Execution:
    def __init__(self, output, learning=LearningConfig(), protocol=Protocol()):
        self.output = Path(output).resolve()
        self.learning, self.protocol = learning, protocol
        self.output.mkdir(parents=True, exist_ok=True)
        self.runtime = self.output / "runtime"
        export(ROOT, self.runtime)
        # A new output/configuration must not reset the task's aggregate numerical allowance.
        self.ledger_path = ROOT / "results/sirl_w1_execution_budget.json"

    def ledger(self):
        return json.loads(self.ledger_path.read_text()) if self.ledger_path.exists() else []

    def preflight(self):
        import shutil

        import psutil

        gate = json.loads((self.output / "stage_a.json").read_text())
        if not gate["passed"] or gate["producer_sha256"] != producer_hashes():
            raise ValueError("Stage A absent/stale; no numerical dispatch")
        if gate["runtime_manifest_sha256"] != sha(self.runtime / "source.json"):
            raise ValueError("Stage A runtime authority changed")
        verify(self.runtime)
        if shutil.disk_usage(self.output).free < 2**30:
            raise ValueError("Preserve the 1 GiB disk floor")
        for name in ("MEASURED_ACTIVE", "D3_ACTIVE"):
            for guard in (ROOT / "results").rglob(name):
                raise RuntimeError("Existing measurement guard: " + str(guard))
        competing = []
        for process in psutil.process_iter(["pid", "cmdline"]):
            command = " ".join(process.info["cmdline"] or [])
            if process.pid != os.getpid() and any(
                v in command
                for v in (
                    "sirl/worker.py",
                    "task007",
                    "threading_study/worker",
                    "apex_workbench.lap.execution worker",
                    "nmpc_scratch_worker.py",
                )
            ):
                # A shell containing our own CLI is not a numerical worker.
                if "python" in command.lower() and " -c " not in command:
                    competing.append(dict(pid=process.pid, command=command))
        if competing:
            raise RuntimeError("Competing numerical activity: " + repr(competing))
        ledger = self.ledger()
        if len(ledger) >= self.protocol.maximum_trials:
            raise ValueError("Trial count exhausted")
        remaining = self.protocol.numerical_wall_s - sum(v["wall_s"] for v in ledger)
        if remaining <= 0:
            raise ValueError("Two-hour numerical wall budget exhausted")
        used = sum(p.stat().st_size for p in self.output.rglob("*") if p.is_file())
        if used >= self.protocol.total_output_bytes:
            raise ValueError("Aggregate output ceiling reached")
        return remaining

    def trial(self, name, kind, reduction, weights):

        if kind not in ("pilot", "full") or reduction not in (0.0, 0.05, 0.10, 0.15):
            raise ValueError("Unapproved numerical trial")
        remaining = self.preflight()
        folder = self.output / "trials" / name
        folder.mkdir(parents=True, exist_ok=False)
        request = self.make_request(name, kind, reduction, weights)
        write(folder / "request.json", request)
        return self._dispatch(folder, request, remaining)

    def make_request(self, name, kind, reduction, weights):
        return dict(
            schema="apex-sirl-trial/1",
            name=name,
            kind=kind,
            reduction=reduction,
            weights_m=weights,
            runtime=str(self.runtime),
            runtime_manifest_sha256=sha(self.runtime / "source.json"),
            learning=asdict(self.learning),
            protocol=asdict(self.protocol),
            producer_sha256=producer_hashes(),
        )

    def worker_path(self):
        return ROOT / "experiments/sirl/worker.py"

    def _dispatch(self, folder, request, remaining):
        import psutil

        name = request["name"]
        env = {k: v for k, v in os.environ.items() if not k.endswith("NUM_THREADS")}
        env.update(
            VECLIB_MAXIMUM_THREADS="1",
            PYTHONDONTWRITEBYTECODE="1",
            PYTHONHASHSEED="0",
            MPLCONFIGDIR="/private/tmp/apex-sirl-matplotlib",
        )
        guard_path = self.output / "MEASURED_ACTIVE"
        with guard_path.open("x") as lease, (folder / "worker.log").open("x") as log:
            fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            lease.write(json.dumps(dict(owner=os.getpid(), trial=name)))
            lease.flush()
            started = time.monotonic()
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(self.worker_path()),
                    str(folder / "request.json"),
                ],
                env=env,
                stdout=log,
                stderr=log,
                cwd=ROOT,
                start_new_session=True,
            )
            observations, reason = [], None
            try:
                while process.poll() is None:
                    elapsed = time.monotonic() - started
                    try:
                        child = psutil.Process(process.pid)
                        cpu = child.cpu_times()
                        observation = dict(
                            elapsed_s=elapsed,
                            rss_bytes=child.memory_info().rss,
                            threads=child.num_threads(),
                            cpu_s=cpu.user + cpu.system,
                        )
                        observations.append(observation)
                        size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
                        if elapsed > min(remaining, self.protocol.trial_wall_s):
                            reason = "wall_budget"
                        elif observation["rss_bytes"] > self.protocol.rss_bytes:
                            reason = "rss_budget"
                        elif size > self.protocol.trial_output_bytes:
                            reason = "output_budget"
                    except psutil.NoSuchProcess:
                        continue
                    if reason:
                        os.killpg(process.pid, signal.SIGTERM)
                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            os.killpg(process.pid, signal.SIGKILL)
                        break
                    time.sleep(0.1)
                process.wait()
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
                guard_path.unlink()
            elapsed = time.monotonic() - started
        ledger = self.ledger()
        ledger.append(
            dict(
                name=name,
                output=str(self.output),
                wall_s=elapsed,
                returncode=process.returncode,
                resource_stop=reason,
                request_id=identity(request),
            )
        )
        self.ledger_path.write_text(json.dumps(ledger, indent=2) + "\n")
        write(
            folder / "execution.json",
            dict(
                **ledger[-1],
                observations=observations,
                source_unchanged=request["producer_sha256"] == producer_hashes(),
            ),
        )
        if process.returncode or reason:
            raise RuntimeError("Numerical worker stopped; preserve " + str(folder))
        if request["producer_sha256"] != producer_hashes():
            raise RuntimeError("Experiment source changed during the worker")
        if self.protocol.assessment_mode == "controlled_offline_w1_b":
            from .offline import assess_record

            result = assess_record(folder)
            write(folder / "offline_assessment.json", result)
            return result
        return json.loads((folder / "report.json").read_text())
