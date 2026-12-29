# Runtime only. Mount a built package and the offline tests, never a user project.
FROM debian:13-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl ffmpeg fonts-dejavu-core libgtk-3-0t64 libsdl2-2.0-0 \
    libopengl0 libvulkan1 libxtst6 mesa-vulkan-drivers python3 xauth xvfb \
    && rm -rf /var/lib/apt/lists/*
ENV HOME=/tmp REDBAND_BIN=/tools/engine REDBAND_SHOT=/tools/bloodshot REDBAND_DESKTOP=/tools/desktop REDBAND_PLAYER=/tools/rb-player PYTHONDONTWRITEBYTECODE=1
USER 65534:65534
CMD ["sh", "-ec", "python3 /tests/author.py /tools/rb && sh /desktop/input.sh"]
