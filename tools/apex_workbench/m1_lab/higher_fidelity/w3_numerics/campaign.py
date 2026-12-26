"""Reserve and run the two isolated HF-W3 startup solves once per fresh ledger."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from .screen import EVIDENCE, ROOT_EVIDENCE, digest

PAIR = (32, 40)
ATTEMPT_SECONDS = 80


def append(path, value):
    with path.open("a") as stream:
        stream.write(json.dumps(value) + "\n")


def campaign(folder):
    screen_path = ROOT_EVIDENCE / "screen.json"
    screen = json.loads(screen_path.read_text())
    if (screen["protocol_sha256"] != digest(ROOT_EVIDENCE / "PROTOCOL.md") or
        screen["retained_qualification_sha256"] != digest(EVIDENCE / "qualification.json")):
        raise ValueError("Screen provenance differs")
    for count in PAIR:
        for row in screen["shooting"][str(count)]["cases"].values():
            if not row["domain_valid"] or max(
                row["state_error"], row["state_dx_relative_error"], row["input_du_relative_error"]
            ) > 0.02:
                raise ValueError("Numerical screening prerequisite failed")
    folder.mkdir()
    module = "tools.apex_workbench.m1_lab.higher_fidelity.w3_numerics.solve"
    request = folder / "common_request.json"
    subprocess.run([sys.executable, "-m", module, str(request)], check=True, timeout=80)
    ledger = folder / "ledger.jsonl"
    append(ledger, dict(event="prospective", attempts=list(PAIR), max_seconds_per_attempt=ATTEMPT_SECONDS,
                        screen_sha256=digest(screen_path)))
    for count in PAIR:
        append(ledger, dict(event="reserved", shooting_steps=count, request_sha256=digest(request)))
        started = perf_counter()
        with (folder / f"solve_{count}.json").open("x") as output, (folder / f"solve_{count}.stderr").open("x") as errors:
            partial = folder / f"solve_{count}_optimizer_readback.json"
            process = [sys.executable, "-m", module, str(request), "--resolution", str(count),
                       "--partial", str(partial), "--ledger", str(ledger)]
            try:
                result = subprocess.run(process, stdout=output, stderr=errors, timeout=ATTEMPT_SECONDS)
                status = result.returncode
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
        append(ledger, dict(event="finished", shooting_steps=count, exit_status=status,
                            worker_wall_s=perf_counter() - started))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fresh_output", type=Path)
    campaign(parser.parse_args().fresh_output)
