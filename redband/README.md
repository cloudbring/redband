# Redband · experimental local editor

Redband uses Blood 0.0.24 for the desktop, CLI, project engine and player. A separately pinned Bloodshot process renders pictures and exports. One project lives in one directory. The original Fil app remains a reference. This build does not read Fil projects.

## Install from source

Use Apple Silicon macOS or x86-64 Linux. Install Blood 0.0.24, Clang, FFmpeg and ffprobe, SDL2, Cairo and Pango development libraries. Linux also needs GTK 3, Vulkan and a working driver such as Mesa lavapipe. Apple Silicon builds expect Homebrew in `/opt/homebrew`. Personal providers need system curl and an optional OS credential store. There is no paid network access during installation. The default build fetches pinned Bloodshot sources and its separate compiler. Set `REDBAND_SHOT` to an absolute path to a prebuilt c5612c0 executable to reuse it.

```sh
export PATH="$HOME/.blood/bin:$PATH"
sh redband/package.sh "$HOME/redband-bin"
export PATH="$HOME/redband-bin:$PATH"
mkdir demo && cd demo
rb project.create trial 24000 1001 1920 1080
rb desktop
```

Keep the tools together. The package links to the native libraries on the host. It is a developer build with no signing, notarization or bundled runtime libraries. Use local projects and media you trust. The GUI runs with the current folder as its project. Open another project by launching from that folder. Press Tab for keyboard focus. From the canvas, place nodes, select a port, connect the destination, and open the timeline from Video editor. For a local demonstration use `REDBAND_PRETEND=1 rb desktop`. Personal-key confirmation is restricted to the owner CLI.

## Work with the engine

Run `rb capabilities` for the command list and `rb project.get` for the current document. All frames are zero based. End frames are exclusive. The numerator and denominator store the clock without rounding. Each command returns JSON unless raw bytes are requested. Errors return a nonzero exit code. For example, in a newly created project with a local movie of at least 240 frames, run the following.

```sh
rb asset.ingest host /absolute/path/to/source.mp4
rb clip.add first host 0 0 240
rb clip.split first 120 second
rb clip.audio second 80 4 8
rb undo
rb redo
rb render 12 all tree
rb render 12 layer:first --raw > isolated.png
rb export draft
rb player exports/draft.mp4
```

Use `--revision N` before a command for optimistic concurrency. A stale revision fails. `batch` accepts a JSON array of argument arrays, with one commit and undo step. `batch.file PATH` accepts the same content from disk. Failed edits can leave unreferenced media on disk. Batches exclude approvals and provider calls. Relink a missing source with `asset.relink ID PATH` using the original file. Import a different source separately and use `clip.replace` for a deliberate substitution.

Back up a closed project by copying the directory, including media, history and jobs. Cache files are optional. Do not share private inputs, prompts or job data publicly. Client grants are stored outside the project. Each save writes an immutable numbered snapshot and updates the current document. Use `project.recover N` with the latest valid snapshot number if the current document is missing or unreadable. It preserves unreadable head bytes. For ordinary revisions use undo and redo. The experimental history has no automatic retention policy.

- [Graph, takes and provider safety](GRAPH.md)
- [Frame queries, keyframes, motion and export](RENDER.md)
- [Unix socket, scoped grants and MCP](TRANSPORT.md)
- [Playback and sync probes](player/README.md)
- [Hosted request and response types](contracts/README.md)

## Produce an explainer

Import a presenter video, the continuous dialogue WAV and each approved panel image. `story.compose` accepts a JSON string on an empty timeline. An example for a 1920 × 1080 project follows.

```json
{"presenter":"host","voice":"narration","duration":240,"panel_width":1216,
 "panels":[{"id":"first","src":"chart","at":48,"duration":96,"group":"opening",
 "prompt":"Show the two quantities at the same scale.","motion":"push"}]}
```

Use ordered panels and a width divisible by four. Enter the original creative direction as the prompt. A prompt creates a text node connected to the approved artwork, with the existing media as a selected take. No generation is invoked. The resulting clips, camera shifts, groups, motion keys and source nodes can be edited independently. The layout expects centered footage and images matching the panel aspect ratio. Use `clip.put` to change placement, motion or fit. The artwork itself stays rasterized. Keep its authoring files alongside the project for future revisions.

For two speakers, import mono 48 kHz 16-bit PCM WAVs. The following edit selects one microphone for each interval. Each entry can choose host, guest, both or mute. The source offset and output time are project frames. Keep the segments contiguous.

```sh
rb audio.dialogue mix hostMic guestMic '[{"at":0,"offset":24,"duration":120,"mic":"guest"},{"at":120,"offset":144,"duration":120,"mic":"host"}]'
```

The mixer uses −4 dB host and +5 dB guest gain before normalization, 6 ms ramps at switches and a single-pass FFmpeg loudness target of −16 LUFS and −1.5 dBTP. Verify the levels for your recordings. To change the recipe in `jobs/dialogue-mix.json`, submit a new mix ID and replace the clip.

For long edits with a continuous audio master, use `reel.part SPAN INDEX` for each zero-based section and `reel.finish SPAN NAME` with the same span in frames. Run two part commands concurrently for independent sections. Reissue them after changes to reuse unchanged sections. Keep the revision pinned during a production run. Finishing validates all section hashes, joins the picture stream, adds the continuous mix and verifies the frame count. Keep the number of different images per section below Bloodshot's 64-image ceiling. For a full multitrack audio export use `export`. Frame cache trimming does not evict movie sections.

## Verification

Run `sh redband/tests/production.sh /absolute/path/to/rb` from this repository after installing the Fil test dependencies. It uses synthetic media, temporary projects and local HTTPS fixtures. For the desktop tests point `REDBAND_BIN`, `REDBAND_SHOT` and `REDBAND_DESKTOP` to engine, bloodshot and desktop in the tools directory. Run `python3 redband/desktop/tests/screens.py /path/to/empty/folder` on a graphical session. On Linux use `sh redband/desktop/tests/input.sh` for an isolated X11 interaction test.

This is an experimental slice. The desktop covers Home, Library, Canvas, Video and Settings. Missing pieces include complete Fil dialogs and states, an integrated live multitrack monitor, a graphical credential and permissions manager, comprehensive accessibility and a signed clean-machine installer. Session updates use polling. The engine handles one socket client operation at a time. Some Linux drivers need software Vulkan. A ten-minute playback test exceeded the one-frame queue lag goal on a busy Linux host. Do not assume production readiness from a successful export.
