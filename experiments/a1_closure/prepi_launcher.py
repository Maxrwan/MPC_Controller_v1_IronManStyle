"""Single-command entry point for the future native Pi comparison."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATHS = [str(ROOT), str(ROOT / "src"), str(ROOT / "scripts")]
os.environ["PYTHONPATH"] = os.pathsep.join(SCRIPT_PATHS)
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True
for key in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[key] = "1"
sys.path[:0] = SCRIPT_PATHS

if __name__ == "__main__":
    from experiments.a1_closure.prepi_target import main

    raise SystemExit(main())
