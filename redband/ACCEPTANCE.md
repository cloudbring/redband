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

On the same Mac, setting `SDL_RENDER_DRIVER=software` with dummy audio showed 14,400 frames with no stalls and 40.67 ms peak lag. Repeating the full player test on that machine showed 14,399 frames, one drop, one stall, no underruns and 42.33 ms peak lag. The 20 warm seeks had a 92.30 ms p95. The decoded flash and tone export passed the sample checks. These runs do not establish reliable playback under load.

## Keyboard and large graphs

On the 500-node, 1,000-connection fixture at 35% zoom, an instrumented build called the production key handler with Tab, Shift-Tab and Return. It opened Home, Library, Canvas, Video, Usage, Settings and Agents on both systems. This checks the focus order and action dispatch. It does not establish compatibility with a screen reader.

Before adding the canvas cache, I alternated a four-pixel horizontal pan and timed 64 redraws through presentation, using SDL software rendering at 1280 × 800. The Linux run under Xvfb took 54.54 ms at the median and 63.10 ms at p95, with 195 MiB peak process RSS. The Mac took 33.83 ms at the median and 35.46 ms at p95, with 133 MiB peak process RSS. These redraws exceed the 16.7 ms target. The figures exclude event queue time and separate engine processes.

The [pan test](desktop/tests/pan.py) now exercises that same warm path, a continuous pan over a cache refill, and a 3840 × 2160 viewport. On the 1280 × 800 fixture, the updated Linux p95 was 7.74 ms warm and 7.00 ms during a continuous pan. The Mac p95 was 9.19 ms warm and 10.84 ms in motion. Both cached images and fresh redraws agreed through pan, selection, zoom and a node move. The probe checked clicks on the card and both ports. A refill still took up to 99.06 ms on Linux and 83.42 ms on Mac. The 4K check verifies reuse, with no 4K frame-time claim.

A separate experiment requested a 512-sample audio period at 24 fps on the Mac. It still dropped one frame, with one stall and 49.67 ms peak lag. We kept the previous 1,024-sample setting.

The workflow checks cover a subset of Fil's surfaces. Review the [screen inventory](SCREENS.md) for differences. Production credentials and paid providers were excluded. A synthetic change of credentials before confirmation, between providers or during polling now stops the request from crossing accounts. The local hold is a quote and cannot guarantee a provider's final bill.
