"""Experimental WORK authority separate from every accepted access policy."""

import copy
import hashlib
import json
from pathlib import Path

from tools.apex_workbench import storage
from tools.apex_workbench.configuration import ROOT

BRIEF = "docs/workbench_frequency_study/PRIMARY_WORK.md"
BRANCH = "codex/workbench-frequency-study"
SCHEMA = "apex-frequency-selection/1"
FREQUENCIES = (10, 5, 4, 3)


def defaults():
    return {
        "schema": SCHEMA,
        "frequency_hz": 10,
        "latency_profile": "controlled",
        "pi5_trace": None,
    }


def validate(value, *, require_trace=False):
    from . import latency

    if type(value) is not dict or set(value) != set(defaults()) or value["schema"] != SCHEMA:
        raise ValueError("Use the exact versioned frequency selection fields")
    if type(value["frequency_hz"]) is not int or value["frequency_hz"] not in FREQUENCIES:
        raise ValueError("NMPC release frequency must be 10, 5, 4 or 3 Hz")
    if value["latency_profile"] not in ("controlled", "pi5"):
        raise ValueError("Only controlled and source-bound Pi5 latency replay are supported")
    trace = value["pi5_trace"]
    if value["latency_profile"] == "controlled" and trace is not None:
        raise ValueError("Controlled latency must not carry a hidden Pi trace")
    if value["latency_profile"] == "pi5" and trace is not None:
        latency.values(trace)
    if require_trace and value["latency_profile"] == "pi5" and trace is None:
        raise ValueError(
            (
                "Pi5 profile needs the original ordered complete-preparation "
                "timing replay package; findings are pending. No estimated "
                "substitute is used."
            )
        )
    return copy.deepcopy(value)


def description(selection):
    return f"{selection['frequency_hz']} Hz · " + (
        "Controlled Workbench latency"
        if selection["latency_profile"] == "controlled"
        else "Pi5 representative replay"
    )


def shared_lease():
    # Derive from the accepted checkout, never from mutable/unverified policy input.
    return expected_lease_root()


def expected_lease_root():
    from tools.apex_workbench.lap import config

    entries = config.v1.frozen.git("worktree", "list", "--porcelain").decode().split("\n\n")
    origins = []
    for entry in entries:
        lines = entry.splitlines()
        if "branch refs/heads/codex/workbench-v2-ui" in lines:
            origins += [
                Path(line.removeprefix("worktree "))
                for line in lines
                if line.startswith("worktree ")
            ]
    if len(origins) != 1:
        raise ValueError(
            "The original accepted V2 checkout is required for its shared execution lease"
        )
    return origins[0] / "results/apex_workbench_nmpc_weights"


def check_policy(policy, *, current=True):
    from tools.apex_workbench.lap import config

    source = policy["source_revision"]
    if (
        policy.get("schema") != "apex-frequency-work-access/1"
        or policy.get("stage") != "experimental-work"
        or policy.get("automatic_retry") is not False
        or policy.get("scientific_source") != config.v1.frozen.SOURCE
    ):
        raise ValueError("No source-bound experimental WORK authority")
    if policy.get("scientific_sha256") != config.v1.frozen.source_hashes():
        raise ValueError("Frozen scientific dependency identity differs")
    if (
        policy["primary_brief_sha256"]
        != hashlib.sha256(config.v1.frozen.git("show", source + ":" + BRIEF)).hexdigest()
    ):
        raise ValueError("Experimental Primary authority differs from its committed source")
    if set(policy["producer_sha256"]) != set(config.producers()):
        raise ValueError("Experimental producer inventory membership differs")
    for name, digest in policy["producer_sha256"].items():
        if hashlib.sha256(config.v1.frozen.git("show", source + ":" + name)).hexdigest() != digest:
            raise ValueError("Experimental producer differs from exact Git source: " + name)
    if current and (
        policy["producer_sha256"] != config.producers()
        or storage.sha256(ROOT / BRIEF) != policy["primary_brief_sha256"]
    ):
        raise ValueError("Experimental WORK source changed; new reviewable authority is required")
    if (
        type(policy.get("shared_lease_root")) is not str
        or not Path(policy["shared_lease_root"]).is_absolute()
    ):
        raise ValueError("Explicit absolute shared execution lease required")
    if current and Path(policy["shared_lease_root"]) != expected_lease_root():
        raise ValueError("Experimental and accepted V2 must share the original execution lease")
    return policy


def access(value, *, run_id=None):
    from tools.apex_workbench.lap import config

    validate(value["experiment"], require_trace=True)
    path = config.safe(config.OUTPUT / "access.json")
    original = path.read_bytes()
    policy = check_policy(json.loads(original))
    if path.read_bytes() != original:
        raise ValueError("Experimental authority changed during admission")
    if run_id is not None:
        request = storage.read_json(config.safe(config.RUNS / run_id / "request.json"))
        if request["run_id"] != run_id or request["effective"] != value:
            raise ValueError("Experimental worker configuration/run identity differs")
    return {**policy, "authority_sha256": hashlib.sha256(original).hexdigest()}


def retained(policy, request):
    check_policy(policy, current=False)
    original = {key: value for key, value in policy.items() if key != "authority_sha256"}
    digest = hashlib.sha256(
        (json.dumps(original, indent=2, allow_nan=False) + "\n").encode()
    ).hexdigest()
    if (
        request["provenance"]["authority_sha256"] != policy.get("authority_sha256")
        or policy["authority_sha256"] != digest
        or request["provenance"].get("access_stage") != policy["stage"]
    ):
        raise ValueError("Captured Primary authority hash differs")
    if (
        request["capture"]["producer_sha256"] != policy["producer_sha256"]
        or request["provenance"]["git_revision"] != policy["source_revision"]
        or request["execution_lock"] != str(Path(policy["shared_lease_root"]) / ".execution.lock")
    ):
        raise ValueError("Experimental captured authority/source/lease differs")
    validate(request["effective"]["experiment"], require_trace=True)


def install(shared_root):
    from tools.apex_workbench.lap import config

    if (
        not config.STUDY
        or config.v1.frozen.git("branch", "--show-current").decode().strip() != BRANCH
    ):
        raise ValueError("Install only in the isolated experimental branch")
    source = config.v1.frozen.git("rev-parse", "HEAD").decode().strip()
    lease = Path(shared_root).absolute()
    if not lease.is_dir() or lease.is_symlink():
        raise ValueError("Use the existing accepted Workbench's original lease directory")
    policy = {
        "schema": "apex-frequency-work-access/1",
        "stage": "experimental-work",
        "source_revision": source,
        "scientific_source": config.v1.frozen.SOURCE,
        "scientific_sha256": config.v1.frozen.source_hashes(),
        "producer_sha256": config.producers(),
        "primary_brief_sha256": storage.sha256(ROOT / BRIEF),
        "shared_lease_root": str(lease),
        "automatic_retry": False,
        "review_status": "WORK_COMPLETE_PENDING_REVIEW",
        "scope": (
            "Explicit user-triggered finite existing V2 profiles; experimental"
            " frequency/latency only; no sweeps, adoption, hardware or "
            "stability claim"
        ),
    }
    check_policy(policy)
    config.v1.frozen.prepare_runtime()
    config.OUTPUT.mkdir(parents=True, exist_ok=True)
    storage.write_json(config.safe(config.OUTPUT / "access.json"), policy, exclusive=True)
    return policy


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--install", required=True, help="Existing accepted Workbench shared lease directory"
    )
    print(json.dumps(install(parser.parse_args().install), indent=2))
