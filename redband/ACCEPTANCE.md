# Joint desktop checks

The release target remains experimental. Run the [offline suite](README.md#verification) with Blood 0.0.24 and pinned Bloodshot c5612c0. The synthetic projects need no account or network. Keep private footage and credentials outside this repository.

| Exercise | Linux x86-64 | Apple Silicon macOS |
| --- | --- | --- |
| Packaged engine, project recovery, revision conflicts, graphic take changes, independent frame reads, section cache, backup without cache, socket and MCP | Passed | Passed |
| Offline provider recovery, altered inputs, denial, rejected request, interrupted receipt, timeout and reconciliation | Passed | Passed |
| 24 different UHD images in one second, automatic section split, warm reuse, joined movie and full decode | Passed | Passed |
| Home, Library, Canvas, Video, Settings, Usage, Agents, five compact views and 500 nodes with 1,000 connections | Captured under Xvfb | Captured on a separate Mac |
| Installation away from the build environment | Fresh Debian 13 container with native runtime packages, no network during the workflow | Separate Mac without the build host's SDL2 compatibility library, using packaged libraries and local FFmpeg |
| Ten-minute two-camera, two-channel flash and tone edit | 14,400 frames and 28.8 million stereo sample pairs checked | Same exported file and checks, including fractional rate seeks |

The Linux input sequence drives the native window and changes the same project through the CLI while it is open. It includes a stale draft, branch duplication, range export, isolated preview, restart recovery, grant revocation and opening the player. The Mac capture test exercises real windows and the same serialized edits. The transferred Linux project reopened on macOS. Test playback using [the player instructions](player/README.md).

The Linux timing run showed all 14,400 frames with a peak queue lag of 25.33 ms. Five visible flashes and captured monitor tones differed by 20–34 ms. A busy Mac with a visible window and a dummy audio device dropped seven frames, reported two stalls and reached 82.67 ms queue lag. Neither run reported an audio underrun. One video frame is 41.67 ms. Keep the Mac synchronization gate open. Virtual audio tests do not establish physical speaker latency.

The workflow checks cover a subset of Fil's surfaces. Review the [screen inventory](SCREENS.md) for differences. Personal credentials and paid providers were excluded. The local hold is a quote and cannot guarantee a provider's final bill.
