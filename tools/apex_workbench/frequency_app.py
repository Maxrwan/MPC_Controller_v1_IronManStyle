"""Explicit isolated study entrypoint; reuse the existing V2 engineering workflow."""

import os
import runpy
from pathlib import Path

os.environ["APEX_FREQUENCY_STUDY"] = "1"
runpy.run_path(str(Path(__file__).parent / "lap/app.py"), run_name="__main__")
