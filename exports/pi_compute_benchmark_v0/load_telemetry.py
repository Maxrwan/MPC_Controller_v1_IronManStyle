"""One-Hz external monitoring, with bounded aggregates and a 120-sample ring."""

import json
import time
from collections import deque
from pathlib import Path


class Telemetry:
    def __init__(self, process, output):
        self.process, self.output = process, Path(output)
        self.samples = deque(maxlen=120)
        self.count = self.errors = 0
        self.peak_rss = 0
        self.thread_counts = set()
        self.previous = None
        self.previous_threads = {}
        self.max_active_threads = 0
        self.maximum_cpu_interval_cores = None
        self.ranges = {}
        self.last_throttling_stamp = None
        self.throttling_count = self.throttling_nonzero = 0
        self.throttling_or = 0
        self.last_throttling = None

    def observe(self, name, value):
        if name not in self.ranges:
            if len(self.ranges) >= 128:
                return
            self.ranges[name] = {"count": 0, "sum": 0.0, "minimum": value, "maximum": value}
        row = self.ranges[name]
        row.update(
            count=row["count"] + 1,
            sum=row["sum"] + value,
            minimum=min(value, row["minimum"]),
            maximum=max(value, row["maximum"]),
        )

    def sample(self):
        import psutil

        now = time.monotonic()
        try:
            cpu = self.process.cpu_times()
            threads = self.process.num_threads()
            thread_cpu = {
                str(t.id): t.user_time + t.system_time for t in self.process.threads()[:64]
            }
            rss = self.process.memory_info().rss
        except psutil.Error:
            self.errors += 1
            return
        self.count += 1
        self.peak_rss = max(self.peak_rss, rss)
        if len(self.thread_counts) < 128:
            self.thread_counts.add(threads)
        cpu_seconds = cpu.user + cpu.system
        row = {
            "monotonic_s": now,
            "process_cpu_s": cpu_seconds,
            "rss_bytes": rss,
            "process_thread_count": threads,
            "thread_cpu_s": thread_cpu,
        }
        active = sum(
            value > self.previous_threads.get(key, value) for key, value in thread_cpu.items()
        )
        self.max_active_threads = max(self.max_active_threads, active)
        self.previous_threads = thread_cpu
        if self.previous is not None:
            dt, dc = now - self.previous[0], cpu_seconds - self.previous[1]
            if dt >= 0.5 and dc >= 0:
                ratio = dc / dt
                row["interval_average_cpu_cores"] = ratio
                self.maximum_cpu_interval_cores = max(self.maximum_cpu_interval_cores or 0.0, ratio)
        self.previous = now, cpu_seconds
        sensors = {}
        paths = list(Path("/sys/class/thermal").glob("thermal_zone*/temp"))[:16]
        paths += list(Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_cur_freq"))[:64]
        for path in paths:
            try:
                value = float(path.read_text().strip()) / 1000
            except (OSError, ValueError):
                continue
            name = str(path)
            sensors[name] = value  # temp: C; scaling_cur_freq: MHz.
            self.observe(name, value)
        row["sensors"] = sensors
        try:
            path = self.output / "host-telemetry.json"
            if path.stat().st_size <= 1024:
                host = json.loads(path.read_text())
                if host["unix_s"] != self.last_throttling_stamp:
                    self.last_throttling_stamp = host["unix_s"]
                    flags = host.get("throttled")
                    if flags is not None:
                        value = int(flags, 16)
                        self.throttling_count += 1
                        self.throttling_nonzero += value != 0
                        self.throttling_or |= value
                        self.last_throttling = flags
                row["host_throttling"] = host
        except (OSError, ValueError, KeyError, TypeError):
            pass
        self.samples.append(row)

    def snapshot(self):
        return {
            "sample_count": self.count,
            "sampling_errors": self.errors,
            "nominal_interval_s": 1.0,
            "retained_recent_sample_limit": 120,
            "peak_sampled_worker_rss_bytes": self.peak_rss,
            "observed_process_thread_counts": sorted(self.thread_counts),
            "maximum_threads_with_cpu_delta": self.max_active_threads,
            "maximum_interval_average_cpu_cores": self.maximum_cpu_interval_cores,
            "cpu_observation_limit": "Approximately one-second counter differences, "
            "not instantaneous peak utilization. Initialization is included.",
            "sensor_ranges": {
                key: {**value, "mean": value["sum"] / value["count"]}
                for key, value in self.ranges.items()
            },
            "sensor_units": "thermal temp = C; scaling_cur_freq = MHz",
            "host_throttling": {
                "valid_samples": self.throttling_count,
                "nonzero_flag_samples": self.throttling_nonzero,
                "flags_or": hex(self.throttling_or) if self.throttling_count else None,
                "last": self.last_throttling,
                "unavailable_is_unknown": True,
            },
            "recent_samples": list(self.samples),
        }
