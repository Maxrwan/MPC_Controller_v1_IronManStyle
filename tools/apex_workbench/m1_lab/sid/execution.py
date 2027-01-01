"""Separate synthetic generation, training, held-out evaluation and export."""

from math import sqrt

from apex.control.m1 import profile

from . import data, estimate, maneuvers, model


def metrics(record, prediction, sigma, count=None):
    output = {}
    rows = prediction["rows"][:count]
    for channel, uncertainty in sigma.items():
        errors = [row[channel]-obs[channel] for row, obs in zip(rows, record["observed"])
                  if obs.get(channel) is not None]
        samples = len(errors)
        if samples:
            rmse = sqrt(sum(e*e for e in errors)/samples)
            output[channel] = dict(samples=samples, rmse=rmse, peak=max(map(abs, errors)), bias=sum(errors)/samples,
                                   normalized_rmse=rmse/uncertainty, unit=data.FIT_CHANNELS[channel])
    return output


def evaluate(fit, recordings, guard):
    for role, group in recordings.items():
        for record in group:
            outputs = {label: model.propagation(fit[label], record, guard, diagnostics=True)
                       for label in ("initial", "fitted")}
            shared = min(len(prediction["rows"]) for prediction in outputs.values())
            for prediction in outputs.values():
                prediction["metrics"] = metrics(record, prediction, fit["sigma"], count=shared)
            yield dict(role=role, record=record,
                       metric_coverage_s=record["time_s"][shared-1] if shared else None, **outputs)


def run(request, guard, write, notify):
    source = request["source"]
    spec = request["fit"]
    estimate.validate(spec)
    synthetic = None
    if source == "Synthetic":
        for group in ("training", "validation"):
            if not 1 <= len(request["maneuvers"][group]) <= 4:
                raise ValueError("Use 1–4 synthetic maneuvers in each group")
        notify("Generating V2 reference observations")
        recordings, synthetic, failure = maneuvers.synthesize(
            request["maneuvers"], request["truth"], request["noise"], guard
        )
        write("synthetic_diagnostic.json", synthetic)
        if failure:
            write("observations.json", recordings)
            return dict(disposition="Synthetic maneuver domain failure", failure=failure)
    elif source == "Imported":
        notify("Checking imported observation histories")
        recordings = {
            role: [data.load_csv(data.csv_text(r), r["meta"]) for r in request["recordings"][role]]
            for role in ("training", "validation")
        }
    else:
        raise ValueError("Unsupported SID observation source")
    dataset = data.bundle(recordings["training"], recordings["validation"], spec["channels"])
    write("observations.json", dataset)
    result = estimate.fit(dataset["training"], spec, guard,
                          lambda n: notify(f"Training residual evaluation {n} / {estimate.MAX_EVAL}"))
    write("fit.json", result)
    notify("Evaluating the initial and fitted models on recorded histories")
    predictions = list(evaluate(result, recordings, guard))
    postfit = None
    if synthetic is not None:
        truth = synthetic["parameters"]["vehicle"] | synthetic["parameters"]["tire"]
        postfit = {k: dict(truth=truth[k], initial=result["initial"][k], fitted=result["fitted"][k],
                           recovery_error=result["fitted"][k]-truth[k]) for k in model.PARAMETERS}
    report = dict(disposition=result["disposition"], source=source, dataset_sha256=dataset["sha256"],
                  evaluations=len(result["history"]), fit=result, predictions=predictions,
                  synthetic_recovery=postfit)
    write("report.json", report)
    return dict(disposition=report["disposition"], evaluations=report["evaluations"])


def candidate(report):
    result = report["fit"]
    _, _, configuration = model.config(result["fitted"])
    diagnostics = result["diagnostics"]
    return dict(
        schema="apex.sid.experimental_candidate/1", classification="EXPERIMENTAL CANDIDATE",
        source=report["source"], disposition=result["disposition"], configuration=configuration,
        baseline=dict(frozen_release="apex-control-m1-v1.0.1",
                      registry_sha256=configuration["baseline_sha256"], registry_asset_sha256=profile.ASSETS[profile.VEHICLE]),
        adjustable=result["selected"], fixed={k: v for k, v in result["initial"].items()
                                              if k not in result["selected"]},
        bounds=result["bounds"], residual_scales=result["sigma"],
        dataset_sha256=report["dataset_sha256"],
        maneuvers=[dict(role=p["role"], name=p["record"]["meta"]["maneuver"], sha256=p["record"]["sha256"],
                        initial_metrics=p["initial"]["metrics"], fitted_metrics=p["fitted"]["metrics"],
                        initial_failure=p["initial"]["failure"], fitted_failure=p["fitted"]["failure"],
                        metric_coverage_s=p.get("metric_coverage_s", p["record"]["time_s"][-1]))
                   for p in report["predictions"]],
        identifiability=None if diagnostics is None else
        {k: v for k, v in diagnostics.items() if k not in ("jacobian", "row_partitions")},
        uncertainty="Residual scales are engineering assumptions or declared calibration inputs. No statistical interval estimated.",
    )
