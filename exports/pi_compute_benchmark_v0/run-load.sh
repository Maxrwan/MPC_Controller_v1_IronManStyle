#!/bin/sh
set -eu
LOAD_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
LOAD_IMAGE=apex-pi-compute:pi5-load-01-v1
for ARG in "$@"; do
    case "$ARG" in --output|--output=*) printf 'The launcher owns the results path.\n' >&2; exit 2 ;; esac
done
if command -v sha256sum >/dev/null 2>&1; then
    LOAD_HASH=$(sha256sum "$LOAD_ROOT/load_identity.json" | awk '{print $1}')
else
    LOAD_HASH=$(shasum -a 256 "$LOAD_ROOT/load_identity.json" | awk '{print $1}')
fi
IMAGE_HASH=$(docker image inspect "$LOAD_IMAGE" --format '{{index .Config.Labels "apex.load.identity"}}')
if [ "$LOAD_HASH" != "$IMAGE_HASH" ]; then
    printf 'Load image does not match this package. Load the matching versioned image archive.\n' >&2
    exit 2
fi
IMAGE_ID=$(docker image inspect "$LOAD_IMAGE" --format '{{.Id}}')
mkdir -p "$LOAD_ROOT/results"
LOAD_RUN=$(mktemp -d "$LOAD_ROOT/results/load-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
LOAD_CONTAINER=apex-pi5-load-$$
{
    date -u
    uname -a
    cat /etc/os-release 2>/dev/null || true
    cat /proc/device-tree/model 2>/dev/null || true
    cat /proc/cpuinfo 2>/dev/null || true
    for VALUE in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
        [ ! -r "$VALUE" ] || { printf '\n%s\n' "$VALUE"; cat "$VALUE"; }
    done
    docker image inspect "$LOAD_IMAGE" --format 'image_id={{.Id}} platform={{.Os}}/{{.Architecture}}'
} > "$LOAD_RUN/host.txt" 2>&1
"$LOAD_ROOT/load-host-telemetry.sh" "$LOAD_RUN" &
HOST_MONITOR=$!
cleanup() {
    kill "$HOST_MONITOR" 2>/dev/null || true
    wait "$HOST_MONITOR" 2>/dev/null || true
}
trap cleanup EXIT
printf 'PI5-LOAD-01 results: %s\nContainer: %s\n' "$LOAD_RUN" "$LOAD_CONTAINER"
docker run --rm --init --name "$LOAD_CONTAINER" --cidfile "$LOAD_RUN/container.cid" \
    --platform linux/arm64 --network none --read-only --stop-timeout 8 \
    --user "$(id -u):$(id -g)" \
    --env "APEX_LOAD_IDENTITY=$LOAD_HASH" --env "APEX_LOAD_IMAGE_ID=$IMAGE_ID" \
    --env "APEX_LOAD_IMAGE_TAG=$LOAD_IMAGE" \
    --mount "type=bind,src=$LOAD_ROOT/results,dst=/opt/benchmark/results" \
    "$LOAD_IMAGE" --output "results/$(basename "$LOAD_RUN")" "$@" &
DOCKER_PID=$!
interrupted() {
    docker kill --signal=SIGINT "$LOAD_CONTAINER" >/dev/null 2>&1 || true
    wait "$DOCKER_PID" 2>/dev/null || true
    exit 130
}
trap interrupted INT TERM
if wait "$DOCKER_PID"; then STATUS=0; else STATUS=$?; fi
printf 'Load run ended with exit %s. Keep the entire results folder.\n' "$STATUS"
exit "$STATUS"
