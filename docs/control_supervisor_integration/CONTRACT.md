# Control and Supervisor integration contract

> For physical integration, publish original state estimates at 100 Hz,
> run TVLQR at 100 Hz, and publish eligible nominal commands at 100 Hz.
> The selected-controller port consumes each original estimate directly.
> Supervisor forwarding stays callback-driven. Its periodic watchdog and
> state publication remain 50 Hz. The historical 50 Hz estimator feedback
> applies to the simulation configuration. See the
> [standstill launch contract](../standstill_launch/CONTRACT.md).

This adapter is additive on Control foundation
`02e032d78bd918bbd406cc3ce72308a81a2bb85a`. The candidate algorithms,
scientific checks and approved scheduling remain in the incumbent runtime.
The owner can port the interface after the Milestone 1 architecture decision.

## ROS transport and ownership

| Topic | Owner and consumers | Payload and timing |
| --- | --- | --- |
| `/state_estimate` | Fatma to Control and Supervisor directly | `apex_msgs/StateEstimate` schema `apex-state-estimate/1.1`. Source stamp, lifetime, publishing time, sequence, mode, flags, track ID, geometry hash and frame are retained. |
| `/drive_proposed` | Control to Supervisor | `ackermann_msgs/AckermannDriveStamped`, up to the incumbent 100 Hz rate. Original proposal stamp and agreed frame. Steering in rad, native longitudinal `a_cmd` in m/s² using the scoped APEX field convention below. Only eligible proposals publish. |
| `/control/status` | Control to Supervisor | `std_msgs/String` carrying `apex.control.status/1` JSON. One lease for an eligible command, and explicit inhibition when the Control coordinator has a current inhibition observation. |
| `/apex/backup/drive`, `/apex/backup/status` | Fayrouz to Supervisor | Existing Ackermann and String interfaces. Backup supplies the original comparable command timestamp. Configured Backup silence and actuator limits remain binding. |
| `/planning/status`, `/obstacles/fused`, `/apex/kill_switch` | Existing departmental owners to Supervisor | Existing types, checks and precedence. |
| `/pre_drive` | Supervisor to Embedded | Full selected Ackermann message, with its original header and every drive field preserved. Supervisor-generated brake or zero retains an independent original Supervisor timestamp. |
| `/supervisor/state` | Supervisor to Planning and other observers | Existing state String, published on the existing 50 Hz watchdog timer. |
| `/supervisor/selection` | Supervisor to diagnostics and Embedded | `std_msgs/String` carrying `apex.supervisor.selection/1`. It reports `state`, `driver`, `selected_ns`, `original_stamp_ns`, `frame` and `valid_until_ns`, plus `controller` and `session` for nominal selection. It is selection evidence. |
| `/embedded/native_latch` | Embedded to Control, **proposed** | `std_msgs/String` carrying `apex.embedded.native-latch/1`. Exact native input as latched, including while Backup drives. |
| `/drive` | Embedded adapter to the vehicle | Existing adapter-facing command. Embedded owns translation, hardware kill, actual application and command expiry. |

The proposed nominal, health and Backup subscriptions use reliable,
volatile, bounded depth-10 ROS queues, matching the draft's existing
command transport. The Supervisor uses one bounded unmatched slot and one
matched nominal pair. A newer partial pair can be dropped when topics
overtake each other. The receiving side forwards the newest matched original
sample once, via callbacks. Watchdog and state traffic stay on the existing
timer. Target ROS interoperability and callback timing need measurement.
[ROS 2 Humble QoS definitions](https://github.com/ros2/ros2_documentation/blob/humble/source/Concepts/Intermediate/About-Quality-of-Service-Settings.rst)

`AckermannDrive.acceleration` is a conventional speed-trajectory field in
the upstream message. The existing APEX draft uses it as a carrier for the
native Control `a_cmd = F_x/m`; same units alone do not establish the
semantics. Omar and Fayrouz must agree on the exact channel, sign, physical
limits, interpretation of the other fields, and braking behavior before
physical use. The patch keeps strict existing bounds on received fields.
Float32 rounding at an exact boundary must be checked as part of ROS
transport qualification. The adapter does not hide that case with a wider
scientific bound.
[Upstream Ackermann field definitions](https://github.com/ros-drivers/ackermann_msgs/blob/ros2/msg/AckermannDrive.msg)

## Health, clock and validity

All wire timestamps refer to the agreed shared ROS time domain and use
integer nanoseconds unless a field carries an explicit unit. Deployment must
confirm synchronized clocks and a single authorized publisher per stream.
Reception is tracked in the Supervisor for its silence checks. It never
replaces the source stamp. The original estimator header may have sub‑µs
precision. `stamp_us` must agree with the header at microsecond precision.
The half-open estimator interval ends at original stamp plus
`valid_for_ms`. Delivery and ROS retransmission do not renew validity.
A regression, unknown schema, incompatible frame/hash or unusable estimate
cannot supply new feedback. Future input is not silently retimed.

Health fields include `controller`, `session`, `sequence`, `stamp_ns`,
`valid_until_ns`, `eligibility` (VALID or INHIBITED), `nominal_ready`,
`reasons`, `active_plan_id`, `remaining_s`, `preparation`, `handoff`,
`feedback_valid` and `applied_history_valid`. A VALID row identifies
`command_stamp_ns` and `command_frame`. The lease ends at the earliest of
the incumbent proposal deadline, active packet expiry, estimate expiry
and native applied-input expiry. A matching pair is ordered by original
timestamps and is forwarded only while its lease and the existing
freshness and bounds checks hold. An explicit INHIBITED record revokes
nominal authority immediately on receipt. Nominal silence retains the
existing provisional 30/100 ms gates. A shorter declared lease can expire
first. Optional diagnostics have no effect on these decisions.

A failed preparation or declined handoff belongs in `preparation` or
`handoff`. The latest accepted packet retains its original coverage until
the incumbent invalidates or expires it. The incumbent separately supplies
readiness for taking nominal authority. A DEGRADED estimate can support an
already-admitted LIMITED command under the incumbent's rules. It cannot
contribute nominal readiness. INIT, LOST, off-track, unusable feedback,
unknown applied history, or speed below the existing minimum inhibit
nominal publication. Proposed, selected and acknowledged commands are
distinct events.

## Confirmed native history

Support the original canonical CG state
`[vx, vy, r, e_psi, s_abs, e_y]` with units
`[m/s, m/s, rad/s, rad, m, m]` and unwrapped progress reference.
The transport adapter validates the estimate and identity. The incumbent
still decides when it can use the sample and how it handles timing and
motion. A caller requiring same-time state or held input cannot satisfy
that contract by rewriting an old timestamp.

An Embedded native-latch report supplies `producer`, `epoch`, increasing
`sequence`, original `stamp_ns`, `valid_until_ns`, agreed `clock`,
`source` (NOMINAL, BACKUP, SUPERVISOR or EXTERNAL), optional
`selection_stamp_ns` (an integer or JSON null), `delta_rad`,
`a_cmd_mps2`, and explicit `confirmed_latched: true`. These fields describe
the exact native pair and hold validity. A selection stamp is a correlation
key only. The report must be issued by the agreed actual application
boundary, or a separately validated equivalent with native observability.
A translated speed target, throttle percentage, observed yaw rate or
unverified body acceleration cannot fill either channel by inference.

Each incumbent proposal identifies the exact estimate it used, the start
of the required held-input history and the most recent acknowledged
native latch. A gap, expired hold or rollout beyond retained coverage
makes that interval unavailable. A later genuinely confirmed interval can
be admitted with no blanket controller reset when the incumbent no longer
needs the missing prefix. The selected source may be Backup throughout.
If Embedded can report only a selected command or a translated setpoint,
integrated nominal readiness stays inhibited until native input is genuinely
available or Primary approves a different scientific contract.

## Optional engineering telemetry

Use one bounded `Telemetry` queue per producer and one engineering
consumer per queue. A full queue drops new optional records and increments
a monotonic `dropped` counter. The producer never waits for the consumer.
Wire encoding, disk, plotting, force reconstruction and bulk arrays
belong on the diagnostics consumer or offline. A row carries original
clock, timestamp/unit, source, session, optional plan ID and individually
typed quantities. Structured projection helpers consume only values
already available from the incumbent. Embedded translation and observed
actuator behavior can be recorded with their real units and source.
Neither observation enters native-latch admission.

## Startup and stopping

STANDBY remains non-driving. The current model needs at least 0.5 m/s
of authenticated forward speed and the incumbent must produce a valid
ready command for the existing clean dwell. This creates a launch
dependency. Primary, Supervisor and Embedded still need to assign a
permitted external launch mechanism that feeds authenticated state and
native input before nominal engagement. Its continuous control and
authority rules are outside this patch.

Recovery keeps the existing line, heading, speed, departmental and dwell
checks. Valid Control readiness is an additional requirement. During
RECOVERY the background incumbent can continue to prepare and produce
eligible proposals. The Supervisor selects Backup. SAFE_STOP commands
are generated independently of nominal optimization. Confirming
standstill requires a current healthy speed estimate, with the existing
speed and dwell settings. Physical brake effects, units after
translation, hardware ESTOP and independent ESP32 expiry remain
Embedded responsibilities requiring physical validation.
