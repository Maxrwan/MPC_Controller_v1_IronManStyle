# Independent targeted Engineering Review: G5 export recovery

Disposition: **PASS** for exact successor
`a21a32541b6cbbe3be6e3cfc4fcac486755b568a`, on
`codex/physics-refinement-v2`. Initial recovery candidate
`d1bbb262f37fdc64c396e474807a6da4e04220e1` required the process-inventory
correction described below and is superseded. No remaining V2 case was executed
by this reviewer. This is the independently accepted offline G5 assessment
specified by Primary's recovery authorization; the original worker/export result
remains failed.

The reviewer did not implement the candidate. Scope is the export ownership
change and regression, recovered assessment and original evidence identities,
mandatory preflight, explicit inactive fixtures, the proposed narrow G5
predecessor exception, and preservation of frozen scientific source/configuration.
The previous mathematical and execution-contract reviews were not restarted.

## Findings and resolution

The only prediction-helper change from the failed delivery is
`actual = states[list(STATE_NAMES)].to_numpy(copy=True)`. All subsequent metric
operations and channel ordering are identical. An independent, exact-source
tabular probe in the retained pandas 3.0.6 / NumPy 2.5.3 environment reproduced
the original `assignment destination is read-only` error, then passed the
candidate's homogeneous-float regression. That regression asserts exact input
DataFrame preservation, heading interpolation/wrapping, original fourth-node
identity, six channel errors, and exclusion outside recorded truth. The probe
imported neither a controller nor a plant nor reference preprocessing; native
SINGLE configuration was retained. See `tabular_probe.py` and
`tabular_probe.json`.

The initial candidate used `(process.info["name"] or "").lower()`. Installed
psutil `Process.as_dict` replaces per-attribute AccessDenied/ZombieProcess with
the default `ad_value=None`; `process_iter(attrs)` uses that method. A pinned
git-source mock independently proved that the initial candidate admitted both
`None` and empty names. The successor explicitly raises for either. Its pinned
git-source mock blocks both unknown names, blocks Python, permits a known
nonnumerical process, ignores and preserves only explicit `active:false` markers,
and blocks active, owner-text, unknown and malformed markers. A failed preflight
raises before guard creation or dispatch. See `preflight_probe.json` and
`preflight_successor_probe.json`.

One initial probe read the working tree while the producer was correcting it.
It therefore exercised successor content under an initial-candidate label. That
artifact is retained as `probe_working_tree_race_not_candidate.json` and is
excluded from the disposition. Both accepted probes were rerun from exact
immutable `git show` source.

The producer's final source-bound test manifest was recorded before launch at
the successor revision. All three declared source hashes match that git
revision and the current files; its retained log reports **6 passed in 0.03 s**.
These tests include the added unknown-name cases, no dispatch after failed
preflight, inactive-marker preservation, and rejection of a later failed E5
worker despite the G5 exception. The manifest, log and fresh successful live
preflight receipt were copied here and hashed. The 66 historical inactive
fixtures listed by that receipt were independently read and remain explicitly
`active:false`.

## Recovered evidence acceptance

The assessment SHA-256 is
`01aa1cb5542502d02413bcfd81f7152c268522301ad3784be9eaf4eda0ecd6d6`.
It is byte-identical in the initial candidate, successor and separate recovery
output. Its original raw SHA-256 is
`268f3fa9c3d6738fd802bf584a9578edecdb79a968a20db6f976c04149d96fc8`.
The original numerical executable remains
`223c32efc81289791639df33e0c5caf3c4a7aa29`; the failed results delivery remains
`74623201a56aa3292f88c371996ff7221ff8c20b`.

Independent standard-library-only audit established:

- All 115 source identities in original G5 provenance match git at the original
  executable. All 38 retained member files match their committed manifest and
  the actual compressed members of the original evidence archive. The archive
  SHA-256 remains `532598538c3a96469a5751efec2e2cc17edad0a2de04442556e76ebaf33b1c24`.
- All 1,729 journal records have complete lines and continuous sequence numbers.
  Checkpoint deltas, including late preparation completions, exactly reconstruct
  raw arrays: 11,888 states, 5,944 controls, 298 preparations/packets and 296
  handoffs. The confirmed terminal state/time reconciles at 59.44 s. The
  retained seam bracket independently gives the reported lap crossing
  59.43552728324454 s, with the prescribed initial state and full lap coverage.
- All 1,770 recovered fourth-step channel errors exactly match the archived
  prior CSV. Independent scalar interpolation from raw states and original
  packet node 4 agrees within `1.734723475976807e-18`. Startup is included;
  there are 297 accepted packets, 295 eligible errors and unchanged exclusions
  for plan IDs 295, 296 and 297. All eight spatial bins have observations.
- Time-weighted tracking RMS reconstructed from archived tracking observations
  exactly agrees with the assessment: lateral 0.007803541611370471 m,
  heading 0.017089852078616106 rad, and longitudinal speed
  0.08090400639885298 m/s. Recorded mean iterations is 8.348993288590604.
  All recorded admissions and raw/restored feasibility flags pass, slack stays
  within the existing bound, and the recorded scientific gate has no failure,
  fallback or model-invalid handoff.
- Archived telemetry and raw rows agree with recovered maximum combined
  utilization 0.3591243870634537, positive normal loads/Frenet denominators,
  minimum recorded center clearance 0.3275408912890545 m, and force-balance
  residual. The recovery source performs only recorded-row algebra for these
  checks; it launches no controller solve, reference generation or propagation.
- The 17 protected members and three historical archives match the prior
  independently reviewed baseline. No `src`, `configs`, lockfile or project
  configuration changed from the failed delivery through the successor. The
  original failure record still says read-only assignment; original supervisor
  still has `reason:worker_exit`, `returncode:1`. No original summary or
  completed receipt was created.

See `audit_source.py` and `audit.json` for executable audit logic and detailed
identities. The original supervisor SHA-256 is
`5e4077e58936d0b265faa4d3e9ff7b20d649460bbc4c3623aba60aaa3265137b`.

## Narrow continuation binding

The candidate has not enabled the exception: authorization contains no
`recovered_g5` and still rejects the changed source bindings. G5's consumed
identity is unchanged; E5/G10/D5/M5 have not been dispatched.

The reviewed exception is limited to predecessor G5 at the hardcoded original
output path, raw hash and executable identity. It requires all recovered
prerequisites, hash-bound assessment/review receipts and an exact-revision
independent PASS. It verifies original raw/checkpoint/failure files and retains
the original failed supervisor return code. All other predecessors retain the
original successful summary/completed/reconciliation/worker-exit requirements.

Activation must bind this receipt and report to the assessment and exact
successor revision, update only necessary source bindings, and use fresh
remaining-case output identities in E5/G10/D5/M5 order. Because the original
supervisor is outside `G5/`, its exact SHA above must explicitly appear in
`recovered_g5.receipts_sha256`; the producer has also committed to binding the
original worker log and dispatch record. A current successful mandatory
preflight is still required before every dispatch, after audit/test processes
exit. This review does not itself activate the authorization or dispatch cases.

## Limitations

The earlier 49-test / 28-test logs are preserved and match the committed logs;
their exact selections are producer declarations from the tool history. The
49-test run overlapped the unrelated live SIRL guard for 9.42 s. That procedural
error remains recorded and supports no timing claim. The final six affected
tests were recorded after fresh live preflight clearance; the independent
tabular regression was also run only after that clearance and confirmed the
SIRL marker absent. No broad regression or scientific campaign was repeated.

Tracking-reference interpolation and plant algebra were source-audited and
compared with archived observations rather than rebuilt in a new numerical
campaign. No optimizer, reference preprocessing, vehicle propagation, G5 rerun,
remaining-case experiment, hardware access or timing qualification occurred in
this independent review. Recorded center clearance is not swept-body safety.
This targeted PASS is not formal full-program Verification, scientific freeze,
physical-vehicle acceptance, Pi/realtime qualification, gamma-2 authorization or
Computational Track A1 authorization.

No unresolved blocker remains in the reviewed recovery scope.
