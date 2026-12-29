# Redband Phase 0

[Results and release decision](../docs/redband/phase0.md) · [Plan](../docs/redband/README.md) · [Milestone](https://github.com/cloudbring/redband/milestone/1)

This is a disposable feasibility experiment for a fixed 320×180, 24 fps cut. New application code is Blood. Python, shell and Node drive offline fixtures and check the results. An optional Swift test driver exercises the macOS picker through Accessibility. Fil remains unchanged. Keep each run in a new private directory. The probes write files, replace exports and operate only on this trusted fixture.

## Build

Use Apple Silicon macOS with Xcode or x86-64 Linux with Clang. Install [Blood 0.0.24](https://github.com/anomalyco/blood/releases/tag/v0.0.24), SDL2, Git, Node 24+, Python 3.9+, OpenSSL with `req -addext`, FFmpeg with libx264 and ffprobe. Linux also needs GTK3, libcurl and their development files. For the picker, run a session bus with xdg-desktop-portal and a FileChooser backend. Use a logged-in desktop session for the macOS picker and Keychain check.

The [Bloodshot build](https://github.com/anomalyco/bloodshot/blob/c5612c0df46951f28f5bdbe543177db1345400e1/.github/workflows/release.yml) separately downloads Blood 0.0.23. On Linux install the libraries in that workflow, set `WGPU_HOME` to the wgpu-native 29 prefix and make the FFmpeg development headers and libraries visible to Clang. We used Clang 21, FFmpeg 9.0.2, a separate wgpu-native prefix, libexif and GLU. The standalone binary still needs its linked libraries and the ffmpeg and ffprobe commands. This builds a test runtime, without distributing codecs or signing an installer.

From the repository root on each machine, with the compilers on PATH, run the following.

```sh
set -eu
export PATH="$HOME/.blood/bin:$PATH"
out=$(mktemp -d)
if [ "$(uname)" = Darwin ]; then
    export PATH="/opt/homebrew/bin:$PATH"
    export BLOOD_SRC="$out/blood"
    git clone --depth=1 -b v0.0.24 https://github.com/anomalyco/blood.git "$BLOOD_SRC"
fi
./phase0/build.sh "$out"
./phase0/package-shot.sh "$out/shot"
tests="$PWD/phase0/tests"
mkdir "$out/project"
cd "$out/project"
"$tests/run.sh" new
```

The driver compares a one-second split inside a two-second audio fade with Fil's real gain envelope, undoes the split and replays it. It builds two synthetic shots, a masked title and a tone change. The engine builds the group image, FFmpeg encodes the inputs and Bloodshot splits, saves, previews and renders the layered project. Only ffmpeg and ffprobe are on the renderer's runtime PATH. The driver checks the BGRA preview **before** asking for the next frame, decodes every exported frame, checks sound on both sides of the cut and tests cache reuse across processes.

The HTTPS fixture uses port 18443 on loopback, creates a fresh certificate in a temporary directory and never installs it. Linux reads a test credential from stdin. macOS launches a temporary ad hoc signed app to set, retrieve and remove a synthetic Keychain item. No provider or paid call is involved.

## Play and pick

From the project directory, run the following on a machine with a display and audio output.

```sh
python3 "$tests/playback.py"
```

The native SDL2 window plays the decoded movie, seeks from six seconds to frame 12, resumes and exits at the end. The test requires the scripted seek, no drops or stalls, and at most one frame of queue lag. The player reports the wait for the first silent audio buffer as `prime_us` and times the seek through presentation as `seek_us`. Run `../play manual` to skip the scripted seek. Left and right seek by one second.

For a hardware run on Linux, select the intended device before starting the player. For example, use `SDL_AUDIODRIVER=alsa AUDIODEV=plughw:1,0 python3 "$tests/playback.py"` if card 1, device 0 is the correct output. Check `/proc/asound/card1/pcm0p/sub0/status` during playback for a running stream and advancing hardware pointer. A virtual sink can test startup separately.

Choose the project's `card.png` using `GTK_USE_PORTAL=1 ../native-probe pick` on Linux or `../native-probe pick` on macOS. On an unlocked Mac with Accessibility already available, `swift "$tests/picker.swift"` launches the same probe, selects the file and presses Open. The test driver requires an English panel already in list view. It only targets the child process it launches. The Blood probe checks the chosen path and file bytes in both manual and automated runs on macOS.

The engine works independently without a desktop. Bloodshot can still require a graphics backend for headless tests.

## Inspect

```sh
../redband raw frame 12 > ../redband-example.rgba
../redband describe group 12 > ../redband-example.packet
../redband serve "$PWD/engine.sock"
```

Use a fresh socket name inside a private directory. Stop the worker with Ctrl-C. Each connection takes one newline-terminated UTF-8 command of the form `raw|describe frame|base|group|layer|node 0..239`. Read until EOF. An invalid request returns no bytes. Raw output is 230,400 bytes of row-major straight RGBA8. Described output prepends one compact JSON line. Prefix an entry in `inputs` with `raw ` or `describe ` to follow it. The operation and input list are deterministic even on a cache hit. Files in `cache/` are keyed by the input digest, fixture version, resource and frame. Restart the worker after changing an input.

The single-client worker assumes a trusted, immutable fixture and a local cache. It has no eviction policy, range queries or concurrent editor. The fixed audio commands `audio original`, `audio split` and `audio undo` rebuild the probe envelope from the original PCM. The recovery test kills a separate worker after its simulated provider accepts a key. Reuse of that key relies on the provider's idempotency guarantee.

## Transfer

Copy only these entries into a fresh project directory beside the destination binaries. Keep the same relative paths. For example, create an archive in the current disposable output directory.

```sh
tar czf ../cut.tar.gz first.rgba second.rgba title.rgba mask.gray tone.pcm audio.pcm \
  cache input.mp4 card.png overlay.json
```

On the destination extract this trusted archive, enter the project directory and run `"$tests/run.sh" reopen`. This path skips fixture creation, project initialization and split. Repeat in the other direction. Compare the reference hashes and source hashes. Encoded output can differ between platforms.
