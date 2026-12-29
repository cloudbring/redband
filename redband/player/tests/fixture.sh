#!/bin/sh
# Two moving videos and two independently gated tones. Each half flashes white
# for the same 6 frames that its channel sounds, once every five seconds.
set -eu
seconds=${2:-600}
ffmpeg -nostdin -v error \
    -f lavfi -i "testsrc2=size=320x360:rate=24:duration=$seconds" \
    -f lavfi -i "testsrc=size=320x360:rate=24:duration=$seconds" \
    -f lavfi -i "sine=frequency=440:sample_rate=48000:duration=$seconds" \
    -f lavfi -i "sine=frequency=880:sample_rate=48000:duration=$seconds" \
    -filter_complex "[0:v]drawbox=c=white:t=fill:enable='lt(mod(n,120),6)'[l];
        [1:v]drawbox=c=white:t=fill:enable='between(mod(n,120),48,53)'[r];
        [l][r]hstack[v];
        [2:a]aeval='val(0)*lt(mod(n,240000),12000)',aformat=channel_layouts=mono[a];
        [3:a]aeval='val(0)*between(mod(n,240000),96000,107999)',aformat=channel_layouts=mono[b];
        [a][b]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR[s]" \
    -map '[v]' -map '[s]' -c:v libx264 -threads 4 -preset veryfast -crf 24 \
    -g 24 -pix_fmt yuv420p -c:a aac -ar 48000 -movflags +faststart -n "${1:?new output.mp4}"
