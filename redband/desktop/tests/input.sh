#!/bin/sh
set -eu
cd "$(dirname "$0")"
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
xvfb-run -a -s '-screen 0 1400x960x24 -extension GLX' \
    env REDBAND_XVFB=disposable SDL_RENDER_DRIVER=software SDL_AUDIODRIVER=dummy PYTHONDONTWRITEBYTECODE=1 \
    python3 input.py "$temp"
