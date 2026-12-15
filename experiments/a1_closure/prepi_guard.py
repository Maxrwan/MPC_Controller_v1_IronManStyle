"""Bounded process-tree supervision and read-only hardware protection."""

import json
import os
import re
import shutil
import signal
import subprocess
import time
from pathlib import Path

import psutil

from experiments.a1_ext.authority import write

GiB = 2**30
DISK_FLOOR = MEMORY_FLOOR = GiB
POLL_S = 0.25
SAMPLE_S = 5
THROTTLE_S = 15
PI_TEMPERATURE_LIMIT_C = 80


def mac_health():
    state = subprocess.check_output(
        [
            "/usr/bin/osascript",
            "-l",
            "JavaScript",
            "-e",
            'ObjC.import("Foundation"); $.NSProcessInfo.processInfo.thermalState',
        ],
        timeout=3,
        text=True,
    ).strip()
    power = subprocess.check_output(["/usr/bin/pmset", "-g", "batt"], timeout=3, text=True)
    if state not in ("0", "1", "2", "3") or not power.startswith("Now drawing from "):
        raise ValueError("unrecognized macOS thermal or power report")
    caps = subprocess.run(
        ["/usr/bin/pmset", "-g", "therm"], timeout=3, text=True, capture_output=True, check=False
    )
    limits = re.findall(
        r"(?:CPU_Speed_Limit|Scheduler_Limit|CPU_Scheduler_Limit)\s*=\s*(\d+)", caps.stdout
    )
    return {
        "thermal_state": int(state),
        "ac": power.splitlines()[0] == "Now drawing from 'AC Power'",
        "battery_percent": int(pct[1]) if (pct := re.search(r"(\d+)%;", power)) else None,
        "cpu_limit_percent": min(map(int, limits), default=None),
    }


def pi_health():
    def read(argument):
        return subprocess.check_output(["vcgencmd", argument], timeout=3, text=True).strip()

    flags = re.fullmatch(r"throttled=(0x[0-9a-fA-F]+)", read("get_throttled"))
    temperature = re.fullmatch(r"temp=(-?\d+(?:\.\d+)?)'C", read("measure_temp"))
    if not flags or not temperature:
        raise ValueError("unrecognized Raspberry Pi thermal or power report")
    frequencies = {
        path.parent.parent.name: int(path.read_text())
        for path in Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_cur_freq")
    }
    return {
        "throttled_flags": int(flags[1], 16),
        "temperature_c": float(temperature[1]),
        "core_frequency_khz": frequencies,
    }


class Health:
    def __init__(self, platform):
        self.platform = platform
        self.throttled_since = None
        self.historical = None

    def stop(self, sample, now):
        if self.platform == "darwin":
            if not sample["ac"]:
                return "ac_power_lost"
            if sample["thermal_state"] >= 2:
                return "macos_serious_thermal_pressure"
            ceiling = sample["cpu_limit_percent"]
            throttled = ceiling is not None and ceiling < 100
        else:
            flags = sample["throttled_flags"]
            historical = flags & 0xF0000
            if self.historical is None:
                self.historical = historical
            if flags & 1 or (historical & 0x10000 and not self.historical & 0x10000):
                return "pi_undervoltage"
            if sample["temperature_c"] >= PI_TEMPERATURE_LIMIT_C:
                return "pi_temperature_limit"
            throttled = bool(flags & 0xE)
        if not throttled:
            self.throttled_since = None
        elif self.throttled_since is None:
            self.throttled_since = now
        elif now - self.throttled_since >= THROTTLE_S:
            return "sustained_hardware_throttling"
        return None


def process_tree(child):
    try:
        parent = psutil.Process(child.pid)
        processes = [parent, *parent.children(recursive=True)]
    except psutil.NoSuchProcess:
        if child.poll() is not None:
            return 0, {}
        raise
    rss, used = 0, {}
    for p in processes:
        try:
            cpu = p.cpu_times()
            rss += p.memory_info().rss
            used[str(p.pid)] = round(cpu.user + cpu.system, 3)
        except psutil.NoSuchProcess:
            continue
    if not used and child.poll() is None:
        raise RuntimeError("running worker absent from process sampling")
    return rss, used


def tree_bytes(path):
    total = 0
    for item in path.rglob("*"):
        try:
            if item.is_file():
                total += item.stat().st_size
        except FileNotFoundError:
            # Compiler intermediates can be renamed between enumeration and stat.
            continue
    return total


def supervise(
    command,
    folder,
    *,
    env,
    cwd,
    wall,
    platform,
    output_cap=GiB,
    compiler_clock=None,
    compiler_limit=5400,
    output_root=None,
    on_sample=None,
    initial_pi_flags=None,
):
    """Monitor a private process group, with verified logs kept after any terminal exit."""
    folder = Path(folder)
    probe = mac_health if platform == "darwin" else pi_health
    health = Health(platform)
    health.historical = None if initial_pi_flags is None else initial_pi_flags & 0xF0000
    output_root = folder if output_root is None else output_root
    start = now = time.monotonic()
    result = {"reason": "worker_exit", "returncode": None}
    child = None
    with (
        (folder / "worker.log").open("xb") as log,
        (folder / "supervisor.jsonl").open("x") as samples,
    ):
        try:
            first = probe()
            result["reason"] = health.stop(first, now) or "worker_exit"
            if result["reason"] == "worker_exit":
                child = subprocess.Popen(
                    command,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                    env=env,
                    cwd=cwd,
                )
                write(
                    folder / "process_group.json",
                    {
                        "pid": child.pid,
                        "create_time": psutil.Process(child.pid).create_time(),
                    },
                )
            next_sample = start
            while child is not None and child.poll() is None:
                begun = None
                now = time.monotonic()
                if now - start >= wall:
                    result["reason"] = "worker_watchdog"
                    break
                if compiler_clock and compiler_clock.is_file():
                    begun = float(compiler_clock.read_text())
                    if not start <= begun <= now:
                        raise ValueError("invalid compiler watchdog clock")
                    link_receipt = compiler_clock.parent / "link.receipt.json"
                    if not link_receipt.is_file() and now - begun >= compiler_limit:
                        result["reason"] = "compiler_watchdog"
                        break
                memory, disk = psutil.virtual_memory(), shutil.disk_usage(folder).free
                rss, cpu = process_tree(child)
                if memory.available < MEMORY_FLOOR or rss > memory.total // 2:
                    result["reason"] = "memory_floor"
                    break
                if disk < DISK_FLOOR:
                    result["reason"] = "disk_floor"
                    break
                if now >= next_sample:
                    sample = probe()
                    record = {
                        "wall_s": now - start,
                        "used_cpu_s_by_pid": cpu,
                        "tree_rss_bytes": rss,
                        "available_memory_bytes": memory.available,
                        "free_bytes": disk,
                        **sample,
                    }
                    if begun is not None:
                        record["compiler_elapsed_s"] = now - begun
                    samples.write(json.dumps(record) + "\n")
                    samples.flush()
                    reason = health.stop(sample, now)
                    if reason:
                        result["reason"] = reason
                        break
                    if tree_bytes(output_root) > output_cap:
                        result["reason"] = "output_cap"
                        break
                    if on_sample is not None:
                        on_sample(record)
                    next_sample = now + SAMPLE_S
                time.sleep(POLL_S)
            if result["reason"] == "worker_exit" and tree_bytes(output_root) > output_cap:
                result["reason"] = "output_cap"
        except (
            OSError,
            ValueError,
            RuntimeError,
            psutil.Error,
            subprocess.SubprocessError,
        ) as error:
            result.update(reason="monitoring_unavailable", error=repr(error))
        finally:
            if child is not None:
                if result["reason"] != "worker_exit" or child.poll() is None:
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                        child.wait(timeout=2)
                    except (ProcessLookupError, subprocess.TimeoutExpired):
                        pass
                    finally:
                        try:
                            os.killpg(child.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                result["returncode"] = child.wait()
            result["wall_s"] = time.monotonic() - start
            result["worker_limit_s"] = wall
            write(folder / "supervisor.json", result)
    return result
