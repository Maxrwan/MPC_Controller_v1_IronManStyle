# APEX Lite departmental I/O summary

**Standalone commissioning software.** One of autonomous Pure Pursuit,
SID replay or manual control runs on the designated ROS host at a time.
Each publishes directly to the existing ESP bridge. This handover supports
software and installation checks. Physical operation requires separate
authorization and closure of the items below.

| Owner | Deliver to or receive from Lite | Required action |
| --- | --- | --- |
| Perception | Deliver `/state_estimate`, `apex_msgs/msg/StateEstimate`, schema `apex-state-estimate/1.2` at nominal 100 Hz. Provide valid CG pose, body velocities and yaw rate with original stamp, track ID/hash/frame, mode and flags. | Confirm live clock synchronization, localization, validity up to 50 ms and real track identity. Identify `vy` provenance and retain unwrapped centreline progress. The pinned acceleration slots are placeholders. |
| Control and track owner | Supply a local Task 007A CSV for autonomous, with `s_track_m,x_ref_m,y_ref_m,psi_ref_rad` and an approved track/frame identity. SID and manual require no trajectory. | Confirm approved geometry, reference SHA-256 and closure, and commissioning limits and profiles. Configure and launch one Lite source with explicit operator authorization. |
| Embedded | Receive `/pre_drive`, `ackermann_msgs/msg/AckermannDriveStamped`, nominal 100 Hz. `steering_angle` is equivalent front road-wheel angle [rad], left positive. `acceleration` is requested body-X force divided by mass [m/s²], forward positive. Other drive fields remain zero by convention. | Receive and preserve native semantics. Identify deployed profile-12 firmware and qualify any required command mapping. A derivative, speed target, throttle or PWM is a different interface. Confirm signs, brake, expiry and stop behavior physically. |
| Embedded | Deliver `/embedded/actuator_status` and `/embedded/native_latch`, each `std_msgs/msg/String` with `apex.embedded.actuator-status/1` and `apex.embedded.native-latch/1` respectively. Same approved producer and profile digest for status. | Supply the genuine E-stop readiness signal required for release. Confirm independent stop, expiry, armed state, and native latch while streaming. Latch reports an output command and may have null correlation. Use independent measurements to establish physical steering and tire force. |
| Embedded / Perception | Supply `/vehicle/measured` (wheel speed and steering target) and `/imu/data` (sensor readings). | These feed the external measurement system and optionally enrich Lite logs. Publish actual sensors under their calibrated identities. Report physical steering or applied force separately if independently instrumented. |
| Operator and Embedded | `/esp/arm` and `/esp/disarm`, `std_srvs/srv/Trigger`. | Operator arms only after approved hardware interlocks, verified stationary feedback and neutral command streaming. Lite withdraws commands and requests disarm at termination. Confirm standstill independently. |

**Forward to Embedded:** Please document and qualify the physical conversion
between the profile-12 SET channels and real equivalent road-wheel angle and
body-X force per mass, including signed brake and zero behavior. The pinned
bridge forwards numeric values. Its software ESP model integrates the
longitudinal channel as a derivative. Provide genuine hardware E-stop
readiness through `/embedded/actuator_status`, identify firmware and profile
provenance, and verify watchdog, link loss, independent stop and disarm before
release for motion. Those physical checks remain pending.

[Field contract and complete examples](INTERFACE_CONTRACT.md)
