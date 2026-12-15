"""Fatma's single entrypoint. Can preserve a diagnostic bundle without any scientific imports."""

import fcntl
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "observations"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pack(folder):
    files = {
        str(f.relative_to(folder)): sha(f)
        for f in sorted(folder.rglob("*"))
        if f.is_file()
        and not f.is_symlink()
        and "blocked-toolchain" not in f.parts
        and f != folder / "SHA256.json"
    }
    (folder / "SHA256.json").write_text(json.dumps(files, indent=2))
    tmp = folder.parent / "return.partial"
    with tarfile.open(tmp, "w:gz") as tar:
        for key in [*files, "SHA256.json"]:
            tar.add(folder / key, arcname=key, recursive=False)
    with tarfile.open(tmp) as tar:
        for name, expected in files.items():
            if hashlib.sha256(tar.extractfile(name).read()).hexdigest() != expected:
                raise ValueError("archive verification failed " + name)
    checksum = sha(tmp)
    archive = folder.parent / ("APEX-results-" + checksum + ".tar.gz")
    tmp.replace(archive)
    print("Return this archive (SHA-256 in filename):", archive, flush=True)
    return archive


def python():
    lock = ROOT / "docs/computation/a1_pi/requirements.lock"
    versions = dict(re.findall(r"^([A-Za-z0-9_-]+)==([^ ]+)", lock.read_text(), re.M))
    check = (
        "import importlib.metadata as m,platform,sys; sys.exit(0 if "
        "platform.python_version()=='3.12.14' and all(m.version(k)==v for k,v in "
        + repr(versions)
        + ".items()) else 1)"
    )
    venv = Path.home() / ".local/share/apex-pi5/python"
    for exe in (sys.executable, shutil.which("python3.12"), str(venv / "bin/python")):
        if (
            exe
            and Path(exe).is_file()
            and subprocess.run([exe, "-c", check], capture_output=True).returncode == 0
        ):
            return exe
    exe = shutil.which("python3.12")
    if not exe or subprocess.check_output([exe, "-V"], text=True).strip() != "Python 3.12.14":
        raise RuntimeError("Required Python 3.12.14 not found on PATH")
    print("Provisioning locked binary wheels", flush=True)
    with (OUT / "dependencies.log").open("a") as log:
        for cmd in (
            [exe, "-m", "venv", str(venv)],
            [
                str(venv / "bin/python"),
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "--require-hashes",
                "-r",
                str(lock),
            ],
            [str(venv / "bin/python"), "-c", check],
        ):
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT, timeout=600)
    return str(venv / "bin/python")


def launch():
    manifest = json.loads((ROOT / "package.json").read_text())
    for key, value in manifest["files"].items():
        if sha(ROOT / key) != value:
            raise RuntimeError("Changed package file " + key)
    if (
        platform.system() != "Linux"
        or platform.machine() != "aarch64"
        or "Raspberry Pi 5" not in Path("/proc/device-tree/model").read_text()
    ):
        raise RuntimeError("Expected Raspberry Pi 5 with 64-bit Linux")
    if not shutil.which("vcgencmd") or shutil.disk_usage(ROOT).free < 8 * 2**30:
        raise RuntimeError("Need vcgencmd and 8 GiB free")
    env = dict(
        os.environ,
        PYTHONPATH=os.pathsep.join(str(ROOT / s) for s in ("", "scripts", "src")),
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONHASHSEED="0",
    )
    for var in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "BLIS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    ):
        env[var] = "1"
    command = [python(), "-B", "-m", "experiments.a1_closure.pi_campaign"]
    if "--load-only" in sys.argv:
        command.append("--load-only")
    with (
        (OUT / "campaign.log").open("a") as log,
        subprocess.Popen(
            command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
        ) as process,
    ):
        for line in process.stdout:
            print(line, end="", flush=True)
            log.write(line)
            log.flush()
        return process.wait()


def main():
    with (ROOT / ".operator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if OUT.exists() and "--resume" not in sys.argv:
            print("Existing run preserved. Use python3 run.py --resume")
            return 2
        OUT.mkdir(exist_ok=True)
        code = 1
        try:
            print("Verifying package and Pi prerequisites", flush=True)
            code = launch()
        except BaseException as error:
            with (OUT / "launcher.log").open("a") as log:
                traceback.print_exc(file=log)
            print("Stopped:", error, flush=True)
        finally:
            print("Full coverage" if code == 0 else "Partial evidence preserved", flush=True)
            pack(OUT)
        return code


if __name__ == "__main__":
    sys.exit(main())
