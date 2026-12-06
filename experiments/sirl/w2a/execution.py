"""Reuse the serial W1 supervisor with separate repository-shared W2 allocation and packets."""

import fcntl
import json
import os
import subprocess
from dataclasses import asdict
from pathlib import Path

from ..config import LearningConfig
from ..execution import ROOT, Execution, producer_hashes
from ..history import write
from ..source import export, sha
from .config import ALLOCATION, SCHEMA, W2Protocol


def explicitly_inactive(record, pid_exists):
    pid = record.get("pid")
    return record.get("active") is False and (
        pid is None or (isinstance(pid, int) and not pid_exists(pid))
    )


class W2Execution(Execution):
    def __init__(self, output):
        self.output = Path(output).resolve()
        self.output.mkdir(parents=True, exist_ok=True)
        self.learning, self.protocol = LearningConfig(), W2Protocol()
        self.runtime = self.output / "runtime"
        export(ROOT, self.runtime)
        common = Path(
            subprocess.check_output(
                ["git", "rev-parse", "--git-common-dir"], cwd=ROOT, text=True
            ).strip()
        )
        if not common.is_absolute():
            common = (ROOT / common).resolve()
        self.shared_results = common.parent / "results"
        self.ledger_path = self.shared_results / "sirl_w2_execution_budget.json"
        self.preparation_path = self.shared_results / "sirl_w2_preparation_costs.json"
        self.w1_path = self.shared_results / "sirl_w1_execution_budget.json"
        self.w1_expected = json.loads((ROOT / "docs/sirl_w2/results_summary.json").read_text())[
            "shared_W1_budget"
        ]["sha256"]
        self.check_w1()
        allocation = self.shared_results / "sirl_w2_allocation.json"
        contract = dict(
            authority=ALLOCATION,
            numerical_wall_s=3600,
            maximum_trials=14,
            W1_ledger_sha256=self.w1_expected,
            accounting="controller supervisor wall plus production reference preparation",
        )
        if allocation.exists():
            if json.loads(allocation.read_text()) != contract:
                raise ValueError("Existing W2 allocation differs; no reset permitted")
        else:
            if self.ledger_path.exists():
                raise ValueError("Orphan existing W2 ledger; no reset permitted")
            write(allocation, contract)
        if not self.ledger_path.exists():
            write(self.ledger_path, [])
        if not self.preparation_path.exists():
            write(self.preparation_path, [])
        self.shared_guard = self.shared_results / "sirl_w2_a_lease/MEASURED_ACTIVE"

    def check_w1(self):
        if sha(self.w1_path) != self.w1_expected:
            raise ValueError("Original W1 budget changed")

    def preparation_costs(self):
        return json.loads(self.preparation_path.read_text())

    def spent(self):
        return sum(row["wall_s"] for row in self.ledger() + self.preparation_costs())

    def charge_preparation(self, name, wall_s, detail):
        rows = self.preparation_costs()
        if any(r["name"] == name for r in rows):
            raise ValueError("Preparation already charged; no overwrite/retry")
        rows.append(dict(name=name, wall_s=wall_s, detail=detail, authority=ALLOCATION))
        self.preparation_path.write_text(json.dumps(rows, indent=2) + "\n")

    def activity(self):
        import psutil

        roots = subprocess.check_output(
            ["git", "worktree", "list", "--porcelain"], cwd=ROOT, text=True
        )
        inactive = []
        for line in roots.splitlines():
            if line.startswith("worktree "):
                for name in ("MEASURED_ACTIVE", "D3_ACTIVE"):
                    for guard in (Path(line[9:]) / "results").rglob(name):
                        if (
                            guard == self.shared_guard
                            and json.loads(guard.read_text()).get("owner") == os.getpid()
                        ):
                            continue
                        try:
                            record = json.loads(guard.read_text())
                        except (ValueError, OSError):
                            record = {}
                        if explicitly_inactive(record, psutil.pid_exists):
                            inactive.append(dict(path=str(guard), sha256=sha(guard), record=record))
                            continue  # Preserve explicitly inactive records; do not remove guards.
                        raise RuntimeError("Competing measurement lease: " + str(guard))
        for process in psutil.process_iter(["pid", "cmdline"]):
            command = " ".join(process.info["cmdline"] or [])
            if (
                process.pid != os.getpid()
                and "python" in command.lower()
                and any(
                    token in command
                    for token in (
                        "sirl/worker.py",
                        "sirl/w2a/worker.py",
                        "task007",
                        "nmpc_scratch_worker",
                        "compute_benchmark",
                        "apex_workbench.lap.execution worker",
                        "threading_study/worker",
                    )
                )
            ):
                raise RuntimeError("Competing numerical worker: " + command)
        self.inactive_guards = inactive

    def preflight(self):
        self.check_w1()
        self.activity()
        if len(self.ledger()) >= 14 or self.spent() >= 3600:
            raise ValueError("Separate W2 allocation exhausted")
        if json.loads((self.output / "frozen_protocol.json").read_text())["protocol"] != json.loads(
            json.dumps(asdict(self.protocol))
        ):
            raise ValueError("Prospectively frozen W2 protocol changed")
        return min(super().preflight(), 3600 - self.spent())

    def make_request(self, name, kind, reduction, weights):
        from ..velocity.config import VelocityConfig

        if reduction != 0:
            raise ValueError("W2 permits only the fixed lower-friction scenario")
        packet = json.loads((self.packet / "packet.json").read_text())
        return dict(
            schema=SCHEMA,
            dispatch_authority=ALLOCATION,
            name=name,
            kind=kind,
            reduction=0.0,
            weights_m=weights,
            velocity_config=asdict(VelocityConfig()),
            runtime=str(self.runtime),
            runtime_manifest_sha256=sha(self.runtime / "source.json"),
            learning=asdict(self.learning),
            protocol=asdict(self.protocol),
            producer_sha256=producer_hashes(),
            packet_folder=str(self.packet),
            packet_sha256=sha(self.packet / "packet.json"),
            target_sha256=packet["target_sha256"],
        )

    def worker_path(self):
        return ROOT / "experiments/sirl/w2a/worker.py"

    def execute(self, name, kind, packet):
        from ..reference import package_identity

        self.packet = Path(packet).resolve()
        weights = json.loads((self.packet / "packet.json").read_text())["lateral_weights_m"]
        with (self.shared_results / "sirl_w2_numerical.lock").open("a+") as lease:
            fcntl.flock(lease.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.activity()
            write(self.shared_guard, dict(owner=os.getpid(), trial=name, authority=ALLOCATION))
            try:
                result = super().trial(name, kind, 0.0, weights)
                folder = self.output / "trials" / name
                write(
                    folder / "authority.json",
                    dict(
                        files={
                            n: sha(folder / n)
                            for n in (
                                "request.json",
                                "composition.json",
                                "native.json.gz",
                                "report.json",
                                "post_source.json",
                            )
                        },
                        commanded_sha256=package_identity(folder / "reference"),
                        scope="controlled_synthetic_native_recording",
                    ),
                )
                return result
            finally:
                self.shared_guard.unlink()
                self.check_w1()
