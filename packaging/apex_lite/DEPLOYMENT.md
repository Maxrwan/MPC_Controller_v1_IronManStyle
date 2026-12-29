# Raspberry Pi deployment

## Environment and responsibilities

Use a 64-bit Raspberry Pi 5. The Perception team’s pinned path uses Raspberry
Pi OS (Debian 13) with an ARM64 Ubuntu 22.04 ROS 2 Humble container. Ubuntu
22.04 ARM64 with native Humble is also a ROS-supported platform. Use its
system Python 3.10 with the matching `rclpy` ABI. Package wrappers require
Python 3.10 or newer for offline inspection. Source the same underlays for
every node and use one isolated ROS domain and a common DDS implementation.
The example uses the Humble Fast DDS RMW and domain 27. Coordinate a
different domain if 27 is occupied. The nodes on one Pi share ROS system
time. Keep simulation time disabled.

The owner’s Pi container build and LiDAR-only checkout predate this package.
The commands below are based on that source and the archive layout. Lite’s
installation and live ROS operation have not been exercised on the target Pi.
[Perception Pi setup](https://github.com/FatmaAshraf23/grad-perception/blob/917fe1ee0825c7b73b8e37257d357b04d040368e/docker/pi5/README.md)
[Humble Ubuntu installation source](https://github.com/ros2/ros2_documentation/blob/humble/source/Installation/Ubuntu-Install-Debs.rst)

| Area | Required items |
| --- | --- |
| Pi host | Raspberry Pi 5, stable owner-approved power, 64-bit OS, Bash, Git, Docker for Raspberry Pi OS, tar and SHA-256 tools |
| Container/build | Ubuntu 22.04, `ros-humble-ros-base`, `ros-humble-rmw-fastrtps-cpp`, `python3-colcon-common-extensions`, `python3-rosdep`, `python3-setuptools`, Git and build tools |
| Lite runtime | `rclpy`, `ackermann_msgs`, `apex_msgs`, `sensor_msgs`, `std_msgs`, `std_srvs`; POSIX host locking; standard Python library |
| Measurement overlay | `apex_bringup`, `apex_description`, `lidar_perception`, `state_estimation`, `apex_msgs`, `apex_track`, `apex_esp_bridge`, `rplidar_ros`, Nav2 AMCL/map server, TF and other transitive dependencies in package manifests |
| Physical connections | RPLIDAR A1M8 to Pi USB, ESP32 data USB to Pi, calibrated IMU and wheel encoder to the ESP assembly per owner wiring; steering, motor wiring and independent physical stop per Embedded |
| Site files | Perception-approved `car.yaml`, mount YAML, occupancy map YAML and image, track geometry/identity and initial CG pose; Control-approved local reference or SID sequence; Embedded-approved profile artifact and hardware-readiness implementation |

The pinned bridge talks to ESP firmware profile 12 for commands. Exact board
flash artifact, mechanical/electrical wiring, real E-stop interlock
implementation, approved command translation and profile definition must come
from Embedded. They are not included in either this archive or the pinned
bridge checkout. No controller dependency supplies them.

## Build the measurement overlay and install Lite

On the Pi host, extract the checked archive into `$HOME/APEX-Lite-0.1.0`.
The clone commands assume a fresh workspace. If an existing Pi already
uses an approved Perception checkout directly as the `src` directory,
reuse that pinned layout or use a fresh workspace. Avoid a second checkout
of the same ROS packages in the same workspace. Install the host tools if
needed. Use the Pi owner’s established method of
authorizing Docker access. A Docker group membership change requires a new
login session.

```bash
sudo apt update
sudo apt install -y git docker.io
mkdir -p "$HOME/ros2_ws/src" "$HOME/apex-lite-run/logs" "$HOME/.ros"
cd "$HOME/ros2_ws/src"
git clone https://github.com/FatmaAshraf23/grad-perception.git
git -C grad-perception checkout --detach 917fe1ee0825c7b73b8e37257d357b04d040368e
git clone https://github.com/Slamtec/rplidar_ros.git
git -C rplidar_ros checkout --detach 24cc9b6dea97e045bda1408eaa867ce730fd3fc3
docker build --build-arg UID="$(id -u)" -t apex-lite-humble \
  "$HOME/ros2_ws/src/grad-perception/docker/pi5"
```

If the department supplies a qualified bridge update, use its exact revision,
record it, and confirm its message and command contract before any actuation.
The pinned build alone is sufficient for this read-only checkout.
For the native Jammy route, use the official Humble installation procedure
linked above and install the build/runtime packages listed in the table.
Run the overlay build below directly with `$HOME/ros2_ws` as the workspace
and the extracted package as the current directory.

Confirm the USB paths using `ls -l /dev/serial/by-id/` on the host with the
sensor cables connected. The commands below use the owner's common device
names. Substitute the actual host devices on the left and keep the container
paths on the right if the owner-approved car YAML uses `/dev/ttyUSB0` for
LiDAR. Host and container paths may differ. Start with the drivetrain
inhibited. Run the two hardware device arguments only after the host devices
exist. For archive installation without attached sensors, omit both device
and group arguments from this container launch.

```bash
LIDAR_DEV=/dev/ttyUSB0
ESP_DEV=/dev/ttyACM0
docker run --rm -it --net=host --name apex-lite-ros \
  --device "$LIDAR_DEV:/dev/ttyUSB0" --device "$ESP_DEV:/dev/ttyACM0" \
  --group-add "$(stat -c %g "$LIDAR_DEV")" --group-add "$(stat -c %g "$ESP_DEV")" \
  -v "$HOME/ros2_ws:/home/dev/ros2_ws" \
  -v "$HOME/.ros:/home/dev/.ros" \
  -v "$HOME/APEX-Lite-0.1.0:/home/dev/APEX-Lite-0.1.0:ro" \
  -v "$HOME/apex-lite-run:/home/dev/apex-lite-run" \
  apex-lite-humble
```

Initialize rosdep once if needed. From the Pi host, check
`docker exec apex-lite-ros test -f /etc/ros/rosdep/sources.list.d/20-default.list`.
If absent, use `docker exec -u 0 apex-lite-ros rosdep init`. On native Jammy,
the equivalent is `sudo rosdep init`.

Inside the container or the native Jammy shell:

```bash
source /opt/ros/humble/setup.bash
cd "$HOME/ros2_ws"
rosdep update
rosdep install --from-paths src --ignore-src -r --rosdistro humble -s
colcon build --symlink-install --packages-up-to apex_bringup rplidar_ros
source install/setup.bash
cd "$HOME/APEX-Lite-0.1.0"
./install.sh "$HOME/apex-lite-run/lite-ws"
source "$HOME/apex-lite-run/lite-ws/install/setup.bash"
ros2 pkg prefix apex_lite
ros2 pkg executables apex_lite
```

The `rosdep` command above is a dry run. If it lists missing system packages,
install them in the target Jammy environment through the owner’s image build
or through `rosdep install` on native Jammy, then repeat the build. The pinned
image already installs the owner’s apt dependencies. On native Jammy
initialize rosdep once with `sudo rosdep init` if its source list is absent.
The Perception launch rejects the distro RPLIDAR package in place of the
pinned Slamtec source build.

The Lite installer stages a writable package in the separate workspace
and supports reading from the archive’s read-only mount. If the staged Lite
build fails after dependency installation, run
`colcon build --base-paths src/apex_lite --packages-select apex_lite` from
`$HOME/apex-lite-run/lite-ws` after sourcing the underlays.

Use `docker exec -it apex-lite-ros bash` on the host for additional terminals.
In **every** operating shell (inside the container on the Pi path), run:

```bash
source /opt/ros/humble/setup.bash
source "$HOME/ros2_ws/install/setup.bash"
source "$HOME/apex-lite-run/lite-ws/install/setup.bash"
export ROS_DOMAIN_ID=27
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
```

Keep the same domain and RMW when launching nodes or running diagnostics.
At handover, record the image ID with `docker image inspect apex-lite-humble
--format '{{.Id}}'` on the host. Move to a fresh versioned Lite workspace for
future releases, or stop sourcing the Lite overlay to revert to measurement-only
tools. This package does not change Perception or Embedded source.

## Start measurement-only nodes

Keep the independent stop available and propulsion physically inhibited under
the department’s procedures. Start one **read-only** bridge from a sourced shell:

```bash
read -r -p 'Perception-approved IMU axis map (e.g. format x y z): ' IMU_AXES
test -n "$IMU_AXES" || exit 1
ros2 run apex_esp_bridge esp_bridge --ros-args \
  -p enable_commands:=false -p port:=/dev/ttyACM0 \
  -p frame_id:=est/base_link -p "imu_axes:=$IMU_AXES"
```

Perception provides the six localization values and files below. Paths must
be valid **inside** the running shell. Put site files under
`$HOME/apex-lite-run` so the container mount contains them. `track` is the
installed `apex_track` track name. Perception installs and approves the
track YAML and its referenced geometry together. The occupancy map YAML and
image must be the matched pair. The pose is the CG starting pose in the
map frame, in metres and radians. The launch requires these explicit inputs.

```bash
read -r -p 'Approved map YAML (absolute path): ' MAP_YAML
read -r -p 'Installed apex_track track name: ' TRACK_ID
read -r -p 'Initial CG x y yaw (m m rad): ' X0 Y0 YAW0
read -r -p 'Approved car YAML (absolute path): ' CAR_YAML
read -r -p 'Approved sensor mount YAML (absolute path): ' MOUNTS_YAML
test -r "$MAP_YAML" && test -r "$CAR_YAML" && test -r "$MOUNTS_YAML" || exit 1
ros2 launch apex_bringup car.launch.py lidar:=true localization:=true esp:=false \
  "config:=$CAR_YAML" "mounts:=$MOUNTS_YAML" "map:=$MAP_YAML" "track:=$TRACK_ID" \
  "x0:=$X0" "y0:=$Y0" "yaw0:=$YAW0"
```

The car launch starts RPLIDAR, deskew and sensor transforms, then map server,
map filter, AMCL, its lifecycle activator and the merged `state_pipeline`
with local/global EKFs and StateEstimate. `esp:=false` prevents a second
bridge opening the same device. A camera and online Planning are not needed.

In another sourced shell, inspect the graph and state while stationary:

```bash
ros2 node list
ros2 node info /esp_bridge
ros2 topic info /state_estimate --verbose
ros2 interface show apex_msgs/msg/StateEstimate
ros2 topic echo --once /state_estimate
ros2 topic hz /state_estimate
ros2 topic echo --once /imu/data
ros2 topic echo --once /vehicle/measured
ros2 topic echo --once /diagnostics
ros2 topic info /pre_drive --verbose
ros2 service type /esp/disarm
```

Use Ctrl-C to stop continuous diagnostics or `echo` waiting on a missing
topic. Expect one Perception publisher, mode `1`, schema
`apex-state-estimate/1.2`, the configured map/track identity, finite state
and recent original stamps. Aim at the 100 Hz nominal pipeline cadence.
Compare `header.stamp` to ROS wall time and inspect `publish_us - stamp_us`
and `valid_for_ms`. Check diagnostics for healthy sensors and USB, and
original wheel/IMU stamps on incoming samples. The read-only bridge lacks the
`/pre_drive` subscription, and actuator status need not publish in this
mode. Service discovery by itself does not establish write capability.
Use the offline preview in [Quick start](QUICK_START.md) to inspect the
outgoing field layout without enabling the command link.

## Command-capable sequence after the physical gates are released

Complete the [commissioning checklist](COMMISSIONING_CHECKLIST.md) first.
The pinned bridge cannot fulfill it because it lacks genuine E-stop status.
Use the Embedded-approved compatible implementation only when the physical
interlock and native command semantics have been released. Stop the
read-only bridge and start one command-enabled bridge, with the correct
device and Perception-approved IMU axes. The example assumes the approved
implementation retains the verified parameter names and message contract.

```bash
read -r -p 'Perception-approved IMU axis map: ' IMU_AXES
read -r -p 'Embedded-approved profile SHA-256: ' PROFILE_SHA256
test -n "$IMU_AXES" && [[ "$PROFILE_SHA256" =~ ^[0-9a-f]{64}$ ]] || exit 1
ros2 run apex_esp_bridge esp_bridge --ros-args \
  -p enable_commands:=true -p command_topic:=/pre_drive \
  -p port:=/dev/ttyACM0 -p frame_id:=est/base_link \
  -p "imu_axes:=$IMU_AXES" -p latch_producer:=apex_esp_bridge \
  -p "vehicle_profile_sha256:=$PROFILE_SHA256"
```

Before starting Lite, inspect `/pre_drive` with `ros2 topic info --verbose`
and require one `esp_bridge` subscriber and no other command publisher.
Check the `std_srvs/srv/Trigger` types of `/esp/arm` and `/esp/disarm` using
`ros2 service type`. Inspect `ros2 topic echo --once /embedded/actuator_status`.
Require current status, correct producer and profile digest, genuine
`estop_clear: true` and `expiry_ready: true`. A disarmed bridge reports
`ready: false` before arm. Stop if readiness or hardware state disagrees with
expectations. Start exactly one Lite source from [Quick start](QUICK_START.md).

After Lite starts, inspect `ros2 topic info /pre_drive --verbose` and
`ros2 topic echo --once /pre_drive`. The sole Lite publisher must provide a
current zero steering/zero native effort **pre-arm hold** while disarmed.
An authorized operator can then issue the arm request in a separate shell.
Autonomous and SID can apply effort as soon as readiness and the neutral
latch are accepted, so make the site ready before this call.

```bash
ros2 service call /esp/arm std_srvs/srv/Trigger '{}'
```

Use `ros2 topic echo --once /embedded/actuator_status` and
`ros2 topic echo --once /embedded/native_latch` to check the armed lease
and bridge acknowledgement. Abort if any required observation is missing
or the response is unexpected. A ready lease and latch establish reported
control state, not physical steering angle or stopping.

## Termination

Stop Lite with Ctrl-C (or `quit` for manual). Keep the bridge and measurements
running until the operator confirms standstill and disarm. Lite ceases
`/pre_drive` publication and requests `/esp/disarm` when applicable.
If needed under the approved site procedure, the operator can request:

```bash
ros2 service call /esp/disarm std_srvs/srv/Trigger '{}'
```

For unsafe or unresponsive behavior use the independent physical stop.
Confirm no motion and safe hardware state before approaching the car or
switching sources. A zero request or service reply is not confirmation of
physical stopping. Copy the JSONL log and preserve bridge diagnostics and
the exact approved configuration with it.
