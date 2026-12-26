#!/bin/sh
# Build the pinned SlipX derivative in a fresh, independent HF environment.
set -eu
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "Usage: $0 NEW_BUILD_DIRECTORY [LOCAL_SLIPX_GIT_CHECKOUT]" >&2
    exit 2
fi
hf_source=${2:-https://github.com/ibrahimsel/slipx.git}
hf_revision=468490f5cf46386ad9fce463336deedd559b6912
hf_here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
mkdir "$1"
hf_build=$(CDPATH='' cd -- "$1" && pwd)

git init -q "$hf_build/git"
git -C "$hf_build/git" -c advice.detachedHead=false fetch -q --depth=1 "$hf_source" "$hf_revision"
test "$(git -C "$hf_build/git" rev-parse FETCH_HEAD)" = "$hf_revision"
git -C "$hf_build/git" archive --format=tar "$hf_revision" > "$hf_build/source.tar"
printf '%s  %s\n' d6c4280abf017daac911c42559f519f5c49c2718e9a7806f32c7d769b67a1678 "$hf_build/source.tar" | shasum -a 256 -c
mkdir "$hf_build/source"
tar -xf "$hf_build/source.tar" -C "$hf_build/source"
(
    cd "$hf_build/source"
    shasum -a 256 -c "$hf_here/upstream/reference.sha256"
    GIT_CEILING_DIRECTORIES="$hf_build" git apply --check "$hf_here/upstream/apex-l2.patch"
    GIT_CEILING_DIRECTORIES="$hf_build" git apply "$hf_here/upstream/apex-l2.patch"
)
uv venv --python 3.12.14 "$hf_build/venv"
hf_python="$hf_build/venv/bin/python"
uv pip install --python "$hf_python" -r "$hf_here/requirements.txt"
uv build --python "$hf_python" --no-build-isolation --wheel --out-dir "$hf_build/wheels" "$hf_build/source"
uv pip install --python "$hf_python" --no-deps "$hf_build"/wheels/slipx-*.whl
(
    printf 'SlipX revision %s\n' "$hf_revision"
    uname -srm
    c++ --version
    cmake --version
    "$hf_python" --version
    uv pip freeze --python "$hf_python"
    shasum -a 256 "$hf_build"/wheels/slipx-*.whl "$hf_here/upstream/apex-l2.patch"
) > "$hf_build/build.txt"
"$hf_python" -c 'import slipx; assert slipx.__version__ == "0.3.0"; assert hasattr(slipx.DriveInput, "apex_force_mode")'
printf 'HF interpreter: %s\n' "$hf_python"
