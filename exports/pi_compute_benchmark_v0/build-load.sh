#!/bin/sh
set -eu
BUILD_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$BUILD_ROOT"
# Restore the existing immutable archive only when v0 is absent. Never rebuild v0.
if ! docker image inspect apex-pi-compute:v0 >/dev/null 2>&1; then
    if [ ! -f results/apex-pi-compute-v0-arm64.tar.gz ]; then
        printf 'Load the original v0 ARM64 archive first; it will not be rebuilt.\n' >&2
        exit 2
    fi
    docker load --input results/apex-pi-compute-v0-arm64.tar.gz
fi
BASE_ID=$(docker image inspect apex-pi-compute:v0 --format '{{.Id}}')
case "$BASE_ID" in
    sha256:c0bc422a682ff7556e61f0d6199f8148679deb98d58bd601b21a640aab6987b3|sha256:cc975412979a3bac1555f22d6c3df7410d67c3e3f209f399b21ca5c4cd5869f0) ;;
    *) printf 'Existing v0 image identity differs. Preserving it and stopping.\n' >&2; exit 2 ;;
esac
if command -v sha256sum >/dev/null 2>&1; then
    BUILD_HASH=$(sha256sum load_identity.json | awk '{print $1}')
else
    BUILD_HASH=$(shasum -a 256 load_identity.json | awk '{print $1}')
fi
docker buildx build --platform linux/arm64 --load -f Dockerfile.load \
    --build-arg "LOAD_IDENTITY_SHA256=$BUILD_HASH" -t apex-pi-compute:pi5-load-01-v1 .
