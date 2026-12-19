#!/bin/zsh
set -eu
cd "${0:A:h}"
if [[ ! -x .wb-m1/bin/python ]]; then
    print -r -- "Install the isolated environment following docs/workbench_m1_lab/README.md."
    exit 1
fi
exec .wb-m1/bin/python -B -m streamlit run tools/apex_workbench/m1_lab/app.py \
    --server.address=127.0.0.1 --server.port=8531 --browser.gatherUsageStats=false "$@"
