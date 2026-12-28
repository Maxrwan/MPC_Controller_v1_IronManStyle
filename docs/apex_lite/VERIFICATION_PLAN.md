# APEX Lite functional software checks

Prospective checks for the synthetic demonstration settings use the existing
kinematic bicycle and simulator at 200 Hz plant and 100 Hz control. The
plant expects a body-coordinate velocity derivative. The test converts
Lite's force-per-mass request back with the test state's `r * vy` once
at the plant boundary. Configuration and tolerances are synthetic.

| Case | Criterion |
| --- | --- |
| Straight finite reference, initially stationary | Align and pass the 0.20 m/s startup threshold within 2 s. Finish the 4 m reference within 7 s. After 2 s, cross-track magnitude ≤ 0.04 m and speed error ≤ 0.10 m/s before completion. |
| Closed 3 m radius reference, initially stationary and offset 0.10 m laterally and 0.12 rad in heading | Complete one circuit within 25 s. Cross-track magnitude ≤ 0.20 m overall. After 3 s, cross-track magnitude ≤ 0.07 m and speed error ≤ 0.10 m/s. |
| Both runs | Every proposal within the configured steering, steering slew and native effort limits. Finish with an explicit terminal reason and no additional output from Lite. |
| Controlled software checks | Check signs, rear-axle geometry, native conversion, inclusive/exclusive times, finite end and closed seam, actuator alignment/startup timeout, feedback invalidation, SID playback and recording, batch-free manual expiry, exclusive hosting, dropped deadlines, and pinned bridge and Perception wire behavior. |

Use only the above two closed-loop simulation demonstrations. The focused
software checks may use direct test doubles and recorded native bridge
frames. The results do not verify ROS delivery on the target or operation
of the vehicle.
