# Standalone Levine track and offline reference

**OFFLINE ONLY — NOT APPROVED FOR DRIVING.** Export prepared 21 November 2026.
No ROS, Docker, vehicle command, controller, MPC solve or optimization was started.
Only the constant-1mps derivative is included; no racing-line data was regenerated.

## Layout

- `track/`: existing exported installed `apex_track` track.yaml, raw centerline.csv and boundaries.csv.
- `reference/`: unchanged constant-1mps CSV, metadata and adapter manifest.
- `python/apex_track/`: existing geometry runtime and boundary reader.
- `python/planning_adapter/`: existing reference/track adapter and its initializer dependency derive.py.
- `python/t5_reference/`: unchanged producer loader plus initializer/export/mapping dependencies.
- `map/`: original simulator Levine PNG/YAML for visualization.
- `evidence/`: preserved clearance audit JSON, region CSV and plot.
- `LEVINE_REFERENCE_HANDOFF.md`: verbatim historical handoff. Its original repository paths and links are provenance, not available export paths. Use this README's paths to load data. Its referenced Planning clearance findings are included under evidence/; other original-project links are not bundled.
- `COPY_MANIFEST.json`: every copied file mapped to original path and SHA-256, plus authoritative inventory hashes where present.
- `IMPORT_AUDIT.json`: static import closure and external/optional dependency classification.
- `CHECKSUMS.sha256`: all package files except itself. It is byte-integrity evidence, not an authenticity signature.
- `requirements.txt`: minimal external package pins from the previously verified MPC sidecar.

## Exact offline loading instructions

Use a separate Python 3.12 environment (the prior MPC environment was 3.12.16).
NumPy 2.5.3 and PyYAML 6.0.3 are external dependencies, not bundled wheels.
No SciPy, CasADi, IPOPT, ROS, native MPC or full APEX checkout is needed for this load path.
If those dependencies already exist in the recipient environment, skip installation.
These are recipient instructions; they were not executed during export:

```sh
cd /path/to/LEVINE_DATA_EXPORT
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/python" python - <<'LOAD'
from pathlib import Path
from planning_adapter import ApexTrackAdapter, MPCReferenceAdapter

root = Path.cwd()  # run from the exported package root
track = ApexTrackAdapter.from_yaml(root / "track/track.yaml")
reference = MPCReferenceAdapter(root / "reference", track)
assert track.track_hash == "a44e46d238cf50c2"
assert track.boundary_hash == "4b4ba85fac93f3ba"
assert reference.manifest["version"] == "levine-constant-1mps-offline-v1"
print(track.length)
print(track.sample(1.0))
print(reference.sample(1.0))
print(reference.sample(track.length + 0.12))
LOAD
```

This calls the unchanged geometry loader on the supplied existing track definition;
it does not create a synthetic track or regenerate a racing line. Use `from_yaml`,
**not `from_installed()`**, which requires ROS/ament package discovery unavailable here.
Keep all three python packages together under the same PYTHONPATH. Package initializers
require derive.py and producer export.py even for loading. Their generation/writer
functions are included unchanged solely for import closure; do not invoke them.
No editable install/setup.py is required. Avoid an existing unrelated apex_track or
planning_adapter earlier in the import path. This package does not integrate/admit W1.

The producer loader is also available as:
`from t5_reference.loader import PlanningReference` and
`PlanningReference.from_csv(root / "reference/planning_reference.csv", track_hash=track.track_hash, boundary_hash=track.boundary_hash)`.
For the exact MPC sampling API, use MPCReferenceAdapter as shown above.

## Data contract

Reference version: `levine-constant-1mps-offline-v1`; schema `apex.planning-adapter/1`.
Track hash `a44e46d238cf50c2`; boundary hash `4b4ba85fac93f3ba`.
Installed period: 62.77379646790066 m. Reference: 1,255 endpoint-excluded samples.
Reference CSV SHA-256: `66ba1606ae965866f2f0a95fa58fde98de38187b572875d20bf790952da7a63f`.
Manifest SHA-256: `036c5d38920d2e85280ea5839b132fa03f289d237fb1e97b970e04cb2865d8e7`.
The raw centerline x,y points are input to the existing geometry loader; they are not
necessarily the same row grid as the reference/boundaries.

CSV columns: s_track_m [m], e_y_ref_m [m], e_psi_ref_rad [rad],
kappa_ref_1pm [1/m], v_ref_mps [m/s]. All use SI/map coordinates.
Progress is centerline arc length; lateral error is left-positive and heading/yaw
CCW-positive; e_psi is vehicle/racing heading minus centerline tangent.
Racing-line curvature is distinct from centerline curvature. World reference points
are C(s)+e_y*n_left(s), heading=wrap(theta_center+e_psi).
Sampling wraps periodically over multiple laps, uses unchanged linear interpolation
with unwrapped relative heading, and returns e_y_ref_m,e_psi_ref_rad,kappa_ref_1pm,
v_ref_mps,a_ref_mps2. a_ref_mps2=0 is the native omitted Fx/m input-reference target,
not a measured acceleration or computed dv/dt. Constant 1mps is an offline target,
not a hard speed cap or a vehicle command.

Boundaries columns: s,w_left,w_right [m],left_virtual,right_virtual [0/1].
Corridor: -w_right <= e_y <= w_left. The adapter's width methods preserve
Frenet d_min=0.1 clipping on the inside of turns and virtual closures, with no
vehicle margin subtracted. raw_widths(s) requests physical-map raw normal widths.
Map YAML uses resolution 0.05 m/pixel, origin [-51.224998,-51.224998,0],
image levine.png; keep PNG and YAML together. Map pixels are not metric XY axes.

## Safety and scope limits

Manifest/metadata explicitly retain offline_only=true, driving_approved=false and
producer_validated_release=false. The original higher-speed reference is not included
and was not silently substituted. Full-car clearance remains unresolved: R1 violates
strict 0.25m Frenet center clearance; R2/R3 body-corner buffer minima are about
0.095097/0.094315m versus intended 0.10m. Inspect evidence/audit.json and the plot.
They do not establish swept-body/tracking-error safety. Simulator footprint was
0.58x0.31m, spawn about 0.669m from the line; dynamic model vx minimum 0.5m/s and
existing independent command cap 0.30m/s remain unresolved. None is waived here.

## Completeness and provenance

Local import closure is established by static AST inspection for the documented
from_yaml + MPCReferenceAdapter loading path. NumPy/PyYAML must be supplied externally;
optional ament_index_python is needed only for from_installed, not this path.
Copied files and ZIP members are SHA-256 checked against source bytes. Actual loading
in a fresh recipient environment was NOT executed; runtime/environment compatibility
remains unverified by this export. Earlier full-project loader/preview/solver evidence
does not substitute for recipient-side validation and supplies no W1 admission.
The copied source has not been rewritten, including its existing writer helpers.

The requested unversioned authoritative inventory paths were absent. The actual
preserved inventory used is docs/simulation_control_handoff/20261121_review_v1/
{LEVINE_REFERENCE_HANDOFF.md,EVIDENCE_INDEX.md,evidence_manifest.json}.
Exact source paths/hashes are recorded in COPY_MANIFEST.json. Hand this entire folder
or its ZIP to the MPC leader; the package has no dependency on those original paths.
