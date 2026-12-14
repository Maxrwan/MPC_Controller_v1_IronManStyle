"""Retain the accepted JIT compiler wrapper behind an installation-only gate."""

import json
import os
import sys
import traceback
from pathlib import Path

from experiments.a1_ext.jit_cc import compile_call


def main(argv):
    phase = os.environ.get("APEX_CLOSURE_NATIVE_PHASE")
    if phase != "installation":
        record = dict(
            id="AC-COMPILER-BLOCK-01",
            subsystem="native installation boundary",
            expected="installation phase",
            observed=phase,
            operation="compile or link",
            disposition="toolchain invocation blocked",
            arguments=argv,
        )
        path = os.environ.get("APEX_CLOSURE_TOOLCHAIN_DENIAL")
        if path:
            with Path(path).open("a") as stream:
                stream.write(json.dumps(record) + "\n")
        print(json.dumps(record), file=sys.stderr)
        return 125
    folder = Path(os.environ["APEX_JIT_LOG_DIRECTORY"])
    stage = "compile" if "-c" in argv else "link"
    try:
        with (folder / f"{stage}.claim").open("x") as handle:
            handle.write(json.dumps(dict(arguments=argv, stage=stage)) + "\n")
    except FileExistsError:
        print(
            json.dumps(
                dict(
                    id="AC-COMPILER-ONCE-01",
                    subsystem="one-use build",
                    expected=f"one {stage} invocation",
                    observed=traceback.format_exc(),
                    operation=f"invoke the compiler for {stage}",
                    disposition="toolchain invocation blocked",
                )
            ),
            file=sys.stderr,
        )
        return 125
    return compile_call(argv)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
