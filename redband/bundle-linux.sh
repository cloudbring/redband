#!/bin/sh
# Only the native Bloodshot executable needs the separate WebGPU and FFmpeg
# ABI libraries. Keep them out of the editor, system curl and external tools.
set -eu
out=$1
mkdir "$out/lib"
if ! ldd "$out/bloodshot" > "$out/libraries.txt" 2>&1; then
    grep -Eq 'not a dynamic executable|statically linked' "$out/libraries.txt" || exit 1
    exit 0
fi
if grep -q 'not found' "$out/libraries.txt"; then cat "$out/libraries.txt" >&2; exit 1; fi
awk '$2 == "=>" && $3 ~ /^\// && $3 !~ /^\/(usr\/)?lib(64)?\// {print $1, $3}' "$out/libraries.txt" |
while read -r name file; do
    cp -L "$file" "$out/lib/$name"
done
if [ -n "$(ls -A "$out/lib")" ]; then
    mv "$out/bloodshot" "$out/shot-bin"
    cat > "$out/bloodshot" <<'LAUNCH'
#!/bin/sh
set -eu
dir=$(CDPATH='' cd "${0%/*}" && pwd)
export LD_LIBRARY_PATH="$dir/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$dir/shot-bin" "$@"
LAUNCH
    chmod +x "$out/bloodshot"
fi
