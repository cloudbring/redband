# Phase 0 decision · 29 December 2026

**Continue with the local engine and Bloodshot integration. Keep the full editor rollout on hold for a Linux playback check and a completed Mac file selection.** The two platforms exported the same layered cut with sound and returned the same isolated pixels after restart. Linux playback stalled on a virtual audio sink. That is enough to warrant a hardware test before we commit to a playback design.

[Repeat the experiment](../../phase0/README.md) · [Six issues](https://github.com/cloudbring/redband/milestone/1) · [Original gates](README.md#first-two-weeks-and-release-gates)

![Redband title captured from the live Linux player](playback.png)

## What ran

| Issue | Outcome |
| --- | --- |
| [#1 · Builds](https://github.com/cloudbring/redband/issues/1) | Built the same engine and player with Blood 0.0.24 on Apple Silicon macOS 27.3.1 and Debian 13 x86-64. Platform probes use Blood bindings. The renderer has its own compiler pin. |
| [#2 · Renderer](https://github.com/cloudbring/redband/issues/2) | [Bloodshot c5612c0](https://github.com/anomalyco/bloodshot/tree/c5612c0df46951f28f5bdbe543177db1345400e1) with Blood 0.0.23 passed where the stock Linux release failed. Both standalone builds passed preflight, split, save, six resident preview seeks and H.264/AAC export outside the checkout. FFmpeg and ffprobe were the only commands on the runtime path. |
| [#3 · Playback](https://github.com/cloudbring/redband/issues/3) | Both native windows played through the cut, sought backwards and resumed. Fil's gain points matched the Blood PCM within one sample unit. Undo and replay restored the expected bytes. Linux stalls remain open. |
| [#4 · Headless](https://github.com/cloudbring/redband/issues/4) | Raw and described socket queries returned the composition, base, group, masked layer and source. Pixel tests distinguished transparency, the underline and the unmasked strip. A changed mask invalidated the cached result. After a restart, all five resources were byte-identical with zero renders. |
| [#5 · OS integration](https://github.com/cloudbring/redband/issues/5) | URLSession and system libcurl each rejected an untrusted certificate, then POSTed and retrieved the PNG with a fixture-specific trust anchor. A desktop launch passed macOS Keychain. Direct SSH execution failed. The Linux stdin fallback passed. A session bus trace confirmed the GTK picker used the real FileChooser portal and returned the PNG. AppKit opened a modal picker, but macOS denied automated selection. The final choice remains unverified. |
| [#6 · Transfer and recovery](https://github.com/cloudbring/redband/issues/6) | Mac → Linux → Mac reopened the transferred project without regeneration or path edits. Source media and project JSON kept their SHA-256 hashes. Each host decoded 240 frames and checked every timestamp against the 24 fps grid. The title appeared only on frames 12–23. Picture and 48 kHz tone changed at frame 120. Killing the worker between acceptance and acknowledgement produced one simulated charge with an idempotent fake provider. |

The fixed visual project uses two plates, binary alpha and a single editable PNG overlay. The player uses SDL2 through Blood FFI and predecoded frames. This isolates queue pacing and presentation from live Bloodshot decoding. It does not establish full timeline performance, a general project schema, a complete agent API or the viability of embedding the player inside `pkg/ui`. The Mac SDL compatibility library targeted macOS 27, so older systems remain untested.

## Measurements

These are individual feasibility runs on a 320×180 fixture. The warm query is one described frame including 230,400 image bytes, a new local socket connection and a byte comparison. Each sample set has 100 queries. The disk cache was present and the OS page cache could be warm.

| Measurement | Apple Silicon | Linux x86-64 |
| --- | ---: | ---: |
| Warm socket median / p95 after transfer | 208 / 222 µs | 196 / 271 µs |
| First resident preview on reopen | 92 ms | 733 ms |
| Next five seeks | 0.74–8.91 ms | 2.84–10.95 ms |
| Scripted player seek to present call | 0.91 ms | 0.58 ms |
| Peak RSS of player only | 135.7 MiB | 65.6 MiB |
| Peak RSS of one cached CLI read | 3.3 MiB | 3.7 MiB |
| Drops / gaps over 83 ms | 0 / 0 | 0 / 1 |
| Largest queue offset at presentation | 10.33 ms | 10.33 ms |

The Linux player used Xvfb and an isolated PulseAudio null sink. Another run on a shared virtual sink recorded one drop and two gaps. The queue measures audio consumed by SDL relative to the frame sent for presentation. Physical speaker-to-display drift needs a live device. Two additional Linux machines returned the same bytes with zero renders. Repeat p95s varied from 108 to 572 µs. No Fil memory saving can be inferred from these player-only figures.

The SHA-256 of the described frame 12 packet on every leg was `7e593f0925d04edb25e2a3583d58940a8b3ae1873eb8ad2dae80b91c5f31274d`. The test compares timing, representative decoded colors and tone transitions across encoders. It does not require identical compressed output.

## Forecast and next decision

Keep the [87–160 person-week joint beta estimate](README.md#delivery-and-economics). Allocate **3–5 more engineering days within the existing feasibility allowance** to repeat Linux playback on a physical device, measure startup separately from steady playback, verify a selected PNG from the Mac picker and try a bounded frame queue inside the Blood UI shell. The successful renderer fix removes a reason to budget a custom compositor for this simple case. Raw proxies alone would grow to about 11 GiB per minute at 1080p24, so a bounded queue is required before longer tests. Keep Windows, Fil import and hosted billing in their planned later phases.
