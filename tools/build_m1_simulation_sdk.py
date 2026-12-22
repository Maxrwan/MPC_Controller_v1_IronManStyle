"""Reproduce the SDK archive from a committed Control SDK source revision."""

import argparse
import hashlib
import pathlib
import subprocess
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[1]
SDK = "tools/m1_simulation_sdk/"
FROZEN = "11ee315b0653213df494230d1fab8b28829b5550"
WHEEL = "apex_control-1.0.1-py3-none-any.whl"
WHEEL_PATH = f"docs/m1_consolidation/recovery/{WHEEL}"
WHEEL_HASH = "d35ca660b98db82189dc3f95b0d0249ffd084b08c3fe597e543fcb05e61b9529"


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=pathlib.Path)
    parser.add_argument("--revision", default="HEAD")
    args = parser.parse_args()
    revision = git("rev-parse", args.revision).decode().strip()
    subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", FROZEN, revision],
                   check=True)
    tree = git("ls-tree", "-r", "--name-only", revision, "--", SDK).decode().splitlines()
    members = {path.removeprefix(SDK): git("show", f"{revision}:{path}") for path in tree}
    required = {"apex_sim.py", "composition.json", "README.md", "verify.py", "example.py", "install.sh"}
    if not required <= members.keys():
        parser.error("selected revision does not contain a complete SDK")
    wheel = git("show", f"{FROZEN}:{WHEEL_PATH}")
    if hashlib.sha256(wheel).hexdigest() != WHEEL_HASH:
        raise ValueError("The original wheel differs")
    members[f"wheels/{WHEEL}"] = wheel
    members["SDK_SOURCE_REVISION"] = (revision + "\n").encode()
    members["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(members.items())
    ).encode()
    with zipfile.ZipFile(args.archive, "x", zipfile.ZIP_DEFLATED) as out:
        for name, data in sorted(members.items()):
            info = zipfile.ZipInfo(f"APEX_M1_Simulation_SDK/{name}")
            info.external_attr = (0o100755 if name == "install.sh" else 0o100644) << 16
            out.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    print(f"{hashlib.sha256(args.archive.read_bytes()).hexdigest()}  {args.archive}")


if __name__ == "__main__":
    main()
