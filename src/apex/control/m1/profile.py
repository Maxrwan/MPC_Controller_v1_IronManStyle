"""The immutable synthetic ASAP Preview profile, apex.control.m1/1."""

PROFILE = "apex.control.m1/1"
PI_EXECUTABLE = "e5f44b3005e4393d0b85fed90a2419d029b06c28"
PI_MANIFEST = "9cf87e44e296409f9138ecbaea2d95ec2a0f8a1cc069e02bdea15f47b8fc5d61"
PI_SEAL = "8a1adc04c3f75d43b22284e4962c59eab0a0366f0bbe8c9433846507d6ef3c76"
GRAPH = "da68e0214944dbe6e6df857a3db26b91617c06d0f21963899b57239459a8c0d8"
INSTALLATION_SOURCE = {
    "frozen_manifest_sha256": "060bb464863046e1db830ce8d665caa3b8a06c13dc88a10481ef97d7024550cc",
    "accepted_ext_manifest_sha256": (
        "7c9e12ea7fec9d04ef56bba14a5d6595878b9be177ab71a5ff234e2ba416ed68"
    ),
    "artifact_controller_sha256": (
        "063968a9250f5eb2e27d3f9defdf16a412dcdd1e0f1687e9af97ec1ecfb0859c"
    ),
    "compiler_wrapper_sha256": "7a47b32c59b9e90b3391deef53c1f911a533a060dc864be3cd663a2e5b6d25d5",
}
VEHICLE = "configs/vehicles/physics_refinement_v2.json"
SHARED_VEHICLE = "configs/vehicles/apex_shared_synthetic_v1.json"
SHARED_HASH = "40a75496b1f112cca0c5ef07575c0eb680e47d552edcdc581c9dc81e9996793a"
REFERENCE = "configs/planning/task007b/gamma_2p000"
TRACK_HASH = "5f4d1734d7fec7de56d346e8f90bf272a3de9c05ac42f76cd49004e7f9183e55"
REFERENCE_HASH = "6206e18ce3cb105d58d0923564336e28c00ec44aee3fd8a06ff7a37bcf84e2df"
ASSETS = {
    VEHICLE: "80781f3482b21952a4624820feeca8b9a51f9b2552adf8f551cd96440f592fb5",
    SHARED_VEHICLE: SHARED_HASH,
    f"{REFERENCE}/planning_manifest.json": (
        "5e7bccf1a300fb6737fc6b6b6e0c9aa921c110b11ffc5762a73f57f830a8660c"
    ),
    f"{REFERENCE}/planning_reference.csv": REFERENCE_HASH,
    f"{REFERENCE}/planning_validation.json": (
        "279582d2dcf37fdf4008ddc7f926109ef3d730a0e64c188d7003755d08871fa7"
    ),
    f"{REFERENCE}/speed_polynomial.json": (
        "f335e78fc6c735c952f49078077a573ee989dd2be71497e90451e34a79f2c7ea"
    ),
    f"{REFERENCE}/track_source.json": TRACK_HASH,
}

HORIZON = 8
NODE_PERIOD = 0.100
SUBSTEPS = 4
TRACKER_PERIOD = 0.010
TRACKER_NS = 10_000_000
APPLICATION_DELAY = 0.005
PREVIEW = 0.200
NOMINAL_RATE = 0.9
PHYSICAL_RATE = 1.0
MARGIN = 0.040
INITIAL_DELAY = 0.119461481500025
DELAY_WINDOW = 5
DELAY_CAP = 0.300
HANDOFF_RESERVE = 0.050
CONTINUITY = (0.5, 0.5, 1.0, 0.20, 0.75, 0.15)
MIN_SPEED, MAX_SPEED = 0.5, 6.0
SPEED_ROUNDOFF_MPS = 1e-10
LOWER, UPPER = (-0.4, -3.0), (0.4, 2.0)
