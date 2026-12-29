#!/bin/sh
set -eu
cd "$(dirname "$0")"
bin=${1:?Supply the absolute output path for redband-desktop}
case "$bin" in /*) ;; *) echo 'Expected an absolute path' >&2; exit 2 ;; esac
case "$(blood version)" in "blood 0.0.24 "*) ;; *) echo "Expected Blood 0.0.24" >&2; exit 1 ;; esac
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp -R app workspace.blood "$work/"
# A standalone UI package keeps the display stack out of the engine binary.
sed -e 's/^namespace rb$/namespace desk/' -e '/^test /,/^}/d' ../core/document.blood > "$work/app/document.blood"
case "$(uname -sm)" in
    "Linux x86_64") cp linux.blood "$work/app/picker.blood" ;;
    "Darwin arm64") cp mac.blood "$work/app/picker.blood" ;;
    *) echo 'Expected Apple Silicon or x86-64 Linux.' >&2; exit 2 ;;
esac
cd "$work"
blood check app
blood lint app
blood test app
blood build desk.main -o "$bin"
