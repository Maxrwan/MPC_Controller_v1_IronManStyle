#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "$(uname -s)-$(uname -m)" in
    Darwin-arm64) target=darwin-arm64 ;;
    Linux-x86_64) target=linux-x86_64 ;;
    *) echo "Use Darwin ARM64 or Linux x86-64 with CPython 3.12" >&2; exit 2 ;;
esac
python312=${APEX_SDK_PYTHON312:-python3.12}
"$python312" -c 'import sys; assert sys.implementation.name == "cpython" and sys.version_info[:2] == (3, 12)'
"$python312" -EBs verify.py --archive-only
"$python312" -m venv "${APEX_SDK_VENV:-.venv}"
sdkpython="${APEX_SDK_VENV:-.venv}/bin/python"
"$sdkpython" -m pip install --only-binary=:all: --require-hashes --find-links wheels \
    -r "requirements-$target.lock" "$@"
"$sdkpython" -m pip check
"$sdkpython" -EBs verify.py
