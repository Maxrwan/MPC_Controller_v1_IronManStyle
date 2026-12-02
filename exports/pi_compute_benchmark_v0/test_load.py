"""Optimizer-free software checks. Fixture counters are never numerical evidence."""

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from common import ROOT, THREAD_ENV
from load import duration_value, supervise
from load_stats import REPORT_LIMIT, Evidence, Histogram, atomic_write, verify_package
from load_worker import Boundary, LoadStop, reset_window


def fixture(kind, output):
    """Short subprocess fixture only; no controller, plant, or optimization imports."""
    output = Path(output)
    stopped = []
    signal.signal(signal.SIGTERM, lambda *args: stopped.append(True) if kind != "hang" else None)
    atomic_write(
        output / "worker_summary.json",
        {
            "status": "RUNNING",
            "optimizer_free_fixture": True,
            "metrics": {},
            "counts": {"fixture_calls": 1},
        },
    )
    if kind == "fail":
        atomic_write(
            output / "worker_summary.json",
            {
                "status": "FAILED",
                "detail": "CONTROLLED_FAILURE",
                "optimizer_free_fixture": True,
                "metrics": {},
                "counts": {"preparations_failed": 1},
            },
        )
        return 2
    if kind == "noisy":
        sys.stdout.write("x" * 200000)
        sys.stdout.flush()
    while not stopped:
        if kind != "hang":
            atomic_write(output / "heartbeat.json", {"monotonic_s": time.monotonic()})
        time.sleep(0.01)
    atomic_write(
        output / "worker_summary.json",
        {
            "status": "INTERRUPTED" if kind == "interrupt" else "COMPLETE",
            "optimizer_free_fixture": True,
            "metrics": {},
            "counts": {},
        },
    )
    return 130 if kind == "interrupt" else 2 if kind == "latefail" else 0


def controlled_worker(output, failed_solver=False, fallback=False, delegate_error=False):
    """Exercise worker plumbing through inert module fixtures; never vehicle dynamics."""
    os.environ.update(THREAD_ENV)
    sys.path.insert(0, str(ROOT / "vendor/src"))
    import casadi as ca
    import load_worker
    import numpy as np

    import apex.control.trajectory.packet as packets
    import apex.control.trajectory.tracker as trackers
    import apex.models.vehicle.dynamic_bicycle as plants
    import apex.simulation.asynchronous as asynchronous

    calls = {"compose": 0, "solver": 0, "windows": 0}

    class Solver:
        def solve(self, request):
            calls["solver"] += 1
            return types.SimpleNamespace(
                success=not failed_solver,
                status="CONTROLLED_FIXTURE",
                statistics={"solve_time": 0.001, "iterations": 1, "primal_infeasibility": 0.0},
            )

    class Controller:
        parameters = object()
        solver = Solver()
        solution = None

        def reset(self):
            self.solution = None

    controller = Controller()

    class Tracker:
        def __init__(self, *args):
            self.previous = np.zeros(2)

        def update(self, *args):
            self.previous[:] = 1.0
            return np.zeros(2), {"total_time": 0.0001}

    class Plant:
        def __init__(self, *args, **kwargs):
            pass

        def step(self, state, control, dt):
            return state  # Inert protocol fixture; no simulated dynamics claim.

        def diagnostics(self, *args):
            return None

    class Buffer:
        def __init__(self):
            self.active = None

        def insert(self, packet, when):
            self.active = packet
            return True, "FIXTURE"

    class Delegate:
        def prepare(self, plan_id, *args, **kwargs):
            if delegate_error:
                raise RuntimeError("CONTROLLED_PREPARATION_EXCEPTION")
            result = controller.solver.solve(object())
            controller.solution = "STALE_FIXTURE_STATE"
            return (None if failed_solver else types.SimpleNamespace(plan_id=plan_id)), {
                "success": result.success,
                "planner_total_time": 0.01,
                "prediction_time": 0.001,
                "preview_time": 0.002,
                "gain_time": 0.003,
            }

    def compose(tracker_class):
        calls["compose"] += 1
        return controller, Delegate(), tracker_class(), object(), {"fixture": True}

    class Runner:
        def __init__(self, plant, planner, tracker, *args):
            self.plant, self.planner, self.tracker = plant, planner, tracker
            self.fallback = Mock()

        def run(self, initial):
            calls["windows"] += 1
            if (
                controller.solution is not None
                or self.buffer.active is not None
                or np.any(self.tracker.previous)
            ):
                raise AssertionError("Window state leaked")
            if self.estimator.samples or self.urgent.pending:
                raise AssertionError("Schedule state leaked")
            if fallback:
                self.fallback.compute_control(initial, {})
            packet, _ = self.planner.prepare(
                0, initial, 0.0, 0.0, self.buffer, self.tracker, startup=True
            )
            self.buffer.insert(packet, 0.0)
            self.tracker.update(initial, self.buffer, 0.0)
            self.plant.diagnostics(initial, np.zeros(2))
            for _ in range(400):
                self.plant.step(initial, np.zeros(2), 0.005)
            self.estimator.samples.append(0.1)
            self.urgent.pending = True
            return {
                "controls": [{"total_time": 0.0007, "cpu_time": 0.0006}],
                "stop_reason": "duration",
                "failure": None,
            }

    original = Boundary.check

    def boundary(self, stage):
        if stage == "window_reset" and self.evidence.counts["windows_finalized"] == 3:
            raise LoadStop("duration_reached")
        return original(self, stage)

    with (
        patch.dict(sys.modules, {"runtime": types.SimpleNamespace(compose=compose)}),
        patch.object(trackers, "TrajectoryTracker", Tracker),
        patch.object(plants, "DynamicBicycle", Plant),
        patch.object(packets, "TrajectoryBuffer", Buffer),
        patch.object(asynchronous, "AsyncRunner", Runner),
        patch.object(Boundary, "check", boundary),
        patch.object(ca, "nlpsol", side_effect=AssertionError("Optimizer prohibited in fixture")),
    ):
        result = load_worker.run(output, time.monotonic() + 30)
    return result, calls


class LoadTests(unittest.TestCase):
    def temporary(self):
        return tempfile.TemporaryDirectory(dir=ROOT / "results")

    def command(self, output, kind="normal"):
        return [sys.executable, str(Path(__file__).resolve()), "--fixture", kind, str(output)]

    def test_duration_is_bounded_finite_wall_seconds(self):
        self.assertEqual(duration_value("1800"), 1800)
        for value in ("nan", "inf", "-1", "0", "1801"):
            with self.assertRaises(argparse.ArgumentTypeError):
                duration_value(value)

    def test_histogram_quantiles_have_declared_bounds(self):
        h = Histogram(0.1)
        values = [0.0, 0.001, 0.01, 0.02, 0.1, 0.2, 0.3, 0.4, 1.0, 2.0]
        for value in values:
            h.add(value)
        result = h.snapshot()
        self.assertAlmostEqual(result["mean_s"], sum(values) / len(values))
        self.assertEqual(result["exceeding_period_count"], 5)
        for fraction, key in ((0.5, "p50"), (0.95, "p95"), (0.99, "p99")):
            actual = values[math.ceil(len(values) * fraction) - 1]
            self.assertLessEqual(result[key]["lower_s"], actual)
            self.assertGreaterEqual(result[key]["upper_s"], actual)
        self.assertEqual(sum(h.bins) + h.zero, h.count)

    def test_retention_stays_bounded_with_long_stream(self):
        evidence = Evidence()
        for index in range(50000):
            evidence.add("preparation", 0.1 + index % 100 / 1000, 0.1)
            if index % 100 == 0:
                evidence.failure("fixture", {"detail": "z" * 10000})
                evidence.windows.append({"index": index})
        result = evidence.snapshot()
        self.assertEqual(len(evidence.metrics["preparation"].bins), 2048)
        self.assertEqual(len(result["last_windows"]), 8)
        self.assertEqual(len(result["first_failures"]), 8)
        self.assertEqual(len(result["last_failures"]), 8)
        self.assertEqual(result["metrics"]["preparation"]["count"], 50000)
        with self.temporary() as folder:
            path = Path(folder) / "summary.json"
            atomic_write(path, result)
            self.assertLess(path.stat().st_size, 200000)
            atomic_write(path, {"status": "REPLACED"})
            self.assertEqual(len(list(Path(folder).iterdir())), 1)
            with self.assertRaisesRegex(ValueError, "ceiling"):
                atomic_write(path, {"oversize": "x" * REPORT_LIMIT})
            self.assertEqual(json.loads(path.read_text())["status"], "REPLACED")

    def test_native_state_is_reset_without_rebuilding_backend(self):
        controller, fallback = Mock(), Mock()
        tracker = types.SimpleNamespace(previous=[1.0, 2.0])

        # A slice-assignable array fixture; assertions concern reset protocol, not dynamics.
        class Previous(list):
            def __setitem__(self, key, value):
                if isinstance(key, slice) and isinstance(value, float):
                    value = [value] * len(self)
                super().__setitem__(key, value)

        tracker.previous = Previous([1.0, 2.0])
        runner = types.SimpleNamespace(fallback=fallback)
        buffer, estimate, urgent = object(), object(), object()
        reset_window(controller, tracker, runner, buffer, estimate, urgent)
        controller.reset.assert_called_once()
        fallback.reset.assert_called_once()
        self.assertEqual(tracker.previous, [0.0, 0.0])
        self.assertIs(runner.buffer, buffer)
        self.assertIs(runner.estimator, estimate)
        self.assertIs(runner.urgent, urgent)

    def test_boundary_deadline_and_interruption_preserve_partial_summary(self):
        with self.temporary() as folder:
            boundary = Boundary(Path(folder), time.monotonic() - 1, Evidence())
            with self.assertRaisesRegex(LoadStop, "duration_reached"):
                boundary.check("fixture")
            boundary.window_simulated_s = 0.125
            boundary.report("INTERRUPTED", "fixture")
            saved = json.loads((Path(folder) / "worker_summary.json").read_text())
            self.assertEqual(saved["simulated_driving_duration_s"], 0.125)
            boundary.deadline = time.monotonic() + 10
            boundary.reason = "interrupted"
            with self.assertRaisesRegex(LoadStop, "interrupted"):
                boundary.check("fixture")

    def test_supervisor_uses_elapsed_wall_time(self):
        with self.temporary() as folder:
            output = Path(folder)
            result = supervise(
                output,
                1.0,
                {"optimizer_free_fixture": True},
                worker_command=self.command(output),
                grace=0.5,
            )
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(result, 0)
            self.assertGreaterEqual(summary["actual_wall_duration_s"], 1.0)
            self.assertLess(summary["actual_wall_duration_s"], 3.0)
            self.assertTrue(summary["summary_only"])
            self.assertEqual(summary["status"], "COMPLETE")
            self.assertNotIn("states", summary)

    def test_failure_is_not_promoted_to_completion(self):
        with self.temporary() as folder:
            output = Path(folder)
            self.assertEqual(
                supervise(output, 5.0, {}, worker_command=self.command(output, "fail")), 2
            )
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["status"], "FAILED_OR_INCOMPLETE")
            self.assertEqual(summary["worker"]["counts"]["preparations_failed"], 1)

    def test_failed_exit_after_complete_report_remains_failed(self):
        with self.temporary() as folder:
            output = Path(folder)
            result = supervise(
                output, 1.0, {}, worker_command=self.command(output, "latefail"), grace=0.5
            )
            saved = json.loads((output / "summary.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(saved["worker"]["status"], "COMPLETE")
            self.assertEqual(saved["worker_exit_code"], 2)
            self.assertEqual(saved["status"], "FAILED_OR_INCOMPLETE")

    def test_watchdog_kills_stalled_worker_and_keeps_checkpoint(self):
        with self.temporary() as folder:
            output = Path(folder)
            # Ignore TERM before Python imports, so this tests forced-kill handling
            # rather than racing a cold interpreter's default TERM disposition.
            command = [
                "sh",
                "-c",
                'trap "" TERM; exec "$@"',
                "fixture",
                *self.command(output, "hang"),
            ]
            atomic_write(
                output / "worker_summary.json",
                {
                    "status": "RUNNING",
                    "optimizer_free_fixture": True,
                    "counts": {"fixture_calls": 1},
                    "metrics": {},
                },
            )
            self.assertEqual(
                supervise(
                    output,
                    5.0,
                    {},
                    worker_command=command,
                    watchdog=0.5,
                    grace=0.1,
                ),
                2,
            )
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(summary["stop_reason"], "watchdog_expired")
            self.assertTrue(summary["forced_kill"])
            self.assertEqual(summary["worker"]["counts"]["fixture_calls"], 1)

    def test_interrupt_stops_child_cleanly(self):
        with self.temporary() as folder:
            output = Path(folder)
            timer = threading.Timer(0.3, lambda: os.kill(os.getpid(), signal.SIGINT))
            timer.start()
            try:
                result = supervise(
                    output, 5.0, {}, worker_command=self.command(output, "interrupt"), grace=0.5
                )
            finally:
                timer.cancel()
            summary = json.loads((output / "summary.json").read_text())
            self.assertEqual(result, 130)
            self.assertFalse(summary["forced_kill"])
            self.assertEqual(summary["status"], "INTERRUPTED")

    def test_stdout_retention_is_capped(self):
        with self.temporary() as folder:
            output = Path(folder)
            supervise(output, 1.0, {}, worker_command=self.command(output, "noisy"), grace=0.5)
            self.assertLessEqual((output / "worker_tail.log").stat().st_size, 16384)

    def test_source_and_package_identities(self):
        self.assertEqual(verify_package()["scientific"], "48adbdf64d492592d15e23c917aca71fa58aa8a5")
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            verify_package("0" * 64)

    def test_worker_reuses_backend_and_resets_three_windows(self):
        with self.temporary() as folder:
            result, calls = controlled_worker(Path(folder))
            saved = json.loads((Path(folder) / "worker_summary.json").read_text())
            self.assertEqual(result, 0, saved.get("detail"))
            self.assertEqual(calls, {"compose": 1, "solver": 3, "windows": 3})
            self.assertEqual(saved["counts"]["windows_finalized"], 3)
            self.assertEqual(saved["counts"]["preparations_successful"], 3)
            self.assertEqual(saved["metrics"]["tvlqr_update_cpu"]["count"], 3)
            self.assertEqual(saved["metrics"]["validated_request_cpu_finalized"]["count"], 3)
            self.assertFalse((Path(folder) / "raw_simulation.json").exists())

    def test_worker_failed_preparation_is_retained(self):
        with self.temporary() as folder:
            result, calls = controlled_worker(Path(folder), failed_solver=True)
            saved = json.loads((Path(folder) / "worker_summary.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(saved["counts"]["preparations_failed"], 1)
            self.assertEqual(saved["counts"]["ipopt_failed"], 1)
            self.assertEqual(calls["compose"], 1)
            self.assertEqual(saved["first_failures"][0]["kind"], "preparation_failed")

    def test_worker_fallback_request_stops_without_retry(self):
        with self.temporary() as folder:
            result, calls = controlled_worker(Path(folder), fallback=True)
            saved = json.loads((Path(folder) / "worker_summary.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(saved["counts"]["fallback_requests"], 1)
            self.assertEqual(calls["windows"], 1)

    def test_worker_preparation_exception_counts_as_failure(self):
        with self.temporary() as folder:
            result, calls = controlled_worker(Path(folder), delegate_error=True)
            saved = json.loads((Path(folder) / "worker_summary.json").read_text())
            self.assertEqual(result, 2)
            self.assertEqual(saved["counts"]["preparations_failed"], 1)
            self.assertEqual(saved["counts"]["preparations_censored"], 0)
            self.assertEqual(saved["first_failures"][0]["kind"], "preparation_exception")

    def test_original_benchmark_entry_is_optimizer_free_to_import(self):
        import benchmark

        self.assertIsNot(benchmark.main, __import__("load").main)
        self.assertNotIn("load_worker", benchmark.__dict__)
        self.assertEqual(benchmark.summarize([], [])["tracker_update"]["count"], 0)

    def test_launcher_selects_new_image_only_for_duration(self):
        with self.temporary() as folder:
            folder = Path(folder)
            (folder / "run.sh").write_bytes((ROOT / "run.sh").read_bytes())
            (folder / "run-load.sh").write_text('#!/bin/sh\nprintf "LOAD:%s\\n" "$*"\n')
            (folder / "run-load.sh").chmod(0o755)
            result = subprocess.run(
                ["sh", str(folder / "run.sh"), "--duration", "1800", "--summary-only"],
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertIn("LOAD:--duration 1800 --summary-only", result.stdout)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--fixture":
        raise SystemExit(fixture(sys.argv[2], sys.argv[3]))
    unittest.main()
