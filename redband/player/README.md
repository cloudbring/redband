# Redband player

Run a local MP4 proxy or export in a native SDL window. The editor can launch this binary by setting `REDBAND_PLAYER` to its absolute path. Playback runs in its own process. Edits remain in the project, and changing a clip requires a new proxy or export.

## Build and play

Use Blood 0.0.24, Clang, SDL2 development libraries, and `ffmpeg` and `ffprobe` on PATH. The standalone workspace targets x86-64 Linux and Apple Silicon macOS. The macOS link searches /opt/homebrew/lib. Run from this directory.

```sh
export PATH="$HOME/.blood/bin:$PATH"
./build.sh
export REDBAND_PLAYER="$PWD/rb-player"
./rb-player /path/to/export.mp4
./rb-player /path/to/export.mp4 --seek 120 --paused
./rb-player /path/to/export.mp4 --seek 120 --frames 24 --jump 12 --trace
```

The build checks, lints, tests and builds the player. Pass an absolute output filename to `build.sh` to install elsewhere. Frame numbers start at zero. The second example holds frame 120. The third starts at frame 120, plays 24 frames, then jumps back to 12 for another 24. Repeat `--jump` to exercise more seeks. Each segment stops at the file boundary. Without a count playback runs to the end. Space pauses or resumes. Comma steps back one frame and period steps forward one frame. Both hold the selected frame until you resume. Left and right jump roughly one second and resume. Escape and closing the window stop playback.

Use constant-rate footage with known frame count, zero-based tracks, and audio covering the video duration. The player uses the first video and first audio stream. A silent movie gets a silent sample clock. The metadata check requires matching reported and average frame rates, 1–120 fps, a denominator up to 10,000 and at most 100 million frames. This check cannot detect every variable-rate file. The input must be a regular local file. FFmpeg receives an argument vector, an explicit file protocol and the MOV/MP4 demuxer. No shell, URL resolution or provider is involved.

## Clock and queues

Two FFmpeg children stream a letterboxed 320×180 RGBA preview and 48 kHz signed 16-bit stereo. The Blood loop reads their pipes in batches, services input and queues only the audio covered by complete pictures. The clock is the number of stereo sample pairs submitted less the number left in SDL. A seek uses the absolute sample boundaries of the original clip. This keeps fractional frame rates aligned even when adjacent video frames contain different sample counts. Seeking pauses and clears SDL, discards both buffers and reaps the children before the new position can play.

The player first prepares up to three frames. It requests an SDL audio period of 1,024 stereo samples at 24 fps, 512 at 30–60 fps and 256 above 60 fps. At most eight pictures are ready at once. At 24 fps that is 1,843,200 bytes of active pixels and up to 64,000 bytes queued in SDL. A staging buffer retains consumed bytes for at most another window before compaction, with room for a partial pipe read. The decoder processes, compressed input indexes, kernel pipes, SDL, texture and allocator have separate costs. No full-length raw media is kept in memory or written to disk.

The output separates audio priming from decode-to-present time. A jump includes teardown of the previous segment. `--trace` reports CRC32 of the first presented picture and first frame of PCM per segment. The final line includes shown and skipped frames, gaps over two frame periods, audio underruns, maximum SDL queue offset at presentation, and queue high-water marks. A manual close exits early. Device, file and decode failures return a nonzero status.

## Offline tests

Use Python 3.9+ and FFmpeg with lavfi, libx264 and AAC. Use a new output directory. The editable variant needs a built Redband engine and Bloodshot. It ingests two moving video files and two independent WAVs, adds four clips through the engine CLI, exports the timeline and audits every frame. Supply absolute paths to the tools.

```sh
out=$(mktemp -d)
export REDBAND_SHOT=/absolute/path/to/bloodshot
python3 tests/project.py /absolute/path/to/rb "$out/project"
movie="$out/project/exports/sync.mp4"
python3 tests/check.py ./rb-player "$movie" --full
```

On headless Linux prefix the last command with `tests/linux.sh`. This starts private D-Bus, Xvfb and PulseAudio instances with a 48 kHz null sink and software drawing. On macOS run in a logged-in desktop session. The tests open a window and the tones can be audible.

For a standalone check without the editor or Bloodshot, build the equivalent moving pictures and gated tones directly into a 640×360 proxy. The default duration is 600 seconds. The shorter smoke test below takes five seconds of media.

```sh
out=$(mktemp -d)
tests/fixture.sh "$out/short.mp4" 5
tests/linux.sh python3 tests/check.py ./rb-player "$out/short.mp4" --seconds 5 --full
```

The driver checks invalid files and ranges, compares 21 seek positions with continuous decode, checks sample-accurate 30000/1001 fps jumps, reports 20 warm seek times and verifies the flash and tone pattern for every frame. It reads the long cut incrementally. `--full` also plays the file end to end in real time and samples player and decoder RSS every five seconds. The gate permits no skips, stalls or queue underruns and at most one frame of queue lag. The SDL queue measures when the device requests audio. It cannot measure downstream speaker or monitor latency.

On Linux, test the actual displayed RGB values and keyboard controls on a separate Xvfb display. This needs libXtst and xwininfo. Supply the 16:9 fixture or editable export above.

```sh
tests/linux.sh python3 tests/scrub.py ./rb-player "$movie"
```

The display test checks paused frames on both sides of a flash transition against an uninterrupted FFmpeg decode. It samples pixels in the SDL window and exercises single-frame steps, one-second jumps, pause and exit.

Add `--sync` to the last command to measure the sound output against the visible picture. Use the long fixture and install `parec`. This plays 13 seconds and compares the first five flash onsets in Xvfb with the matching channels in the PulseAudio null sink monitor. The test checks a one-frame threshold with 2 ms audio blocks and roughly 3 ms display polling. The measured offset includes capture and scheduling latency.
