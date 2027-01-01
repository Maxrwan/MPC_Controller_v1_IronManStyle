# Engineering review and focused software verification

## Review dispositions

- The Lite release already converts two separate sources into the supported Workbench import. Keep hardware time, input calibration and state provenance in the acquisition bundle. Native latches, wheel steering targets and estimator acceleration placeholders cannot substantiate achieved inputs.
- Workbench's shared validation time prefix was being overwritten by the prior channel's observation count. Retain one time prefix and derive each metric from its own observations. The regression uses a missed-data pattern where yaw has valid errors after the earliest channel's sample count and includes a large error outside the shared prefix. The fit and plant paths are untouched.
- The importer merges timestamps and the model checks steering slew over adjacent output rows. A late state-only timestamp can make a permissible change on the original actuator grid fail. The first physical intake uses synchronized measurements or a separately reviewed common-grid approximation. Keep raw and derived stamps distinct, preserve the rate gate, and retain any rejected pilot data. An asynchronous provenance extension is outside this readiness work.
- For the first fit, fix measured mass/geometry and independently supported inertia/height, fit only both stiffness directions when informative, and keep grip/shape and sudden actuation effects out of the first identification claim. Trend and stop data establish an initial operating envelope independently of SID. Absolute holdout limits must be set from the site margins and calibration before review.
- The exported candidate can include synthetic fixed fields and unsuccessful fits. The manual transfer is a field-level disposition and validation step. Workbench does not qualify a newly sealed primary runtime.

## Evidence

Mac ARM64, installed APEX Control 1.0.1 wheel from Workbench, NumPy 2.5.3, SciPy 1.18.1 and pytest 9.1.1. Fresh Lite archive extraction matched the pinned digest and the payload manifest. Existing Lite test `test_sid_export_requires_actual_inputs` passed against the extracted runtime. Workbench offline SID tests passed (six, including the added sparse-channel regression). The standalone test module uses `--noconftest` to avoid importing unrelated UI dependencies.

One bounded synthetic case used the existing noise-free V2 generator and the actual Lite CLI to import two training runs and one distinct held-out combined run. It checked original integer nanoseconds, right-continuous inputs, exclusion of a conflicting synthetic latch and invalid state event, missing masks and kinematic initial `vy` override. Missing calibrated endpoint and an entirely absent fit channel were rejected. Workbench fixtures also check unit/coverage rejection and identical-history holdout rejection. Dataset SHA-256 `6a60f553808ff104fd0124237f91e292bf1f3c110dc86869cde192a8e3d62862`.

| Result | Focused observation |
| --- | --- |
| Stiffness | Truth 53 and 37 N/rad, recovered to within 1e-6 N/rad. Practical rank 2/2 and 30 residual calls. |
| Held-out interval | Full 2.4 s, both baseline and fitted propagation completed. |
| Held-out yaw | 61 observed rows, RMSE 0.30823 rad/s initially and 1.25e-15 rad/s after fitting. |
| Held-out lateral velocity | 30 observed rows, RMSE 0.07885 m/s initially and 6.23e-16 m/s after fitting. |
| Export and mapping | Experimental candidate read back. Mapped only the two fitted fields into a separate explicitly synthetic V2 registry and read it through the existing V2 loader. Registry identity `11f009b0c5cb06c3c808af5e40695a29d3a3857c694ddabc1ea5392f66879ba2`. No operational config was generated. |

From the readiness checkout, with the frozen Workbench wheel and dependencies installed as described in the [Workbench setup](../workbench_m1_lab/README.md), run the focused checks. Use a fresh output directory inside scratch space and an absolute path to the verified extracted Lite archive. Install pytest in that environment if needed.

```sh
export PYTHONPATH="$PWD"
.wb-m1/bin/python -m pytest --noconftest -q tools/apex_workbench/tests/test_sid_offline.py
.wb-m1/bin/python docs/physical_sid/check_interop.py "$LITE_RELEASE" "$NEW_CHECK_DIR"
```

The interoperability driver exercises the loader, estimator, validation and export APIs the UI uses. The existing browser evidence is recorded in the [original SID delivery](../workbench_sid/README.md). This scope includes no fresh browser run, NMPC solve, racing simulation, ROS/Pi trial or physical data. The synthetic truth shares the V2 model and tests software recovery only. Primary acceptance and separately authorized physical work remain open.
