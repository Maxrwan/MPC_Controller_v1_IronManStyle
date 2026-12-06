"""Immutable prior-evidence reconciliation, fixed protocol and both static baseline packets."""

import io
import json
import tarfile
from dataclasses import asdict

import numpy as np

from ..basis import PeriodicBasis
from ..config import SOURCE, TARGET, identity
from ..history import write
from ..source import sha
from ..velocity.config import VelocityBasis, VelocityConfig
from .config import ALLOCATION, REVIEW, W2Protocol
from .packets import baseline


def prior_inventory(root):
    records = []
    for name in ("sirl_w1", "sirl_w1_a", "sirl_w1_b", "sirl_w2"):
        d = root / "docs" / name
        meta = json.loads((d / "evidence.json").read_text())
        if "parts" in meta:
            data = []
            for part in meta["parts"]:
                p = d / part["file"]
                if sha(p) != part["sha256"]:
                    raise ValueError("Prior archive part changed")
                data.append(p.read_bytes())
            with tarfile.open(fileobj=io.BytesIO(b"".join(data)), mode="r:gz") as stream:
                inventory = json.load(stream.extractfile("delivery_inventory.json"))
        else:
            p = d / meta["archive"]
            if sha(p) != meta["sha256"]:
                raise ValueError("Historical archive changed")
            with tarfile.open(p, "r:gz") as stream:
                inventory = json.load(stream.extractfile("delivery_inventory.json"))
        for path, entry in inventory.items():
            p = root / "results" / name / path
            if sha(p) != entry["sha256"] or p.stat().st_size != entry["bytes"]:
                raise ValueError("Historical evidence changed: " + str(p))
        records.append(
            dict(campaign=name, indexed_files=len(inventory), archive_sha256=meta["sha256"])
        )
    return records


def context(execution):
    guard, native = execution.guard, execution.native
    from apex.planning_reference.reference import PlanningReference
    from apex.planning_reference.track import load_track

    folder = execution.runtime / TARGET
    track, _, track_id = load_track(folder / "track_source.json")
    return (
        folder,
        track_id,
        PlanningReference(folder, track, track_id),
        PeriodicBasis(track.length),
        VelocityBasis(track.length),
        guard,
        native,
    )


def prepare(execution):
    from ..execution import ROOT

    folder, track_id, target, lateral, velocity, guard, native = context(execution)
    output = execution.output
    frozen = dict(
        authority=ALLOCATION,
        review=REVIEW,
        controller_source=SOURCE,
        protocol=asdict(W2Protocol()),
        velocity_config=asdict(VelocityConfig()),
        scenario=dict(
            controller_mu=1.0, plant_mu=0.25, front_stiffness_Nprad=45, rear_stiffness_Nprad=45
        ),
        high_demand_region="baseline trigger mask frozen before candidate",
        single_update_scoring="min baseline RMS/P95 minus max candidate RMS/P95",
        stronger_targets_descriptive_only=dict(RMS=0.10, utilization=0.10, trigger_stations=0.25),
        failure_isolation=(
            "per geometry/arm except source, allocation or chronology authority failure"
        ),
        order=[
            "A_health",
            "B_health",
            "A_baseline_pair",
            "B_baseline_pair",
            "C_velocity_pair",
            "D_combined_pair",
            "U_C_pair",
            "U_D_pair",
        ],
        partial_lap_learning=False,
        maximum_velocity_updates_per_geometry=1,
        uniform_control=(
            "Separate branch from same-geometry baseline; not a learned update; "
            "original ceiling and physical restrictions, 5% predicted penalty; "
            "per-update 0.25 limit applies to learned profiles only"
        ),
        budget_accounting=(
            "controller supervisor wall plus production reference preparation; "
            "software checks excluded"
        ),
        throughput_gate=(
            "Before baselines allow 2 per healthy geometry plus one candidate pair; "
            "before candidate/control require remaining two-trial forecast; "
            "C then D priority; controls after both learning arms"
        ),
        repeatability=(
            "error RMS <=0.1 mm; candidate utilization difference <=0.03 "
            "within frozen baseline mask"
        ),
    )
    frozen = json.loads(json.dumps(frozen))
    path = output / "frozen_protocol.json"
    if path.exists():
        if json.loads(path.read_text()) != frozen:
            raise ValueError("Frozen prospective protocol cannot be reinterpreted")
    else:
        write(path, frozen)
    records = prior_inventory(ROOT)
    if not (output / "prior_evidence.json").exists():
        write(output / "prior_evidence.json", records)
    retained = ROOT / "results/sirl_w1_b/trials/C_learning_3"
    lat = json.loads((retained / "request.json").read_text())["weights_m"]
    for name, weights in [("A", np.zeros(lateral.count)), ("B", lat)]:
        packet = output / "packets" / name
        if not (packet / "packet.json").exists():
            baseline(packet, folder, target, track_id, lateral, velocity, weights)
    if identity(
        json.loads((output / "packets/B/packet.json").read_text())["commanded_sha256"]
    ) != identity(
        json.loads((retained / "reference_admission.json").read_text())["package_sha256"]
    ):
        raise ValueError("Retained W1 lateral-only reference was not preserved exactly")
    return folder, track_id, target, lateral, velocity, guard, native
