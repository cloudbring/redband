#!/bin/sh
# Build a relocatable tools directory for a host with the native dependencies.
set -eu
cd "$(dirname "$0")"
out=${1:?Use an absolute path to a new directory}
case "$out" in /*) ;; *) exit 2 ;; esac
case "$(blood version)" in "blood 0.0.24 "*) ;; *) echo "Expected Blood 0.0.24" >&2; exit 1 ;; esac
mkdir "$out"
for tool in ffmpeg ffprobe; do command -v "$tool" >/dev/null; done
blood check core
blood lint core
blood test core
blood build rb.main -o "$out/engine"
sh desktop/build.sh "$out/desktop"
sh player/build.sh "$out/rb-player"
if [ "$(uname -s)" = Darwin ]; then python3 bundle-mac.py "$out"; fi
if [ -n "${REDBAND_SHOT:-}" ]; then
    cp "$REDBAND_SHOT" "$out/bloodshot"
else
    sh ../phase0/package-shot.sh "$out/bloodshot"
fi
if [ "$(uname -s)" = Linux ]; then sh bundle-linux.sh "$out"; fi
cat > "$out/rb" <<'LAUNCH'
#!/bin/sh
set -eu
dir=$(CDPATH='' cd "${0%/*}" && pwd)
export REDBAND_BIN="$dir/engine" REDBAND_SHOT="$dir/bloodshot" REDBAND_PLAYER="$dir/rb-player"
case "${1:-}" in
    desktop) shift; exec "$dir/desktop" "$@" ;;
    player) shift; exec "$dir/rb-player" "$@" ;;
    *) exec "$dir/engine" "$@" ;;
esac
LAUNCH
chmod +x "$out/rb"
{
    uname -sm
    blood version
    "$out/bloodshot" --version
    ffmpeg -version | head -n 1
    case "$(uname -s)" in
        Darwin) otool -L "$out/desktop" "$out/rb-player" ;;
        Linux) ldd "$out/desktop"; ldd "$out/rb-player" ;;
    esac
} > "$out/build.txt"
"$out/rb" capabilities > "$out/commands.json"
