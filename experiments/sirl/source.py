"""Small source-pinned runtime export and import authority, without numerical imports."""

import hashlib
import importlib.abc
import importlib.machinery
import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

from .config import SOURCE


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export(root, destination):
    destination = Path(destination)
    if destination.exists():
        verify(destination)
        return
    archive = subprocess.check_output(
        ["git", "archive", SOURCE, "src", "scripts", "configs", "pyproject.toml", "uv.lock"],
        cwd=root,
    )
    destination.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(archive)) as stream:
        stream.extractall(destination, filter="data")
    hashes = {
        str(p.relative_to(destination)): sha(p) for p in destination.rglob("*") if p.is_file()
    }
    (destination / "source.json").write_text(json.dumps(dict(revision=SOURCE, hashes=hashes)))


def verify(runtime):
    runtime = Path(runtime).resolve()
    record = json.loads((runtime / "source.json").read_text())
    if record["revision"] != SOURCE:
        raise ValueError("Wrong controller source")
    actual = {str(p.relative_to(runtime)) for p in runtime.rglob("*") if p.is_file()}
    if actual != set(record["hashes"]) | {"source.json"}:
        raise ValueError("Uninventoried runtime file")
    for name, expected in record["hashes"].items():
        if sha(runtime / name) != expected:
            raise ValueError("Frozen runtime modified: " + name)
    return record


class FrozenImports(importlib.abc.MetaPathFinder):
    prefixes = {"apex", "task007d", "task007dcx", "threading_study"}

    def __init__(self, runtime):
        self.runtime = Path(runtime).resolve()
        self.record = verify(runtime)
        self.prefixes = self.prefixes | {
            Path(name.split("/")[1]).stem
            for name in self.record["hashes"]
            if name.startswith("scripts/") and len(name.split("/")) >= 2
        }

    def check(self, path):
        path = Path(path).resolve()
        if not path.is_relative_to(self.runtime):
            raise ImportError("Scientific import escaped accepted runtime: " + str(path))
        name = str(path.relative_to(self.runtime))
        if sha(path) != self.record["hashes"].get(name):
            raise ImportError("Scientific import hash mismatch: " + name)

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] not in self.prefixes:
            return None
        search = (
            [str(self.runtime / "src"), str(self.runtime / "scripts")]
            if path is None
            else list(path)
        )
        if any(not Path(p).resolve().is_relative_to(self.runtime) for p in search):
            raise ImportError("Scientific package path escaped the runtime")
        spec = importlib.machinery.PathFinder.find_spec(fullname, search)
        if spec is None:
            raise ImportError("Ambiguous scientific import: " + fullname)
        if spec.origin is None:
            locations = [Path(p).resolve() for p in spec.submodule_search_locations or []]
            if len(locations) != 1 or not locations[0].is_relative_to(self.runtime):
                raise ImportError("Scientific namespace escaped the runtime")
            # A dynamic NamespacePath could acquire a second checkout after admission.
            spec.submodule_search_locations = [str(locations[0])]
        else:
            self.check(spec.origin)
        return spec

    def audit(self):
        loaded = {}
        for name, module in list(sys.modules.items()):
            if name.split(".")[0] in self.prefixes:
                if module.__file__ is not None:
                    self.check(module.__file__)
                    loaded[name] = dict(path=module.__file__, sha256=sha(module.__file__))
                else:
                    locations = [Path(p).resolve() for p in module.__path__]
                    if len(locations) != 1 or not locations[0].is_relative_to(self.runtime):
                        raise ImportError("Scientific namespace escaped the runtime")
                    loaded[name] = dict(namespace_paths=[str(p) for p in locations])
        verify(self.runtime)
        return loaded


def bootstrap(runtime):
    if any(name.split(".")[0] in FrozenImports.prefixes for name in sys.modules):
        raise ImportError("Scientific imports occurred before isolation")
    runtime = Path(runtime).resolve()
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(runtime / "src"), str(runtime / "scripts")]
    guard = FrozenImports(runtime)
    sys.meta_path.insert(0, guard)
    from threading_study.config import configure_accelerate

    native = configure_accelerate(1)
    return guard, native
