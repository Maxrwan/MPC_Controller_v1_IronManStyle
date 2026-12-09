"""Stdlib-only export/audit of retained observations. Never optimize/evolve a plant."""

import hashlib
import json
import math
import shutil
import struct
import subprocess
import tarfile
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[3]
DOC = Path(__file__).resolve().parent
OUT = ROOT / "results/computational_a1_ext"
SCREEN = OUT / "screen_20261210"
EXECUTION = "625009831a9abd1f4dbfdc19507eda7ee4802070"
ANALYSIS = "e26dbc3cc000d7047be27134b70d1dae78684e70"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def values(wire):
    raw = bytes.fromhex(wire["float64_le_hex"])
    return list(struct.unpack("<" + "d" * (len(raw) // 8), raw))


def rms(values):
    return math.sqrt(sum(v * v for v in values) / len(values)) if values else None


def audit():
    a = json.loads((SCREEN / "analysis.json").read_text())
    counts = dict(cases=0, backend=0, admitted=0, handoffs=0)
    maxima = dict(
        raw_constraint_violation=0.0, raw_variable_violation=0.0, slack=0.0, decomposition=0.0
    )
    initial = {}
    tables = {}
    clip = []
    for name, row in a["cases"].items():
        folder = SCREEN / name
        records = [
            json.loads(line) for line in (folder / "execution.jsonl").read_text().splitlines()
        ]
        assert [r["sequence"] for r in records] == list(range(len(records)))
        assert json.loads((folder / "evidence_reconciliation.json").read_text())["passed"]
        assert row["disposition"]["pass_gate"] and row["diagnostic_coverage_complete"]
        assert row["disposition"]["native_threads"] == 1
        raw = json.loads((folder / "raw.json").read_text())
        counts["cases"] += 1
        counts["handoffs"] += len(raw["handoffs"])
        assert raw["end_time"] == 0.65 and raw["pending_at_end"] and len(raw["plans"]) == 7
        assert all(h["accepted"] for h in raw["handoffs"]) and len(raw["handoffs"]) == 5
        assert not raw["misses"] and not raw["codriver_misses"] and not raw["fallbacks"]
        segment = name.rsplit("-", 1)[0]
        initial.setdefault(segment, raw["initial_state"])
        assert initial[segment] == raw["initial_state"]
        back = {
            r["payload"]["plan_id"]: r["payload"]["record"]
            for r in records
            if r["kind"] == "original_backend"
        }
        admissions = {
            r["payload"]["plan_id"]: r["payload"]
            for r in records
            if r["kind"] == "optimizer_output"
        }
        assert len(back) == len(admissions) == 7
        costs = {
            r["payload"]["cost"]["plan_id"]: r["payload"]["cost"]
            for r in records
            if r["kind"] == "preparation_cost"
        }
        for pid, b in back.items():
            counts["backend"] += 1
            answer = b["answer"]
            request = b["request"]
            ad = admissions[pid]
            z = values(answer["x"])
            g = values(answer["g"])
            lower, upper = values(request["lbg"]), values(request["ubg"])
            assert len(z) == 88 and len(g) == len(lower) == len(upper) == 386
            error = max([0.0] + [max(lo - v, v - hi) for v, lo, hi in zip(g, lower, upper)])
            bx = max(
                [0.0]
                + [
                    max(lo - v, v - hi)
                    for v, lo, hi in zip(z, values(request["lbx"]), values(request["ubx"]))
                ]
            )
            assert error <= 1e-6 and bx <= 1e-8
            maxima["raw_constraint_violation"] = max(maxima["raw_constraint_violation"], error)
            maxima["raw_variable_violation"] = max(maxima["raw_variable_violation"], bx)
            d = ad["diagnostics"]
            admission = d["optimizer_output_admission"]
            assert d["success"] and admission["accepted"] and admission["raw_feasibility"]["passed"]
            assert (
                admission["restored_feasibility"]["passed"]
                and admission["downstream_domain_passed"]
            )
            original = bytes.fromhex(answer["x"]["float64_le_hex"])
            assert original.hex() == admission["original_float64_le_hex"]
            restored = bytes.fromhex(ad["admitted_decision"]["float64_le_hex"])
            assert len(original) == len(restored) == 88 * 8
            assert original[:32] == restored[:32] and original[40:] == restored[40:]
            params = values(request["p"])
            event = costs[pid]["event"]
            assert params[:6] == event["predicted_state"]
            assert params[6:8] == event["predicted_previous_control"]
            if name[-1] in "CEFG":
                assert params[:6] == event["source_state"]
            assert len(params) == (210 if name[-1] in "EFG" else 123)
            assert 0 <= d["max_slack"] <= 1e-6
            maxima["slack"] = max(maxima["slack"], d["max_slack"])
            counts["admitted"] += 1
        for h in row["handoff_diagnostics"]:
            for i in range(2):
                residual = (
                    h["desired_command_jump"][i]
                    - h["nominal_input_jump"][i]
                    - h["state_reference_effect"][i]
                    - h["gain_effect"][i]
                )
                maxima["decomposition"] = max(maxima["decomposition"], abs(residual))
            assert maxima["decomposition"] <= 1e-12
        diagnostics = row["handoff_diagnostics"]
        timing = row["timing"]
        channels = {
            key: [rms([d[key][i] for d in diagnostics]) for i in range(n)]
            for key, n in [
                ("nominal_state_jump", 6),
                ("nominal_input_jump", 2),
                ("feedback_change", 2),
                ("state_reference_effect", 2),
                ("gain_effect", 2),
                ("desired_command_jump", 2),
            ]
        }
        channels["applied_command_jump"] = [
            rms([d["delta"][i] for d in row["applied_jumps"]]) for i in range(2)
        ]
        clip.extend(row["clipping"])
        tables[name] = dict(
            metrics=row["metrics"],
            timing=timing,
            channel_jump_rms=channels,
            handoff_count=len(diagnostics),
            preparation_count=len(costs),
            physical_samples=len(raw["states"]),
            tracking_last_sample_time=raw["states"][-1]["time"],
            coverage=dict(
                handoff_diagnostics=len(diagnostics),
                native_applications=len(row["applied_jumps"]),
                censored_jumps=0,
                final_pending_plan=6,
                reason="No handoff after termination; excluded, not extrapolated",
            ),
        )
    result = dict(
        scope=(
            "WORK retained-evidence consistency audit, not independent review "
            "or formal Verification"
        ),
        source_execution=EXECUTION,
        source_analysis=ANALYSIS,
        counts=counts,
        maxima=maxima,
        common_initial_states=initial,
        tables=tables,
        selection=a["initial_scores"],
        configurations=a["pi_configurations"],
        heldout="Not triggered: no20% continuity benefit",
        source_scope="No solver calls or plant evolution in this audit",
    )
    write(DOC / "retained_audit.json", result)
    return result


def manifest(a):
    write(
        DOC / "pi_manifest.json",
        dict(
            schema="apex.a1-ext.pi/1",
            status="PREPARED_NOT_AUTHORIZED",
            accepted_parent="ddba668076656de56d70a39b80121091a47697ab",
            implementation_revision=ANALYSIS,
            local_screen_revision=EXECUTION,
            configurations=a["configurations"],
            continuity_variant=None,
            selection=(
                "None met the prospective20% benefit threshold; F pooled nominal-input "
                "improvement2.0757%. No retuning or heldout."
            ),
            source_manifest_sha256=digest(DOC / "source_manifest.json"),
            fixture_manifest_sha256=digest(ROOT / "docs/computation/a1_pi/fixtures/manifest.json"),
            reference_final_sha256=digest(
                ROOT / "docs/computation/a1_pi/fixtures/reference_final.json"
            ),
            names=dict(
                A="Original predictor",
                B="Existing error-corrected A1 C",
                C="Prediction-free progress clipping",
                previous_A1_B="Nominal-only future-state sampling; not duplicated as D",
            ),
            modes=["preparation", "solve", "complete", "all"],
            selected_counts=dict(
                preparation_repetitions=100,
                preparation_warmups=3,
                solver_repetitions=3,
                complete_repetitions=3,
                maximum_solver_calls_default_all=108,
            ),
            solver_comparison=dict(
                formulations=["V1", "V2"],
                point="G2G10",
                scenarios=["straight", "corner_entry", "braking"],
                same_reference=True,
                same_objective_settings=True,
                own_formulation_warm_seeds=True,
            ),
            complete=(
                "Actual joint required preparation+solver+admission+full-gain calls, plus "
                "separate tracker/clip costs. Context-indexed compute-only traces; "
                "no synthetic quantile sums."
            ),
            previous_nominal_only_prep=(
                "Omitted to keep the consolidated matrix minimal; "
                "accepted implementation/results remain retained."
            ),
            proposed_future_resource_limits=dict(
                wall_s=900,
                output_bytes=256 * 2**20,
                minimum_free_bytes=2**30,
                dispatch_free_bytes=8 * 2**30,
            ),
            permission=(
                "Requires separate exact-source/manifest/mode/resource-bound Primary "
                "Pi authorization. No Pi execution in this WORK."
            ),
        ),
    )


def package():
    start = monotonic()
    for name, target in [
        ("a1_ext_tests_20261210.log", "software01/pytest.log"),
        ("a1_ext_tests_20261210.py", "software01/bootstrap.py"),
        ("a1_ext_screen_20261210.log", "screen_parent.log"),
    ]:
        destination = OUT / target
        if not destination.exists():
            shutil.copyfile(Path("/private/tmp") / name, destination)
    sources = OUT / "source_manifests"
    sources.mkdir(exist_ok=True)
    for rev in (EXECUTION, ANALYSIS):
        path = sources / (rev + ".json")
        data = subprocess.check_output(
            ["git", "show", rev + ":docs/computation/a1_ext/source_manifest.json"], cwd=ROOT
        )
        if not path.exists():
            path.write_bytes(data)
        assert path.read_bytes() == data
    a = audit()
    manifest(a)
    # The final receipt records both tested snapshots; the initial screen remains
    # bound to its original source. Only retained analysis and a future Pi gate changed.
    paths = [p for p in sorted(OUT.rglob("*")) if p.is_file()]
    inventory = {
        str(p.relative_to(OUT)): dict(sha256=digest(p), bytes=p.stat().st_size) for p in paths
    }
    evidence = DOC / "evidence"
    evidence.mkdir(exist_ok=True)
    archive = evidence / "retained_work.tar.gz"
    if archive.exists():
        raise FileExistsError("Never overwrite an evidence archive")
    with tarfile.open(archive, "w:gz") as stream:
        for path in paths:
            stream.add(
                path,
                arcname=str(Path("computational_a1_ext") / path.relative_to(OUT)),
                recursive=False,
            )
    with tarfile.open(archive) as stream:
        for name, identity in inventory.items():
            data = stream.extractfile("computational_a1_ext/" + name).read()
            assert (
                len(data) == identity["bytes"]
                and hashlib.sha256(data).hexdigest() == identity["sha256"]
            )
    write(
        evidence / "manifest.json",
        dict(
            schema="apex.a1-ext.evidence/1",
            source_execution=EXECUTION,
            source_analysis=ANALYSIS,
            archive=dict(file=archive.name, sha256=digest(archive), bytes=archive.stat().st_size),
            files=inventory,
            build_script_sha256=digest(Path(__file__)),
            audit_sha256=digest(DOC / "retained_audit.json"),
            wall_s=monotonic() - start,
            scope="Retained successful, failed, partial and censored observations; no rerun",
        ),
    )
    print(
        json.dumps(
            dict(
                counts=a["counts"],
                maxima=a["maxima"],
                archive_bytes=archive.stat().st_size,
                wall_s=monotonic() - start,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    package()
