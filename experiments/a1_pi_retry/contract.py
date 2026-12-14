"""Separate source-bound contract for the one-use Pi native JIT-only retry."""

import json
import subprocess
from pathlib import Path

from experiments.a1_ext.authority import DOC, OUTPUT, ROOT, digest, git, verify

BASE = "c4976f8b94eb28d651d95522d8dc8afdb42a6097"
ORIGINAL_PI_MANIFEST = "e2846c93cfac750eca74193d77331ac39364a3267c35d5b5dcc74a783b7c7daf"
RETRY_DOC = DOC / "pi_native_retry"
MANIFEST = RETRY_DOC / "manifest.json"
FIXTURES = ("G2G10_straight", "G2G10_braking", "G2G10_corner_entry")
OUT = OUTPUT / "pi_native_jit_retry01"
COUNTS = dict(compile_attempts=1, solution_repetitions_per_fixture=3)
LIMITS = dict(
    compiler_watchdog_s=600,
    setup_wall_s=660,
    timing_wall_s=180,
    output_bytes=128 * 2**20,
    dispatch_free_bytes=8 * 2**30,
    minimum_free_bytes=2**30,
)
FLAGS = ["-O2", "-fno-fast-math", "-ffp-contract=off"]
SCOPE = dict(
    mode="jit-only",
    configurations=["C-JIT"],
    fixtures=list(FIXTURES),
    counts=COUNTS,
    resource_limits=LIMITS,
    output_identity=OUT.name,
)
SOURCE_FILES = (
    "experiments/a1_pi_retry/contract.py",
    "experiments/a1_pi_retry/launch.py",
    "experiments/a1_pi_retry/worker.py",
    "tools/a1_pi_native_jit_retry.sh",
)


class RetryFailure(RuntimeError):
    def __init__(self, check, module, phase, expected, actual, operation):
        self.details = dict(
            id=check,
            module=module,
            phase=phase,
            expected=expected,
            actual=actual,
            operation=operation,
            experiment=OUT.name,
        )
        super().__init__(json.dumps(self.details, default=str))


def check(condition, identifier, module, phase, expected, actual, operation):
    if not condition:
        raise RetryFailure(identifier, module, phase, expected, actual, operation)


def read(path):
    return json.loads(Path(path).read_bytes())


def scope_manifest():
    return dict(
        schema="apex.a1-pi-native-retry/1",
        accepted_benchmark_revision=BASE,
        accepted_pi_manifest_sha256=ORIGINAL_PI_MANIFEST,
        ext_source_manifest_sha256=digest(DOC / "source_manifest.json"),
        fixture_manifest_sha256=digest(ROOT / "docs/computation/a1_pi/fixtures/manifest.json"),
        compiler_flags=FLAGS,
        source_sha256={name: digest(ROOT / name) for name in SOURCE_FILES},
        **SCOPE,
    )


def source_contract():
    try:
        bound = verify()
        inherited = subprocess.run(
            ["git", "merge-base", "--is-ancestor", BASE, "HEAD"],
            cwd=ROOT,
            check=False,
        )
        status = git("status", "--porcelain")
        original = digest(DOC / "pi_manifest.json")
        expected = scope_manifest()
        actual = read(MANIFEST)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise RetryFailure(
            "PI-JIT-SOURCE-00",
            "source provenance",
            "preflight",
            "readable inherited source gates and retry manifest",
            repr(error),
            "verify source",
        ) from error
    check(
        inherited.returncode == 0
        and not status
        and original == ORIGINAL_PI_MANIFEST
        and bound["scientific"] == 467
        and actual == expected,
        "PI-JIT-SOURCE-01",
        "source provenance",
        "preflight",
        dict(
            clean=True,
            accepted_ancestor=BASE,
            binding_count=467,
            manifest=expected,
            accepted_pi_manifest_sha256=ORIGINAL_PI_MANIFEST,
        ),
        dict(
            git_status=status,
            ancestry_exit=inherited.returncode,
            source=bound,
            manifest=actual,
            accepted_pi_manifest_sha256=original,
        ),
        "authorize target source",
    )
    fixtures = ROOT / "docs/computation/a1_pi/fixtures"
    for name, binding in read(fixtures / "manifest.json").items():
        file = fixtures / name
        observed = dict(bytes=file.stat().st_size, sha256=digest(file))
        check(
            observed == binding,
            "PI-JIT-FIXTURE-01",
            "retained fixtures",
            "preflight",
            binding,
            dict(file=name, **observed),
            "verify benchmark input",
        )
    return bound, digest(MANIFEST)


def authorization_request(revision, manifest_sha256, *, authorized=False):
    return dict(
        schema="apex.a1-pi-native-retry.authorization/1",
        status="AUTHORIZED" if authorized else "PREPARED_NOT_AUTHORIZED",
        source_revision=revision,
        manifest_sha256=manifest_sha256,
        **SCOPE,
    )


def check_authorization(value, revision, manifest_sha256):
    expected = authorization_request(revision, manifest_sha256, authorized=True)
    check(
        value == expected,
        "PI-JIT-AUTH-01",
        "Primary approval",
        "preflight",
        expected,
        value,
        "dispatch a unique target worker",
    )
