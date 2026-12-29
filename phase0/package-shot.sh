#!/bin/sh
# Use a disposable upstream checkout. The upstream build stamps its own sources.
set -eu
out=${1:?Supply an absolute path to a new shot executable}
case "$out" in /*) ;; *) exit 2 ;; esac
test ! -e "$out"
case "$(uname -sm)" in
    'Linux x86_64') target=linux-x64 ;;
    'Darwin arm64') target=macos-arm64 ;;
    *) exit 2 ;;
esac
repo=$(mktemp -d)
trap 'rm -rf "$repo"' EXIT
git -C "$repo" init -q
git -C "$repo" fetch --depth 1 https://github.com/anomalyco/bloodshot.git c5612c0df46951f28f5bdbe543177db1345400e1
git -C "$repo" checkout -q --detach FETCH_HEAD
cd "$repo"
bash scripts/package-cli.sh --target "$target" --version 0.1.1-c5612c0 --out "$out"
