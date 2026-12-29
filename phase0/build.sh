#!/bin/sh
# Stage a new workspace so the optional Darwin dependency stays out of the repo.
set -eu
cd "$(dirname "$0")"
out=${1:?Supply an empty output directory using an absolute path}
case "$out" in /*) ;; *) exit 2 ;; esac
case "$(blood version)" in "blood 0.0.24 "*) ;; *) echo "Expected Blood 0.0.24" >&2; exit 1 ;; esac
mkdir "$out/src" "$out/runtime"
cp -R engine native player workspace.blood "$out/src"
for tool in ffmpeg ffprobe; do ln -s "$(command -v "$tool")" "$out/runtime/$tool"; done
cd "$out/src"
case "$(uname -sm)" in
    'Linux x86_64') package=native/linux; entry=probe.main ;;
    'Darwin arm64')
        package=native/mac; entry=apple.main
        blood_src=${BLOOD_SRC:?Set BLOOD_SRC to a Blood v0.0.24 source checkout}
        test "$(git -C "$blood_src" rev-parse HEAD)" = 41b020de0f8213cccfbd1d538d937ca0eb4b9c1a
        mkdir -p pkg/ui
        cp -R "$blood_src/pkg/ui/desktop" pkg/ui/
        sed -i '' 's@"native/linux"@"native/mac", "pkg/ui/desktop"@' workspace.blood
        ;;
    *) echo "Expected Apple Silicon or x86-64 Linux" >&2; exit 1 ;;
esac
for part in engine player "$package"; do
    blood check "$part"
    blood lint "$part"
done
blood test player
blood build redband.main -o "$out/redband"
blood build player.main -o "$out/play"
blood build "$entry" -o "$out/native-probe"
