#!/bin/sh
set -eu
ffmpeg -v error -y -i export.mp4 -map 0:v -pix_fmt rgba -f rawvideo preview.rgba \
  -map 0:a -ar 48000 -ac 1 -f s16le preview.pcm
