#!/bin/sh
set -eu
TASK_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$TASK_ROOT"
export PYTHONPATH="$TASK_ROOT:$TASK_ROOT/scripts:$TASK_ROOT/src"
exec "${APEX_A1_PI_PYTHON:-python3}" -m experiments.a1_pi.cli "$@"
