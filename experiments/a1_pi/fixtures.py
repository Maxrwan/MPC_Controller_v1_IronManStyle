"""Deterministic, solver-free extraction from the already consumed A1 evidence."""

import bisect
import hashlib
import json
import shutil
import tarfile
from pathlib import Path
from time import monotonic

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs/computation/a1_pi"
OLD = ROOT / "docs/computation/a1/campaign_20261208/results"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(destination=DOC / "fixtures"):
    start = monotonic()
    destination.mkdir(parents=True, exist_ok=True)
    if any(destination.iterdir()):
        raise FileExistsError("Never replace retained fixtures")
    manifest = json.loads((OLD / "manifest.json").read_text())
    snapshots, sources = [], {}
    for point in ("CE5", "G2G10"):
        name = point + "-A"
        archive = OLD / (name + "_evidence.tar.gz")
        assert digest(archive) == manifest["artifacts"][archive.name]["sha256"]
        sources[archive.name] = digest(archive)
        with tarfile.open(archive) as tf:
            raw = json.load(tf.extractfile(name + "/raw.json"))
            contexts, admitted = {}, {}
            for line in tf.extractfile(name + "/execution.jsonl"):
                row = json.loads(line)
                payload = row["payload"]
                if row["kind"] == "release_context":
                    contexts[payload["context"]["plan_id"]] = payload
                elif row["kind"] == "optimizer_output":
                    admitted[payload["plan_id"]] = payload["admitted_states_controls_slacks"]
        times = [x["time"] for x in raw["states"]]
        packets = {p["plan_id"]: p for p in raw["packets"]}
        handoffs = {h["plan_id"]: h for h in raw["handoffs"] if h["accepted"]}
        first_lap_end = raw["lap_times"][0]
        eligible = []
        for pid, record in contexts.items():
            c = record["context"]
            if pid - 1 not in contexts or pid not in handoffs:
                continue
            t = c["prefix"]["release_time"]
            if t >= first_lap_end:
                continue
            state = raw["states"][min(bisect.bisect_left(times, t), len(times) - 1)]
            packet = c["packet"]
            curvature = packet["curvatures"]
            row = dict(
                pid=pid,
                abs_curvature=abs(curvature[0]),
                curvature_change=max(abs(b - a) for a, b in zip(curvature, curvature[1:])),
                braking=max(0.0, -state["a_cmd"]),
                utilization=max(state["front_utilization"], state["rear_utilization"]),
            )
            eligible.append(row)
        selections = [
            ("straight", min(eligible, key=lambda v: (v["abs_curvature"], v["pid"]))),
            ("corner_entry", max(eligible, key=lambda v: (v["curvature_change"], -v["pid"]))),
            ("braking", max(eligible, key=lambda v: (v["braking"], v["utilization"], -v["pid"]))),
        ]
        for label, feature in selections:
            pid = feature["pid"]
            handoff = handoffs[pid]
            snapshots.append(
                dict(
                    id=point + "_" + label,
                    point=point,
                    feature=feature,
                    release=contexts[pid],
                    preceding_release=contexts[pid - 1],
                    warm_seed=[x["values"] for x in admitted[pid - 1]],
                    clip_solution=contexts[pid]["context"]["packet"],
                    gain_solution=packets[pid],
                    clip_actual_state=handoff["physical_state"],
                    clip_time=handoff["time"],
                    source_plan_id=pid,
                    source_case=name,
                )
            )
        del raw, contexts, admitted
    support = OLD / "execution_support.tar.gz"
    assert digest(support) == manifest["artifacts"][support.name]["sha256"]
    with tarfile.open(support) as tf:
        member = next(m for m in tf.getmembers() if Path(m.name).name == "retained_cache.json")
        with (
            tf.extractfile(member) as source,
            (destination / "reference_final.json").open("xb") as out,
        ):
            shutil.copyfileobj(source, out)
    payload = dict(
        schema="apex.a1-pi.snapshots/1",
        source_revision="27fb682c3b7bfb98a6e8d376e3d275f39bc916d8",
        result_revision="04c8fb60ea94af939bf98391f3099854a3f512b5",
        source_archives=sources,
        selection=(
            "First-lap A: smallest |curvature|, largest curvature change, greatest "
            "braking; no B/C outcome filtering."
        ),
        clipping_fixture=(
            "Earlier accepted solution and recorded later handoff state; "
            "mechanical post-solve timing only, not C behavioral evidence."
        ),
        reference_cache_sha256=digest(destination / "reference_final.json"),
        snapshots=snapshots,
        extraction_wall_s=monotonic() - start,
        numerical_operations="none: JSON, archive and retained scalar selection only",
    )
    (destination / "snapshots.json").write_text(json.dumps(payload, indent=2) + "\n")
    (destination / "manifest.json").write_text(
        json.dumps(
            {p.name: dict(bytes=p.stat().st_size, sha256=digest(p)) for p in destination.iterdir()},
            indent=2,
        )
        + "\n"
    )
    return dict(count=len(snapshots), elapsed_s=payload["extraction_wall_s"])


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
