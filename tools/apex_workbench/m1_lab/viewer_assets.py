"""Compose the unified viewer without changing the source-bound V2 viewer."""

from pathlib import Path
from shutil import copytree
from subprocess import PIPE, run
from tempfile import TemporaryDirectory

from ..lap.ui_theme import ASSETS
from .sandbox import LAB


def build():
    directory = TemporaryDirectory(prefix="apex-wb-w1-viewer-")
    try:
        output = Path(directory.name)
        copytree(ASSETS, output, dirs_exist_ok=True)
        result = run(
            ["/usr/bin/patch", "-p1", "--fuzz=0", "--batch"],
            cwd=output,
            input=(LAB / "viewer.patch").read_bytes(),
            stdout=PIPE,
            stderr=PIPE,
            check=False,
        )
        if result.returncode or b"offset" in result.stdout:
            raise ValueError("Unified viewer no longer matches the reviewed V2 asset layout")
        return directory
    except BaseException:
        directory.cleanup()
        raise
