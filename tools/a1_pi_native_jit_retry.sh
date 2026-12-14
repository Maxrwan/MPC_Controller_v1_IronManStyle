#!/bin/sh
# Target execution is gated inside the launcher before any numerical imports.
set -eu
TASK_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$TASK_ROOT"
export PYTHONPATH="$TASK_ROOT:$TASK_ROOT/scripts:$TASK_ROOT/src"
export PYTHONDONTWRITEBYTECODE=1
exec "${APEX_PYTHON:-python3}" -m experiments.a1_pi_retry.launch "$@"
