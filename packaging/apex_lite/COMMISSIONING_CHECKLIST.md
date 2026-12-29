# Physical commissioning prerequisites

**Status at handoff: physical commissioning is pending.** Read-only package
and measurement checks may be carried out under the site’s existing
procedures. Physical command execution requires separate authorization and
the owners' approvals below.

| Required release or observation | Owner | Acceptance evidence | Applies to |
| --- | --- | --- | --- |
| Genuine independent physical stop and E-stop readiness | Embedded / safety owner | Identify the interlock hardware and verify its indication through the actual bridge. `/embedded/actuator_status` carries `apex.embedded.actuator-status/1` with a current, genuine `estop_clear`. The pinned bridge cannot supply that truth. Keep an independent physical stop available. | All |
| Firmware profile, arming and independent expiry | Embedded | Identify the actual board and firmware artifact, the profile-12 or compatible behavior, wheel speed interlock, pulse/command expiry, watchdog brake, disarm and restart behavior. Verify the target installation with independent stopping observations. | All |
| Native road-wheel steering and longitudinal command realization | Embedded + Control | Confirm positive-left equivalent angle, sign and range after conversion, calibrated steering and braking, and the mapping of aggregate longitudinal force per vehicle mass to the drivetrain. Record any translation, calibration and its limits. | All |
| Approved command envelope | Control + Embedded | Approve steering magnitude/rate and the negative/positive native effort limits for the actual load, surface and commissioning conditions, including bridge-owned termination behavior. | All |
| Sensor, map and track readiness | Perception | Confirm the mount and axes, wheel calibration, occupancy map, CG starting pose, track ID/hash and live schema 1.2, mode, flags and timestamp window on the actual stack. | All |
| One command source and commissioned operator procedure | Control + operator | Commission DDS graph and timing on the target host, authenticate the intended operator by site procedure, reserve one publisher and one bridge, and agree the physical stop zone and abort roles. | All |
| Loaded vehicle geometry | Perception + Control | Confirm current wheelbase and CG-to-rear-axle distance. Owner measured 0.2570 m and 0.1248 m in one loaded configuration. Confirm equivalent loading or remeasure. | Autonomous |
| Tunings and reference release | Control | Approve gain, speed, fixed lookahead, startup effort/transition/timeout and alignment tolerance. Release the local CSV bytes/hash, frame, station convention and closure against the Perception map. | Autonomous |
| Experiment sequence, limits and recording plan | Control + operator | Approve maneuver profile or direct commands, duration/TTL, initial conditions, clear operating area and termination, and verify new writable log paths. For SID fitting, separately plan calibrated actual applied-input acquisition. | SID / manual |

Inspect the genuine readiness field with
`ros2 topic echo --once /embedded/actuator_status`. Before arm, expect
`ready: false`. After arm, Lite requires fresh `ready: true`, a fresh confirmed
neutral native latch at admission, and fresh state feedback. `expiry_ready`
from the pinned bridge reflects firmware-profile recognition, rather than a
measured watchdog demonstration. When E-stop readiness is missing or false,
Lite withholds its neutral stream before motion and ends an active session.
The stock arm service alone does not independently prove that an E-stop is
connected, so leave it uncalled until the hardware and approval gates pass.
See [Deployment](DEPLOYMENT.md) for the operator's check and stop steps.

Record the approving owner, date, configuration and external component
revisions for the specific vehicle and session. A software-side exit, bridge
response or latch report does not substitute for confirmed physical standstill.
