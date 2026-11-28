#!/bin/zsh
set -u
apex_frequency_root="${0:A:h}"
apex_frequency_env="$apex_frequency_root/tools/apex_workbench/.venv"
apex_frequency_python="${apex_frequency_env:A}/bin/python"
if [[ ! -x "$apex_frequency_python" ]]; then
    print -r -- "Workbench environment missing. See docs/workbench_frequency_study/README.md."
    exit 1
fi
cd "$apex_frequency_root" || exit 1
export APEX_FREQUENCY_STUDY=1
exec "$apex_frequency_python" -B -m tools.apex_workbench.lap.launch
