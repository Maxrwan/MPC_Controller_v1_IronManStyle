#!/usr/bin/env bash
set -eo pipefail

if [[ ${1:-} == --help ]]; then
    printf 'Usage: %s [INSTALL_WORKSPACE]\nSource ROS 2 Humble and the Perception overlay first.\n' "$0"
    exit 0
fi
if (( $# > 1 )); then
    printf 'Expected one optional install workspace. Use --help.\n' >&2
    exit 2
fi
if [[ ${ROS_DISTRO:-} != humble ]]; then
    printf 'Source the ROS 2 Humble and Perception environments first.\n' >&2
    exit 1
fi
if ! command -v colcon >/dev/null; then
    printf 'Install python3-colcon-common-extensions in the Humble environment.\n' >&2
    exit 1
fi
python3 - <<'PY'
import sys

from ackermann_msgs.msg import AckermannDriveStamped
from apex_msgs.msg import StateEstimate
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import Imu
from std_msgs.msg import String
from std_srvs.srv import Trigger

assert sys.version_info >= (3, 10)
assert hasattr(StateEstimate(), "schema_version"), "Source the pinned apex_msgs overlay"
print("Required Python and ROS imports are present.")
PY
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
workspace=${1:-"$HOME/apex-lite-ws"}
mkdir -p -- "$workspace/src"
cd -- "$workspace"
stage="$PWD/src/apex_lite"
if [[ -e "$stage" ]]; then
    printf '%s already exists. Build it from its workspace or choose a new workspace.\n' "$stage" >&2
    exit 1
fi
mkdir -- "$stage"
cp -R -- "$root/src" "$root/resource" "$root/package.xml" "$root/setup.cfg" \
    "$root/setup.py" "$root/VERSION" "$root/RELEASE.json" "$stage/"
colcon build --base-paths "$stage" --packages-select apex_lite
printf 'In each operating shell, source %s/install/setup.bash\n' "$PWD"
