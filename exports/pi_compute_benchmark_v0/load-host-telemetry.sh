#!/bin/sh
# Read-only host firmware telemetry; fixed-size atomic snapshot every five seconds.
set -eu
TELEMETRY_ROOT=$1
SLEEP_PID=
cleanup() {
    [ -z "$SLEEP_PID" ] || kill "$SLEEP_PID" 2>/dev/null || true
    exit 0
}
trap cleanup INT TERM
while :; do
    THROTTLED=null
    if command -v vcgencmd >/dev/null 2>&1; then
        FLAGS=$(vcgencmd get_throttled 2>/dev/null | sed -n 's/^throttled=\(0x[0-9a-fA-F]*\)$/\1/p')
        [ -z "$FLAGS" ] || THROTTLED="\"$FLAGS\""
    fi
    printf '{"unix_s":%s,"throttled":%s}\n' "$(date +%s)" "$THROTTLED" > "$TELEMETRY_ROOT/host-telemetry.json.tmp"
    mv "$TELEMETRY_ROOT/host-telemetry.json.tmp" "$TELEMETRY_ROOT/host-telemetry.json"
    sleep 5 &
    SLEEP_PID=$!
    wait "$SLEEP_PID" || true
    SLEEP_PID=
done
