#!/bin/sh
set -eu

package_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
if [ -n "${APEX_PI_PYTHON:-}" ]; then
    python=$APEX_PI_PYTHON
elif [ -n "${VIRTUAL_ENV:-}" ]; then
    python=$VIRTUAL_ENV/bin/python
else
    python=$(command -v python3.12 || true)
fi
if [ -z "$python" ] || [ ! -x "$python" ]; then
    echo 'Activate the existing Python 3.12.14 environment, or set APEX_PI_PYTHON to its executable.' >&2
    exit 2
fi

if [ "${1:-}" = workload ]; then
    shift
    exec "$python" -B "$package_dir/VERIFY_PACKAGE.py" workload "$@"
fi

export GIT_OPTIONAL_LOCKS=0 GIT_NO_LAZY_FETCH=1
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
"$python" -B "$package_dir/VERIFY_PACKAGE.py"
exec "$python" -B "$package_dir/repository/experiments/a1_closure/prepi_launcher.py" "$@"
