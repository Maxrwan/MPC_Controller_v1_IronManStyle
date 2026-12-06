"""Bounded W2-A progression; source/health gates, separate allocation and independent arms."""

import argparse
import contextlib
import json
import os
import subprocess
from time import perf_counter

from ..execution import ROOT, producer_hashes
from ..history import write
from ..source import bootstrap, sha
from .execution import W2Execution


def software(execution):
    from .setup import prepare

    tested_producer = producer_hashes()
    _, _, _, _, _, guard, native = prepare(execution)
    import casadi as ca
    import pytest

    from apex.models.vehicle.dynamic_bicycle import DynamicBicycle
    from apex.simulation.asynchronous import AsyncRunner

    def deny(*args, **kwargs):
        raise AssertionError("Focused software stage forbids controller/vehicle execution")

    ca.nlpsol = deny
    DynamicBicycle.step = deny
    AsyncRunner.run = deny
    attempts = execution.output / "software_attempts"
    attempts.mkdir(exist_ok=True)
    attempt = attempts / str(len(list(attempts.iterdir())) + 1)
    attempt.mkdir()
    selection = [
        "experiments/sirl/tests/test_w2a.py",
        "experiments/sirl/tests/test_velocity_signal.py",
        "experiments/sirl/tests/test_velocity_prepare.py",
        "experiments/sirl/tests/test_velocity_math.py",
        "experiments/sirl/tests/test_velocity_reference.py",
        "experiments/sirl/tests/test_contracts.py",
        "experiments/sirl/tests/test_metrics.py",
        "experiments/sirl/tests/test_offline.py",
    ]
    with (
        (attempt / "pytest.log").open("x") as log,
        contextlib.redirect_stdout(log),
        contextlib.redirect_stderr(log),
    ):
        result = pytest.main(["-q", *selection, "--durations=8"])
    if producer_hashes() != tested_producer:
        raise RuntimeError("Experiment source changed during software checks; gate not granted")
    execution.check_w1()
    gate = dict(
        passed=result == 0,
        selection=selection,
        controller_execution="denied",
        producer_sha256=producer_hashes(),
        runtime_manifest_sha256=sha(execution.runtime / "source.json"),
        protocol_sha256=sha(execution.output / "frozen_protocol.json"),
        native_control=native,
        source=guard.audit(),
        preserved_inactive_guards=execution.inactive_guards,
    )
    write(attempt / "gate.json", gate)
    if result == 0:
        (execution.output / "stage_a.json").write_text(json.dumps(gate, indent=2) + "\n")
    print(json.dumps(dict(passed=result == 0, log=str(attempt / "pytest.log"))), flush=True)
    return result


def campaign(execution):
    import numpy as np

    from ..velocity.prepare import prepare as velocity_prepare
    from ..velocity.signal import desired_reduction, from_record
    from .acceptance import nondegradation, paired
    from .config import capability
    from .packets import seal, uniform
    from .setup import prepare

    folder, track_id, target, lateral, velocity, guard, _ = prepare(execution)
    output = execution.output
    if (output / "campaign.json").exists():
        raise ValueError("Preserve stopped/completed campaign; no automatic restart")
    summary = dict(
        status="RUNNING",
        review="4b5d057c9c791a1d617eaeeeef64c5b6311f4571",
        producer=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        protocol_sha256=sha(output / "frozen_protocol.json"),
        trials=[],
        arms={},
        comparisons={},
        scientific_velocity_efficacy="UNTESTED",
        independent_verification=False,
        workbench_integration=False,
    )
    reports = {}
    observations = {}
    retained = {}
    forecast = 0

    def trial(name, kind, packet):
        print("Dispatch", name, flush=True)
        result = execution.execute(name, kind, packet)
        reports[name] = result
        summary["trials"].append(dict(name=name, kind=kind, report=result))
        print(
            name,
            json.dumps(
                {
                    k: result.get(k)
                    for k in (
                        "eligible",
                        "reasons",
                        "failure",
                        "target_error",
                        "throughput_sim_s_per_wall_s",
                    )
                }
            ),
            flush=True,
        )
        return result

    def observe(name):
        if name not in observations:
            observations[name] = from_record(
                output / "trials" / name, target, velocity, target_folder=folder
            )
        return observations[name]

    def can_pair():
        return len(execution.ledger()) + 2 <= 14 and 3600 - execution.spent() >= 2 * forecast

    try:
        if not any(r["name"] == "static_baselines" for r in execution.preparation_costs()):
            cost = sum(
                json.loads((output / "packets" / name / "packet.json").read_text())["admission"][
                    "preparation_wall_s"
                ]
                for name in ("A", "B")
            )
            execution.charge_preparation(
                "static_baselines",
                cost,
                dict(kind="production static original and retained lateral admission"),
            )
        healthy = []
        for geometry in ("A", "B"):
            packet = output / "packets" / geometry
            report = trial(geometry + "_health", "pilot", packet)
            summary["arms"][geometry] = dict(
                health_eligible=report["eligible"],
                baseline_trials=[],
                status="HEALTH_ADMITTED" if report["eligible"] else "STOPPED_AT_HEALTH_GATE",
                reasons=report["reasons"],
            )
            if report["eligible"]:
                healthy.append(geometry)
        if not healthy:
            summary["outcome"] = "STOPPED_AT_SCENARIO_HEALTH_GATES"
            return
        forecast = max(
            160 / reports[name + "_health"]["throughput_sim_s_per_wall_s"] * 1.25
            for name in healthy
        )
        summary["projected_full_trial_wall_s"] = forecast
        if (2 * len(healthy) + 2) * forecast > 3600 - execution.spent():
            summary["outcome"] = "INSUFFICIENT_THROUGHPUT_FOR_MEANINGFUL_COMPARISONS"
            return
        baselines = {}
        for geometry in healthy:
            names = []
            for index in (1, 2):
                name = f"{geometry}_baseline_{index}"
                result = trial(name, "full", output / "packets" / geometry)
                names.append(name)
                if not result["eligible"]:
                    break
                forecast = max(forecast * 0.5, result["measurement"]["wall_s"] * 1.25 + 20)
            summary["arms"][geometry]["baseline_trials"] = names
            if len(names) != 2 or not all(reports[n]["eligible"] for n in names):
                summary["arms"][geometry]["status"] = "STOPPED_AT_FULL_BASELINE_GATE"
                continue
            laps = [observe(n) for n in names]
            try:
                desired, signal = desired_reduction(*laps, velocity)
            except ValueError as error:
                summary["arms"][geometry].update(
                    status="BASELINE_REPEATABILITY_REJECTED", reason=str(error)
                )
                continue
            mask = np.asarray(signal["baseline_trigger_mask"], dtype=bool)
            np.savez_compressed(
                output / (geometry + "_frozen_region.npz"),
                stations_m=velocity.grid,
                mask=mask,
                baseline_error_1_m=laps[0].error_m,
                baseline_error_2_m=laps[1].error_m,
                baseline_utilization_1=laps[0].utilization,
                baseline_utilization_2=laps[1].utilization,
            )
            baselines[geometry] = (names, laps, desired, signal, mask)
            summary["arms"][geometry].update(status="BASELINE_PAIR_ELIGIBLE", signal=signal)
        for arm, geometry, mode in [("C", "A", "velocity_only"), ("D", "B", "combined")]:
            result_arm = dict(
                geometry=geometry,
                mode=mode,
                status="NOT_RUN_BASELINE_GATE",
                retained_reference=str(output / "packets" / geometry / "reference"),
            )
            summary["arms"][arm] = result_arm
            if geometry not in baselines:
                continue
            names, laps, desired, signal, mask = baselines[geometry]
            if not np.any(desired):
                result_arm.update(
                    status="ELIGIBLE_NO_OP",
                    reason="No qualifying repeatable speed-demand signal",
                    velocity_weights_m2ps2=np.zeros(velocity.count).tolist(),
                )
                continue
            if not can_pair():
                result_arm["status"] = "NOT_RUN_BUDGET_FORECAST"
                continue
            start = perf_counter()
            packet = output / "packets" / arm
            lat = json.loads((output / "packets" / geometry / "packet.json").read_text())[
                "lateral_weights_m"
            ]
            try:
                reference, weights, proposal = velocity_prepare(
                    folder,
                    packet,
                    target,
                    track_id,
                    lateral,
                    lat,
                    velocity,
                    output / "packets" / geometry / "reference",
                    np.zeros(velocity.count),
                    capability(),
                    *laps,
                    mode=mode,
                )
                execution.charge_preparation(
                    arm + "_proposal",
                    perf_counter() - start,
                    dict(kind="one QP/reference proposal", mode=mode),
                )
                result_arm["proposal"] = proposal
                if proposal["status"] == "NO_SPEED_DEMAND_EVIDENCE":
                    result_arm.update(
                        status="ELIGIBLE_CONSTRAINED_NO_OP",
                        reason="Accepted QP produced no admitted coefficient change",
                        velocity_weights_m2ps2=weights.tolist(),
                    )
                    continue
                seal(
                    packet,
                    folder,
                    target,
                    reference,
                    output / "packets" / geometry / "reference",
                    lateral,
                    velocity,
                    lat,
                    weights,
                    mode,
                    "learned",
                    proposal["admission"],
                )
            except ValueError as error:
                if not any(r["name"] == arm + "_proposal" for r in execution.preparation_costs()):
                    execution.charge_preparation(
                        arm + "_proposal", perf_counter() - start, dict(rejected=str(error))
                    )
                result_arm.update(status="REFERENCE_OR_QP_REJECTED", reason=str(error))
                continue
            except Exception:
                if not any(r["name"] == arm + "_proposal" for r in execution.preparation_costs()):
                    execution.charge_preparation(
                        arm + "_proposal", perf_counter() - start, dict(kind="failed preparation")
                    )
                raise
            if not can_pair():
                result_arm["status"] = "NOT_RUN_BUDGET_AFTER_PREPARATION"
                continue
            candidates = []
            for index in (1, 2):
                name = f"{arm}_candidate_{index}"
                r = trial(name, "full", packet)
                candidates.append(name)
                decisions = [nondegradation(reports[n], r) for n in names]
                if not r["eligible"] or any(not d["eligible"] for d in decisions):
                    result_arm.update(status="REJECTED_AT_INDEPENDENT_GATE", rejections=decisions)
                    break
            result_arm["candidate_trials"] = candidates
            if result_arm["status"] == "REJECTED_AT_INDEPENDENT_GATE":
                continue
            candidate_laps = [observe(n) for n in candidates]
            decision = paired(
                laps,
                candidate_laps,
                [reports[n] for n in names],
                [reports[n] for n in candidates],
                mask,
                velocity,
            )
            result_arm.update(
                status="RETAINED_SINGLE_UPDATE"
                if decision["retain"]
                else "REJECTED_PAIRED_RESPONSE",
                decision=decision,
                velocity_weights_m2ps2=weights.tolist(),
            )
            write(
                output / "history" / f"{arm}.json",
                dict(
                    geometry=geometry,
                    parent=geometry,
                    disposition="retained" if decision["retain"] else "rejected",
                    lateral_weights_m=lat,
                    velocity_weights_m2ps2=weights,
                    commanded_reference=str(packet / "reference"),
                    decision=decision,
                ),
            )
            if decision["retain"]:
                result_arm["retained_reference"] = str(packet / "reference")
                retained[arm] = (geometry, reference, lat, candidates)
        for arm, (geometry, targeted, lat, candidates) in retained.items():
            if not can_pair():
                summary["comparisons"][arm] = dict(status="NOT_RUN_BUDGET_FORECAST")
                continue
            start = perf_counter()
            packet = output / "packets" / ("U_" + arm)
            try:
                uniform(
                    packet,
                    folder,
                    target,
                    track_id,
                    lateral,
                    velocity,
                    output / "packets" / geometry / "reference",
                    targeted,
                    lat,
                )
                execution.charge_preparation(
                    "U_" + arm + "_preparation",
                    perf_counter() - start,
                    dict(kind="nontrainable uniform comparison"),
                )
            except ValueError as error:
                execution.charge_preparation(
                    "U_" + arm + "_preparation", perf_counter() - start, dict(rejected=str(error))
                )
                summary["comparisons"][arm] = dict(
                    status="UNIFORM_ADMISSION_REJECTED", reason=str(error)
                )
                continue
            if not can_pair():
                summary["comparisons"][arm] = dict(status="NOT_RUN_BUDGET_AFTER_PREPARATION")
                continue
            controls = []
            control_decisions = []
            for index in (1, 2):
                name = f"U_{arm}_{index}"
                r = trial(name, "full", packet)
                controls.append(name)
                decisions = [nondegradation(reports[n], r) for n in baselines[geometry][0]]
                control_decisions.extend(decisions)
                if not r["eligible"] or any(not d["eligible"] for d in decisions):
                    break
            if (
                len(controls) != 2
                or not all(reports[n]["eligible"] for n in controls)
                or any(not d["eligible"] for d in control_decisions)
            ):
                summary["comparisons"][arm] = dict(
                    status="CONTROL_HEALTH_REJECTED", trials=controls, decisions=control_decisions
                )
                continue
            u = [observe(n) for n in controls]
            repeat = float(np.sqrt(np.mean((u[0].error_m - u[1].error_m) ** 2)))
            utilization_repeat = float(np.max(abs(u[0].utilization - u[1].utilization)))
            mismatch = abs(
                np.mean([reports[n]["lap_time_s"] for n in controls])
                / np.mean([reports[n]["lap_time_s"] for n in candidates])
                - 1
            )
            summary["comparisons"][arm] = dict(
                status="ELIGIBLE_CONTROL"
                if repeat <= 0.0001 and utilization_repeat <= 0.03
                else "CONTROL_REPEATABILITY_REJECTED",
                trials=controls,
                error_repeatability_m=repeat,
                utilization_maximum_pair_difference=utilization_repeat,
                actual_lap_time_mismatch_fraction=mismatch,
                matched_actual_lap_time=mismatch <= 0.01,
                targeted_superiority_claim=False,
                targeted_RMS_m=[reports[n]["target_error"]["rms"] for n in candidates],
                uniform_RMS_m=[reports[n]["target_error"]["rms"] for n in controls],
            )
        summary["outcome"] = "SEE_INDEPENDENT_ARM_DISPOSITIONS"
    except (ValueError, RuntimeError) as error:
        summary.update(outcome="STOPPED_AT_GATE", stop_reason=str(error))
    finally:
        if any(t["name"].startswith(("C_candidate_", "D_candidate_")) for t in summary["trials"]):
            summary["scientific_velocity_efficacy"] = "TESTED_SINGLE_UPDATE_SEE_ARM_DISPOSITIONS"
        summary.update(
            status="WORK_COMPLETE_PENDING_REVIEW",
            budget=dict(
                controller_trials=execution.ledger(),
                preparation_costs=execution.preparation_costs(),
                total_wall_s=execution.spent(),
                wall_limit_s=3600,
                attempts=len(execution.ledger()),
                attempt_limit=14,
            ),
            W1_ledger_unchanged=True,
        )
        execution.check_w1()
        guard.audit()
        from .report import plots

        summary["plots"] = plots(output, target, velocity)
        write(output / "campaign.json", summary)
        print(
            json.dumps(
                dict(
                    outcome=summary.get("outcome"),
                    budget_s=execution.spent(),
                    attempts=len(execution.ledger()),
                )
            ),
            flush=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("software", "campaign"), required=True)
    args = parser.parse_args()
    os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
    execution = W2Execution(ROOT / "results/sirl_w2_a")
    execution.activity()
    execution.guard, execution.native = bootstrap(execution.runtime)
    if args.stage == "software":
        return software(execution)
    campaign(execution)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
