"""Independent command line: software gate, bounded pilot, then gated lap learning."""

import argparse
import json
import os
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path

from .config import LearningConfig, Protocol
from .execution import ROOT, Execution
from .history import History, write
from .source import bootstrap


def context(execution):
    bootstrap(execution.runtime)
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    from .basis import PeriodicBasis
    from .config import TARGET

    folder = execution.runtime / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    target = PlanningReference(folder, track, track_id)
    return folder, track_id, target, PeriodicBasis(track.length, execution.learning)


def software(execution, amendment=False, offline=False):
    env = dict(os.environ, VECLIB_MAXIMUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    attempts = execution.output / "stage_a_attempts"
    attempts.mkdir(exist_ok=True)
    attempt = attempts / str(len(list(attempts.iterdir())) + 1)
    attempt.mkdir()
    with (attempt / "pytest.log").open("x") as log:
        command = [
            sys.executable,
            "-I",
            "-B",
            str(ROOT / "experiments/sirl/stage_a.py"),
            str(execution.output),
            str(attempt / "gate.json"),
        ]
        if offline:
            command.append("--amendment-w1-b")
        elif amendment:
            command.append("--amendment-w1-a")
        result = subprocess.run(
            command,
            stdout=log,
            stderr=log,
            env=env,
            cwd=ROOT,
        )
    if result.returncode:
        raise RuntimeError("Stage A failed; inspect " + str(attempt / "pytest.log"))
    (execution.output / "stage_a.json").write_text((attempt / "gate.json").read_text())
    print("Stage A passed with optimizer construction denied", flush=True)


def campaign(execution, amendment=False, offline=False):
    target_folder, track_id, target, basis = context(execution)
    import numpy as np

    from .amendment import pilot_eligibility, reuse_selected, signed_response, verify_original
    from .metrics import compare
    from .reference import build_reference

    if offline:
        from .offline import compare_scientific, reuse_baselines, verify_prior_campaigns

        compare = compare_scientific

    output, protocol = execution.output, execution.protocol
    current = np.zeros(basis.count)
    history = History(output / "history", basis.id)
    summary = dict(
        status="RUNNING",
        stage="B",
        trials=[],
        iterations=[],
        source="48adbdf64d492592d15e23c917aca71fa58aa8a5",
        basis_id=basis.id,
        learning=asdict(execution.learning),
        protocol=asdict(protocol),
        independent_frozen_validation="DEFERRED_REQUIRES_ENGINEERING_REVIEW",
        amendment="SIRL-W1-B" if offline else ("SIRL-W1-A" if amendment else None),
    )
    reused = {}
    preservation = None
    preservation_check = verify_original

    def trial(name, kind, reduction, weights, require_eligible=True):
        print("Dispatch", name, flush=True)
        result = execution.trial(name, kind, reduction, weights.tolist())
        summary["trials"].append(dict(name=name, kind=kind, reduction=reduction, report=result))
        print(
            name,
            json.dumps(
                {
                    k: result.get(k)
                    for k in ("eligible", "target_error", "reasons", "throughput_sim_s_per_wall_s")
                }
            ),
            flush=True,
        )
        if require_eligible and not result["eligible"]:
            raise ValueError("Hard trial gate: " + name + ": " + repr(result["reasons"]))
        return result

    def spatial(name):
        folder = reused.get(name, output / "trials" / name)
        return np.load(folder / "spatial.npz")

    def admit(name, weights):
        errors = []
        write(
            output / "proposals" / name / "proposed.json",
            dict(weights_m=weights, parent_reference=history.current, basis_id=basis.id),
        )
        for index, (candidate, bounds) in enumerate(
            basis.bounded_steps(current, weights - current)
        ):
            folder = output / "proposals" / name / str(index)
            try:
                _, accepted = build_reference(
                    target_folder, folder / "reference", target, track_id, basis, candidate
                )
                write(
                    folder / "admission.json",
                    dict(
                        weights_m=candidate,
                        parent_reference=history.current,
                        bounds=bounds,
                        **accepted,
                    ),
                )
                return candidate
            except ValueError as error:
                errors.append(str(error))
                write(folder / "rejection.json", dict(weights_m=candidate, reason=str(error)))
        raise ValueError("Candidate reference admission exhausted: " + repr(errors))

    try:
        if offline:
            (folder, first, repeat_folder, repeated, repeatability, preservation, reuse_record) = (
                reuse_baselines(execution, target, basis)
            )
            preservation_check = verify_prior_campaigns
            write(output / "amendment.json", {**reuse_record, "protocol": asdict(protocol)})
            selected, mismatch = 0.15, "reused_W1_B15"
            reused[mismatch], reused["B_repeat"] = folder, repeat_folder
            summary["reused_baselines"] = reuse_record
            if not first["eligible"] or not repeated["eligible"]:
                raise ValueError(
                    "Retained controlled offline baselines failed scientific admission"
                )
        elif amendment:
            folder, first, preservation, reuse_record = reuse_selected(execution, target, basis)
            write(
                output / "amendment.json",
                dict(
                    **reuse_record,
                    protocol=asdict(protocol),
                    prospective_question=(
                        "Reduce repeatable target-relative error under fixed discrepancy"
                    ),
                    superseded_for_this_record_only="1 mm RMS increase over matched baseline",
                ),
            )
            selected, mismatch = 0.15, "reused_W1_B15"
            reused[mismatch] = folder
            summary["reused_baseline"] = dict(name=mismatch, **reuse_record)
        else:
            matched = trial("B00_nominal_pilot", "pilot", 0.0, current)
            selected, mismatch = None, None
            for reduction in protocol.mismatch_levels:
                name = f"B{int(reduction * 100):02d}_stiffness_pilot"
                candidate = trial(name, "pilot", reduction, current)
                if (
                    candidate["target_error"]["rms"] >= protocol.headroom_rms_m
                    and candidate["target_error"]["rms"] - matched["target_error"]["rms"]
                    >= protocol.mismatch_increase_m
                ):
                    selected, mismatch = reduction, name
                    break
            if selected is None:
                raise ValueError("Insufficient mismatch-induced headroom within the approved range")
            first = next(v["report"] for v in summary["trials"] if v["name"] == mismatch)
        if not offline:
            repeated = trial("B_repeat", "pilot", selected, current)
        e = spatial(mismatch)["target_error_m"]
        repeatability = float(np.sqrt(np.mean((e - spatial("B_repeat")["target_error_m"]) ** 2)))
        summary.update(selected_reduction=selected, pilot_repeatability_m=repeatability)
        eligibility = pilot_eligibility(repeated, repeatability, protocol)
        summary["pilot_eligibility"] = eligibility
        if not eligibility["eligible"]:
            raise ValueError("Pilot eligibility: " + repr(eligibility["reasons"]))
        # Diagnostic restricted fit: only fully observed compact supports, no missing-data padding.
        stations = spatial(mismatch)["stations_m"]
        centers = np.arange(basis.count) * basis.h
        active = (centers - 2 * basis.h >= protocol.pilot_window_m[0]) & (
            centers + 2 * basis.h <= protocol.pilot_window_m[1]
        )
        phi = basis.evaluate(stations)[:, active]
        gram = phi.T @ phi / len(e)
        lam = basis.config.eta * np.trace(gram) / sum(active)
        direction = np.zeros(basis.count)
        direction[active] = -np.linalg.solve(gram + lam * np.eye(sum(active)), phi.T @ e / len(e))
        unscaled_direction = direction.copy()
        direction *= min(
            1,
            0.005 / max(basis.extrema(direction)["correction_m"], 1e-30),
            0.005 / max(max(abs(direction)), 1e-30),
        )
        plus = admit("direction_plus", direction)
        minus = admit("direction_minus", -plus)
        if not np.allclose(minus, -plus, rtol=0, atol=1e-15):
            raise ValueError("Signed response probes require equal and opposite admitted weights")
        np.savez_compressed(
            output / "direction_curves.npz",
            stations_m=basis.grid,
            raw_projection_weights_m=unscaled_direction,
            proposed_weights_m=direction,
            positive_weights_m=plus,
            negative_weights_m=minus,
            raw_projection_correction_m=basis.phi @ unscaled_direction,
            proposed_correction_m=basis.phi @ direction,
            admitted_positive_correction_m=basis.phi @ plus,
            admitted_negative_correction_m=basis.phi @ minus,
        )
        positive = trial("B_direction_plus", "pilot", selected, plus)
        negative = trial("B_direction_minus", "pilot", selected, minus)
        response = signed_response(repeated, positive, negative, repeatability, protocol)
        summary["directional_response"] = dict(**response, active_coefficients=int(sum(active)))
        if not response["eligible"]:
            raise ValueError("Unfavorable or unresolved signed learning-direction response")
        projected = protocol.full_duration_s / first["throughput_sim_s_per_wall_s"] * 1.5
        remaining = protocol.numerical_wall_s - sum(v["wall_s"] for v in execution.ledger())
        summary["projected_full_trial_wall_s"] = projected
        if projected > protocol.trial_wall_s or projected * 6 > remaining:
            raise ValueError("Measured throughput does not admit the minimal full-lap campaign")
        freeze = dict(
            learning=asdict(basis.config),
            protocol=asdict(protocol),
            selected_reduction=selected,
            pilot_repeatability_m=repeatability,
            basis=basis.spec,
            pilot_trials=[v["name"] for v in summary["trials"]],
        )
        write(output / "frozen_protocol.json", freeze)
        summary["stage"] = "C"
        trial("C_A_matched", "full", 0.0, current)
        baseline = trial("C_B_mismatch_1", "full", selected, current)
        baseline2 = trial("C_B_mismatch_2", "full", selected, current)
        repeatability = float(
            np.sqrt(
                np.mean(
                    (
                        spatial("C_B_mismatch_1")["target_error_m"]
                        - spatial("C_B_mismatch_2")["target_error_m"]
                    )
                    ** 2
                )
            )
        )
        if repeatability > max(protocol.measurement_floor_m, summary["pilot_repeatability_m"]):
            raise ValueError("Full-lap repeatability does not meet the frozen pilot envelope")
        history.record("baseline", current.tolist(), None, "retained", {"trial": "C_B_mismatch_2"})
        previous, previous_name, tiny_count = baseline2, "C_B_mismatch_2", 0
        for index in range(1, min(5, protocol.maximum_updates) + 1):
            if index > 3 and (
                not summary["iterations"][-1]["retain"]
                or (baseline["target_error"]["rms"] - previous["target_error"]["rms"])
                / baseline["target_error"]["rms"]
                >= protocol.improvement_fraction
            ):
                break
            delta = basis.increment(spatial(previous_name)["target_error_m"])
            if max(abs(delta)) < 1e-9:
                raise ValueError("Correction/increment exhausted")
            weights = admit(f"iteration_{index}", current + delta)
            name = f"C_learning_{index}"
            candidate = trial(name, "full", selected, weights, require_eligible=False)
            decision = compare(previous, candidate, protocol, repeatability)
            baseline_check = compare(baseline, candidate, protocol, repeatability)
            decision["reasons"] += ["baseline: " + r for r in baseline_check["reasons"]]
            decision["retain"] = not decision["reasons"]
            summary["iterations"].append(dict(trial=name, **decision))
            history.record(
                name,
                weights.tolist(),
                history.current,
                "retained" if decision["retain"] else "rejected",
                decision,
            )
            if not decision["retain"]:
                # No identical deterministic rerun or unapproved post-freeze retuning.
                raise ValueError(
                    "Rejected candidate; previous reference retained: " + repr(decision)
                )
            current, previous, previous_name = weights, candidate, name
            tiny_count = tiny_count + 1 if decision["improvement_fraction"] < 0.01 else 0
            if tiny_count >= 2:
                break
        improvement = 1 - previous["target_error"]["rms"] / baseline["target_error"]["rms"]
        summary.update(
            status="WORK_COMPLETE_PENDING_REVIEW",
            scientific_outcome=(
                "LATERAL_LEARNING_VIABLE_PENDING_REVIEW"
                if improvement >= 0.20
                and baseline["target_error"]["rms"] - previous["target_error"]["rms"]
                > max(0.0005, 3 * repeatability)
                else "VIABILITY_TARGET_NOT_MET"
            ),
            retained_trial=previous_name,
            improvement_fraction=improvement,
        )
    except (ValueError, RuntimeError) as error:
        summary.update(
            status="WORK_COMPLETE_PENDING_REVIEW",
            scientific_outcome="STOPPED_AT_GATE",
            stop_reason=str(error),
            retained_reference=history.current,
            full_lap_status="NOT_RUN" if summary["stage"] == "B" else "SEE_TRIALS",
        )
    finally:
        from .report import plots

        summary["budget"] = execution.ledger()
        if preservation is not None:
            preservation_check(preservation)
            summary["original_evidence_preservation"] = "PASS"
        summary["plots"] = plots(output, target, basis)
        write(output / "campaign.json", summary)
        print(
            json.dumps(
                {k: summary.get(k) for k in ("status", "scientific_outcome", "stop_reason")}
            ),
            flush=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--amendment-w1-a",
        action="store_true",
        help="Apply the prospective reviewed amendment; preserve the original stop",
    )
    parser.add_argument(
        "--amendment-w1-b",
        action="store_true",
        help="Separate controlled offline scientific and computational assessment",
    )
    parser.add_argument("--stage", choices=("software", "campaign"), required=True)
    parser.add_argument(
        "--config", type=Path, help="JSON LearningConfig fields; a new basis resets weights"
    )
    parser.add_argument(
        "--max-stiffness-reduction",
        type=float,
        choices=(0.05, 0.10, 0.15),
        default=0.15,
        help="Stop the bounded pilot range at this plant-only reduction",
    )
    args = parser.parse_args()
    learning = (
        LearningConfig(**json.loads(args.config.read_text())) if args.config else LearningConfig()
    )
    if args.amendment_w1_a and args.amendment_w1_b:
        raise ValueError("Select one prospective amendment")
    if args.amendment_w1_a or args.amendment_w1_b:
        if learning != LearningConfig() or args.max_stiffness_reduction != 0.15:
            raise ValueError("W1-A requires unchanged learner settings and fixed 15% discrepancy")
        protocol = Protocol(
            mismatch_levels=(0.15,),
            headroom_policy="repeatable_target_error",
            assessment_mode="controlled_offline_w1_b" if args.amendment_w1_b else "legacy",
        )
        output = args.output or ROOT / (
            "results/sirl_w1_b" if args.amendment_w1_b else "results/sirl_w1_a"
        )
        protected = [ROOT / "results/sirl_w1"]
        if args.amendment_w1_b:
            protected.append(ROOT / "results/sirl_w1_a")
        if any(output.resolve() == p.resolve() for p in protected):
            raise ValueError("The original stopped campaigns must remain unchanged")
    else:
        protocol = Protocol(
            mismatch_levels=tuple(
                v for v in (0.05, 0.10, 0.15) if v <= args.max_stiffness_reduction
            )
        )
        output = args.output or ROOT / "results/sirl_w1"
    execution = Execution(output, learning, protocol)
    if args.stage == "software":
        software(execution, args.amendment_w1_a, args.amendment_w1_b)
    else:
        if (execution.output / "campaign.json").exists():
            raise ValueError("Preserve the completed/stopped campaign; no automatic restart")
        # Control the parent's offline numerical algebra before NumPy initialization too.
        os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
        campaign(execution, args.amendment_w1_a, args.amendment_w1_b)


if __name__ == "__main__":
    main()
