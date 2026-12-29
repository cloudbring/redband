#!/bin/sh
# Private X server and 48 kHz stereo null sink. Leave desktop audio alone.
set -eu
if [ -z "${RB_PRIVATE_BUS:-}" ]; then
    exec dbus-run-session -- env RB_PRIVATE_BUS=1 "$0" "$@"
fi
d=$(mktemp -d)
export PULSE_STATE_PATH=$d PULSE_RUNTIME_PATH=$d PULSE_SERVER=unix:$d/native
pulseaudio -n --daemonize=no --use-pid-file=no --exit-idle-time=-1 \
    -L "module-native-protocol-unix socket=$d/native" \
    -L "module-null-sink sink_name=redband rate=48000 channels=2" >"$d/pulse.log" 2>&1 &
pulse=$!
Xvfb -extension GLX -displayfd 3 -screen 0 1024x768x24 -nolisten tcp 3>"$d/display" &
display=$!
trap 'kill "$pulse" "$display" 2>/dev/null || true; wait || true; rm -rf "$d"' EXIT
sleep 2
if ! kill -0 "$pulse" || ! kill -0 "$display"; then cat "$d/pulse.log" >&2; exit 1; fi
export REDBAND_XVFB=disposable DISPLAY=":$(cat "$d/display")"
export SDL_AUDIODRIVER=pulseaudio SDL_RENDER_DRIVER=software SDL_VIDEODRIVER=x11
"$@"
