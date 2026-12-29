#!/bin/sh
# Offline acceptance suite. All generated material lives in temporary projects.
set -eu
cd "$(dirname "$0")/.."
export RB=${1:?Use an absolute path to the packaged rb}
export REDBAND_SHOT="$(dirname "$RB")/bloodshot"
export RB_RENDER_HD=1
export PYTHONDONTWRITEBYTECODE=1
unset DISPLAY WAYLAND_DISPLAY REDBAND_PERSONAL
(cd contracts && blood check && blood test && blood lint)
node --test tests/semantics.test.js
for test in project dialogue graph render transport author; do python3 "tests/$test.py" "$RB"; done
