"""Repackage the pinned Levine SDK with an offline, speed-only reference derivative."""

import argparse
import hashlib
import json
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scripts.levine_velocity_profile.profile import design, validate

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SIMULATION = "a888fb5dfc9fce44c2d5ab4dc6ce0e68194d3b14"
SDK = "APEX_M1_Simulation_SDK"
PACKAGE = "APEX_Levine_Variable_Velocity_Reference"
ORIGINAL = REPO / "docs/m1_simulation_sdk/levine_exploratory" / f"{SDK}_Levine_RK8_Exploratory.zip"
ORIGINAL_HASH = "ce8face5122ea47c04f5e1ca0435c10bffe708d73aa04a6e4777a9a9c3e2c19f"
ASSETS = "_apex_sdk/assets/"
REFERENCE = ASSETS + "reference/"
CSV = "planning_reference.csv"
META = "planning_reference_meta.json"
ADAPTER = "adapter_manifest.json"
VERSION = "levine-variable-velocity-offline-v1"
MANIFEST = "composition.json"
INTEGRITY = "_apex_sdk/integrity.py"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def checksums(files):
    return "".join(f"{digest(data)}  {name}\n" for name, data in sorted(files.items())).encode()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def compare_authorities(members, simulation):
    def sim(path):
        return subprocess.check_output(
            ["git", "-C", str(simulation), "show", f"{SIMULATION}:{path}"]
        )

    def same(path, data):
        require(sim(path) == data, f"Pinned Simulation asset differs: {path}")

    for name in ("centerline.csv", "boundaries.csv", "track.yaml"):
        same(
            f"runs/path_planning_phase2/installed_export/levine/{name}",
            members[ASSETS + "levine/" + name],
        )
    same("tools/mpc_m1/experimental_gym_v1/vehicle.json", members[ASSETS + "vehicle.json"])
    shared = json.loads(sim("tools/mpc_m1/experimental_gym_v1/shared_vehicle.json"))
    shared["profile_id"] = "apex.m1-simulation-sdk/levine-rk8-exploratory-1"
    shared["nominal"]["prediction_substeps"] = 8
    require(
        shared == json.loads(members[ASSETS + "shared_vehicle.json"]),
        "Unexpected shared-vehicle differences",
    )

    parent = (
        "handover/mpc_current/payload/runs/planning_mpc_integration/phase01_planning/integration/"
    )
    constant = "references/levine/constant_1mps_v1/"
    alternate = {name: sim(constant + name) for name in (CSV, META, ADAPTER)}
    alternate_manifest = json.loads(alternate[ADAPTER])
    require(
        alternate_manifest["outputs"] == {name: digest(alternate[name]) for name in (CSV, META)}
        and json.loads(alternate[META])["csv_sha256"] == digest(alternate[CSV]),
        "Standalone Simulation reference fails its recorded checksums",
    )
    for name in (CSV, META, ADAPTER):
        same(parent + name, members[REFERENCE + name])
    return digest(alternate[CSV])


def update_reference(members, folder, reference, speed, alternate_hash):
    original_rows = members[REFERENCE + CSV].splitlines()
    require(len(original_rows) == len(speed) + 1, "Reference row count changed")
    rows = [original_rows[0]]
    for row, value in zip(original_rows[1:], speed, strict=True):
        geometry, original = row.rsplit(b",", 1)
        require(float(original) == 1.0, "The delivered parent is not the constant 1 m/s reference")
        rows.append(geometry + f",{value:.12f}".encode())
    csv = b"\n".join(rows) + b"\n"
    require(csv.splitlines()[0] == original_rows[0], "Reference schema changed")
    metadata = json.loads(members[REFERENCE + META])
    adapter = json.loads(members[REFERENCE + ADAPTER])
    provenance = metadata["provenance"]
    provenance.update(
        geometry_columns_unchanged=True,
        geometry_transformation="none relative to the delivered footprint-restored SDK reference",
        speed_transformation=VERSION,
        effective_parent_csv_sha256=digest(members[REFERENCE + CSV]),
        effective_parent_metadata_sha256=digest(members[REFERENCE + META]),
        standalone_simulation_csv_sha256=alternate_hash,
        derivative_csv_sha256=digest(csv),
        original_sdk_archive_sha256=ORIGINAL_HASH,
    )
    metadata.update(csv_sha256=digest(csv), derivative_version=VERSION)
    shared = json.loads(members[ASSETS + "shared_vehicle.json"])
    physical = shared["physical"]
    metadata["producer_assumptions"]["vehicle_config_hash"] = digest(
        members[ASSETS + "vehicle.json"]
    )
    metadata["producer_assumptions"]["vehicle_limits"]["mu"] = physical[
        "tire_road_friction_coefficient"
    ]
    metadata["offline_profile"] = {
        "method": "task007a_periodic_squared_speed_sweep",
        "planning_reserves": {
            name: shared["nominal"]["ASAP_R_reserves"][name]
            for name in ("longitudinal", "steering_rate", "utilization")
        },
    }
    meta = json_bytes(metadata)
    adapter.update(
        version=VERSION, provenance=provenance, outputs={CSV: digest(csv), META: digest(meta)}
    )
    for name, data in ((CSV, csv), (META, meta), (ADAPTER, json_bytes(adapter))):
        members[REFERENCE + name] = data
        (folder / name).write_bytes(data)
    sources_name = ASSETS + "sources.json"
    sources = json.loads(members[sources_name])
    for name in (CSV, META, ADAPTER):
        entry = sources["assets/reference/" + name]
        entry["adaptation"] = f"Offline {VERSION}; original source is the effective geometry parent"
        entry["derivation"] = "scripts/levine_velocity_profile/build.py"
    members[sources_name] = json_bytes(sources)
    return type(reference)(folder, reference.track)


def bind(members):
    manifest = json.loads(members[MANIFEST])
    for path in (REFERENCE + CSV, REFERENCE + META, REFERENCE + ADAPTER, ASSETS + "sources.json"):
        manifest["files"][path] = digest(members[path])
    manifest["wire_identity"]["reference"] = digest(members[REFERENCE + CSV])
    old_digest = digest(members[MANIFEST]).encode()
    members[MANIFEST] = json_bytes(manifest)
    require(members[INTEGRITY].count(old_digest) == 1, "Missing original manifest anchor")
    members[INTEGRITY] = members[INTEGRITY].replace(old_digest, digest(members[MANIFEST]).encode())
    for filename in ("README.md", "VERIFICATION.md"):
        members[filename] = (
            b"> See the derivative README and validation report one directory above.\n"
            b"> The notes and run evidence below apply to the original constant-speed SDK.\n\n"
            + members[filename]
        )
    del members["SHA256SUMS"]
    members["SHA256SUMS"] = checksums(members)


def plot(reference):
    s, *_, v = reference.table.T
    fig, ax = plt.subplots(figsize=(9, 3.6), layout="constrained")
    ax.plot(
        [0, reference.length], [1, 1], "--", color="#666666", label="Delivered constant reference"
    )
    ax.plot([*s, reference.length], [*v, v[0]], color="#145e8c", label="Variable reference")
    ax.set(
        xlabel="Levine centerline progress (m)", ylabel="Speed (m/s)", xlim=(0, reference.length)
    )
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=2, frameon=False)
    ax.grid(alpha=0.2)
    image = BytesIO()
    fig.savefig(image, format="png", dpi=180)
    plt.close(fig)
    return image.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "simulation", type=Path, help="Git checkout containing the pinned Simulation commit"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    require(digest(ORIGINAL.read_bytes()) == ORIGINAL_HASH, "Original SDK checksum differs")
    with ZipFile(ORIGINAL) as archive, TemporaryDirectory() as stage:
        archive.extractall(stage)
        root = Path(stage) / SDK
        members = {name.removeprefix(SDK + "/"): archive.read(name) for name in archive.namelist()}
        alternate_hash = compare_authorities(members, args.simulation)
        sys.path.insert(0, str(root))
        from _apex_sdk._vendor.planning_adapter.reference import MPCReferenceAdapter
        from _apex_sdk._vendor.planning_adapter.track import ApexTrackAdapter
        from _apex_sdk.integrity import verify_installation

        verify_installation(installed=False)
        assets = root / ASSETS
        track = ApexTrackAdapter.from_yaml(assets / "levine/track.yaml")
        reference = MPCReferenceAdapter(root / REFERENCE, track)
        shared = json.loads(members[ASSETS + "shared_vehicle.json"])
        speed = design(track, reference, shared)
        reloaded = update_reference(members, root / REFERENCE, reference, speed, alternate_hash)
        report = validate(track, reloaded, shared)
        print(json_bytes(report).decode(), end="")
        bind(members)
        output = {f"{SDK}/{name}": data for name, data in members.items()}
        output.update(
            {
                "README.md": (HERE / "README.md").read_bytes(),
                "VALIDATION.md": (HERE / "VALIDATION.md").read_bytes(),
                "offline_metrics.json": json_bytes(report),
                "velocity_vs_progress.png": plot(reloaded),
            }
        )
        output["SHA256SUMS"] = checksums(output)
        with ZipFile(args.output, "x") as result:
            for name, data in sorted(output.items()):
                info = ZipInfo(f"{PACKAGE}/{name}")
                info.external_attr = (0o100755 if name.endswith("/install.sh") else 0o100644) << 16
                result.writestr(info, data, compress_type=ZIP_DEFLATED)
    print(f"{digest(args.output.read_bytes())}  {args.output}")


if __name__ == "__main__":
    main()
