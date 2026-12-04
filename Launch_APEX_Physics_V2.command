#!/bin/zsh
# Additive review/prepare UI. Existing Workbench launchers/presets are preserved.
set -eu
apex_physics_root="${0:A:h}"
apex_physics_python="$apex_physics_root/tools/apex_workbench/.venv/bin/python"
if [[ ! -x "$apex_physics_python" ]]; then
    print -r -- "Workbench environment missing; use the existing Workbench environment setup."
    exit 1
fi
cd "$apex_physics_root"
exec "$apex_physics_python" -B -m streamlit run \
    "$apex_physics_root/tools/apex_workbench/physics_v2_app.py" \
    --server.address 127.0.0.1 --server.port 8505 --server.headless false \
    --browser.gatherUsageStats false
