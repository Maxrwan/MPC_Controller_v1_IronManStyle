# Exact Levine geometry and reference handoff

**Status: VERIFIED for artifact bytes/formats and previously tested sampling API; REQUIRES APPROVAL for W1 Levine composition; BLOCKED for driving clearance.**21 November 2026.

## Source paths and installed locations

| Role | Exact project-relative path / container path |
|---|---|
| Working geometry implementation |`apex_ws/src/grad_perception/apex_track/apex_track/{track,frenet,boundary_io,boundaries}.py`|
| Working map-frame geometry |`apex_ws/src/grad_perception/apex_track/tracks/levine/{track.yaml,centerline.csv,boundaries.csv}`|
| Humble installed track |`/humble_ws/install/apex_track/share/apex_track/tracks/levine/{track.yaml,centerline.csv,boundaries.csv}`|
| Preserved installed export |`runs/path_planning_phase2/installed_export/{levine/,apex_track/}`|
| Current sidecar baked export |`/workspace/apex/runs/path_planning_phase2/installed_export/levine/`|
| Simulator map |`apex_ws/src/f1tenth_gym_ros/maps/levine.{yaml,png}`; installed under`/humble_ws/install/f1tenth_gym_ros/share/f1tenth_gym_ros/maps/`|
| Producer original |`external/path_planning/out/run_perception_levine/t5/{planning_reference.csv,planning_reference_meta.json}`|
| Producer feasibility |`external/path_planning/out/run_perception_levine/t6/feasibility_report.json`|
| Separate derivative bundles |`references/levine/{normalized_v1,constant_1mps_v1}/{planning_reference.csv,planning_reference_meta.json,adapter_manifest.json}`|
| API adapters / producer loader |`tools/planning_adapter/{track,reference}.py`; `external/path_planning/t5_reference/loader.py`|
| Previous compatibility/safety evidence |`docs/PATH_PLANNING_PHASE{1_VALIDATION,2_ADAPTER_REPORT}.md`; `docs/path_planning_phase2/`; `runs/path_planning_phase2/installed_geometry_oracle.json`|

The installed Humble files are symlinks into`/humble_ws/build/...`. Selected public map/track artifacts were read using stopped-container archive dereference, not by executing the package. **All five Humble track/map files match their local/exported counterparts; all three baked sidecar track files match the export.** See[levine_static_observations.json](levine_static_observations.json). Prior full geometry/module equivalence is recorded in`runs/mpc_docker_sidecar/installed_geometry_check/comparison.json`. This handoff did not re-fit or recompute the numerical geometry/hash algorithm.

## Identity and byte hashes

Logical identities are track`a44e46d238cf50c2`, boundary`4b4ba85fac93f3ba`, installed period**62.77379646790066m**. These16-hex model fingerprints are **not file SHA-256**. Current exact file SHA-256 values:

| Artifact | SHA-256 |
|---|---|
| Export/installed`track.yaml` |`10ea2a66012166a1e134b41f4c87b17d91bde98e589a2377ccfc618b99fe3555`|
| Export/installed`centerline.csv` |`6aa0863d872b94de2300a7e9aa7906b4c40d0e619109cecd40edc475a669f246`|
| Export/installed`boundaries.csv` |`29e75858630831e674df3310450ca3539a5ee8d86504d1314f29d63183229992`|
| Installed/local map YAML |`6c422686da9fdc28ace3613aae31520102225516c2f09aea51b6aedce383c1fe`|
| Installed/local map PNG |`f5983fdc8e1a2395f533502a582089d0c0b76835523f4d21a00982da4af2b29e`|
| Original and normalized CSV |`010b7ba2f297ca2c8043db33586a0bb0f991f29d28b4f6bb5109ee9636576f50`|
| Original metadata |`1ba6fbde404100a77452e7bade6c446d485ecbc979026307d7f88a76a03f2242`|
| Producer expected CRLF CSV |`2ae9ced02b40e91a5d34b725f527530b42c4bc41271b3edd9af6535d75d23909`|
| Normalized manifest |`feb58090b57a02a0ce47b680c2c302a76328c0787e7d1803012a0b85c38ef5e3`|
| Constant1mps CSV |`66ba1606ae965866f2f0a95fa58fde98de38187b572875d20bf790952da7a63f`|
| Constant1mps metadata |`5e9673e88469a2ce06495121631b15103746ea9f7e1ec105a42d9deee76b4a03`|
| Constant1mps manifest |`036c5d38920d2e85280ea5839b132fa03f289d237fb1e97b970e04cb2865d8e7`|
| Original producer T6 JSON |`60037a6355322d5221e62cec4c75607f32f0d8184e5eaa049e8604d3442ff260`|

All metadata/source/evidence hashes, including the normalized metadata, are in[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). Original and normalized **CSV bytes happen to be identical**: the producer metadata expected CRLF while the checkout contains LF. The new derivative is separately versioned and changes metadata/provenance/period explicitly, not necessarily CSV values. No upstream file was repaired in place. Producer period62.773796 differs from installed period by4.679006622e-7m; derivative metadata records the correction. No producer T6 approval is inherited.

## Formats, units, frames and interpolation

- `track.yaml` names`centerline.csv`, `smooth_m:0.5`, `ds:0.05` and`boundaries.csv`. Centerline CSV columns are`x,y` in map meters, source points for the existing loader; do not interpret them as the1255 resampled reference rows. Levine driving direction is+x along the bottom corridor, then counterclockwise; centerline start approximately(-0.025,-0.175), tangent0 rad.
-Map YAML uses0.05m/pixel, origin[-51.224998,-51.224998,0], PNG image, negate0, occupied0.65/free0.196. CSV positions are metric map coordinates, not image pixel axes.
-Reference CSV has**1255 rows**, endpoint excluded, exact columns:`s_track_m[m],e_y_ref_m[m],e_psi_ref_rad[rad],kappa_ref_1pm[1/m],v_ref_mps[m/s]`. Progress is installed **centerline** arc length; e_y is left positive; e_psi=body heading minus centerline tangent, CCW positive. kappa_ref is racing-line curvature, not centerline curvature. World line is C(s)+e_y*n_left(s); heading=wrap(theta_center+e_psi).
-Producer strict loader validates metadata/hash and closes row0 implicitly at period. It uses periodic**linear** channel interpolation and unwraps relative heading before interpolation, then wraps the returned angle. Multiple laps wrap lookup, not stored canonical progress. No native periodic-cubic refit/speed overshoot is introduced.
- `ApexTrackAdapter.sample(s)` supplies track_s,x,y,heading,**centerline curvature**,left_width,right_width. `MPCReferenceAdapter.sample(s_abs)` supplies the four reference channels plus`a_ref_mps2=0.0`; callable reference returns speed. The zero is the native omitted**Fx/m input-reference target**, not an inferred physical/profile acceleration.
-Original speeds5.22712–6.00 m/s remain unchanged; constant1.0 m/s version is offline-only. Native forward-body vx domain0.5–6 m/s must be tested with actual state semantics, not by treating reference speed as measured vx. A1mps reference is not a hard speed cap or driving command.

## Corridor widths — exact profiles, not a single track width

`boundaries.csv` contains1255 station rows, columns`s,w_left,w_right,left_virtual,right_virtual`; comment lines record map hash/normal-ray assumptions. Each width is centerline-normal distance in meters. Raw CSV ranges: left**0.6775–1.8275m**, right**0.7221–1.6175m**. Virtual flags:0 left/83 right. The complete varying profiles are the supplied CSV; extrema are not permission to use one constant corridor. Virtual closures are numerical corridor edges, not necessarily physical walls.

`apex_track.frenet.Track.width_at(s,d_min=0.1)` wraps s and linearly interpolates raw widths at actual resampled stations. For positive centerline curvature, left width is limited by(1−0.1)/|kappa_center|; for negative curvature, right width is limited. Raw wall queries use`d_min=None`. Thus the advertised corridor is`−w_right(s) ≤ e_y ≤ w_left(s)`, with Frenet denominator D=1−kappa_center*e_y kept away from zero. Previous installed audit recorded36 cut-width stations; that derived count was not recomputed here.

`tools/planning_adapter/track.py` deliberately exposes clipped widths to native preview and raw widths separately. It subtracts **no vehicle margin**. Native bench tracker margin0.08m and producer center margin0.25m are different assumptions; neither proves a0.10m full-body physical buffer. Do not subtract a new margin twice or silently widen the corridor. Exact owned composition/margin semantics need Control/Planning agreement.

## Verified / unverified / handoff responsibilities

**Verified:** fresh artifact byte hashes and installed/baked map/track equivalence; existing source contracts; prior Phase 2 strict derivative loader/native preview tests and later older-native solver compatibility. The original strict loader still rejects the original CSV/metadata mismatch. No loader or solver was rerun now.

**Unverified:** full swept-body/tracking-error safety, physical model/CG calibration, accepted W1 Levine factory/admission and current live runtime. T6's saved17/17 binds producer CRLF bytes and synthetic limits, not this simulator's full footprint. See[PLANNING_CLEARANCE_REVIEW.md](PLANNING_CLEARANCE_REVIEW.md).

**Simulation provides:** the exact installed/exported geometry and map paths/hashes, original/derivative artifacts, API/source identities, recorded oracle/tests and failure-region evidence. No newly invented track or modified racing-line geometry.

**Control must decide/supply:** reviewed additive Levine composition using this provider instead of gamma2; accepted width/margin/reference acceleration semantics; source/import/hash allowlist and new target/software qualification. **Planning must supply:** disposition/corrected versioned reference and clearance evidence before driving; Safety must approve physical margin/start policy.

**Eventually required tests:** separately authorized source-bound pure loader/identity/interpolation/seam/lap/width/convention tests, including wrong-map/hash negatives; native composition/solver preview and full-body/swept-envelope tests after respective permissions. No existing W1 experiment allowance is reused.
