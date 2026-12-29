#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "$(blood version)" in "blood 0.0.24 "*) ;; *) echo "Expected Blood 0.0.24" >&2; exit 1 ;; esac
case "$(uname -sm)" in "Linux x86_64"|"Darwin arm64") ;; *) echo "Expected x86-64 Linux or Apple Silicon." >&2; exit 1 ;; esac
bin=${1:-"$PWD/rb-player"}
case "$bin" in /*) ;; *) echo "Use an absolute output path." >&2; exit 2 ;; esac
blood check src
blood lint src
blood test src
blood build player.main -o "$bin"
