# Read-only ROS message examples

These are illustrative schema fixtures with a frozen sample clock and
fictional identities. The actuator status illustrates the expected
active-session values. The pinned bridge lacks a real
E-stop readiness input. Never publish these fixtures into a vehicle domain.

JSON is also YAML-compatible for inspecting ordinary ROS message bodies.
The examples for `std_msgs/msg/String` contain the **inner** JSON object
that ROS `data` would store as a string. In a live echo, the output includes
the additional `data` field around that JSON string.

| File | Wire meaning |
| --- | --- |
| [state_estimate.json](state_estimate.json) | Complete Perception estimate with kinematic-`vy` flag. The acceleration zeros are publisher placeholders. |
| [actuator_status.json](actuator_status.json) | Inner JSON object for armed ready status in a future qualified setup. |
| [native_latch.json](native_latch.json) | Inner JSON object for one firmware-reported held command, with no Lite publication correlation. |
| [pre_drive.json](pre_drive.json) | Complete active command. The example latch uses comparable values and leaves correlation null. |
| [pre_drive_neutral.json](pre_drive_neutral.json) | Complete pre-arm neutral command. |
| [vehicle_measured.json](vehicle_measured.json) | Wheel speed plus steering target from the bridge. |
| [imu.json](imu.json) | Readable complete IMU body with unavailable orientation. |
| [trigger_request.json](trigger_request.json), [arm_response.json](arm_response.json), [disarm_response.json](disarm_response.json) | Empty Trigger request and possible bridge replies. |

[Interface contract](../../INTERFACE_CONTRACT.md)
