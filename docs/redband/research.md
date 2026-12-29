# Redband research ledger

[Decision and implementation plan](README.md) · Snapshot 29 December 2026

Evidence labels are **ran** for a local test, **source** for inspected implementation, **report** for a maintainer or user account, and **forecast** for a judgment. Links use the inspected revisions where possible. A merged change can still be missing from a binary. All runtime tests here used Linux x86-64, synthetic media and isolated temporary directories. No real model calls, user projects or keys were used. No Mac, Windows, live provider, signed app or production renderer performance was tested.

## Fil baseline

**Source.** [Startup](../../server/start.js) builds static files when necessary, opens [the local app](../../server/local/app.js), and serves loopback HTTP and upgrades. [Database](../../server/local/database.js) initializes PGlite, pgcrypto, platform and application SQL. [Home](../../server/local/home.js) separates the files, database and secrets. This means that removing a hypothetical bundled Chromium process would be the wrong savings calculation.

- At `53af51c`, counting newline characters in JS, JSX, CSS and SQL under `src`, `server`, `tests` and `plugins` gives 684,832. The client accounts for 544,147, server 84,660, tests 55,186 and plugin 839. The video, design and model3d subdirectories alone have 103,781, 99,322 and 97,263 respectively. Includes styles, comments and data. Used for scope checks only.
- [MODELS](../../server/models.js) has 24 image, 21 video, 16 3D, 25 code and 11 audio entries. These 97 catalog rows include tools and variants. They differ from the README's marketed model counts. [Settings](../../src/data/providerKeys.js) has 21 key rows. [Schema](../../server/db/schema.sql) contains 30 public table declarations. There are 211 `*.test.js` files.
- Preserve the [graph contract](../../server/canvasGraph.js), including movie input filtering, file types, prompt attachments and direct-image precedence. [Node history](../../src/backend/nodeRuns.js) distinguishes replaced from visible runs. [Video packing](../../src/backend/video/edit.js) may store long clips externally and measures time in seconds. [The run boundary](../../server/studio.js#L4339) checks price and fingerprint before starting work. A new DAG scheduler is product work on top of these rules.
- Prioritize fixture conversion from [generation](../../tests/generate.test.js), [failed runs](../../tests/failedRuns.test.js), [key handling](../../tests/keys.test.js), [ownership](../../tests/othersFiles.test.js), [MCP](../../tests/mcp.test.js), [sandboxing](../../tests/sandbox.test.js), [timeline](../../tests/parts/videoTimeline.test.js), [slip/roll](../../tests/parts/videoSlipRoll.test.js), [operations](../../tests/parts/videoOps.test.js) and [export](../../tests/parts/videoExport.test.js).

**Ran.** Debian 13, Node 24.22.1, temporary export of the tracked commit, lockfile install with lifecycle scripts disabled. Three independent new homes, each opened again in a new process. Ready means `openFil` resolved. Memory is sampled five seconds later. Peak is the process high-water mark through that sample. No browser, network listener, build, Vite, forced GC, media or UI. These small samples are sensitive to allocator and GC timing.

| Pair | Fresh ready s | Fresh RSS MiB | Fresh peak MiB | Reopen ready s | Reopen RSS MiB | Reopen peak MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 7.89 | 571.9 | 1,040.8 | 2.43 | 412.4 | 888.1 |
| 2 | 8.15 | 589.9 | 1,086.8 | 2.52 | 447.3 | 889.0 |
| 3 | 8.00 | 566.9 | 1,069.6 | 2.68 | 410.3 | 889.6 |

A separate reopening of home 1 sampled at 60 seconds gave 2.11 s ready, 490.4 MiB RSS and 884.5 MiB peak. No attribution of a specific fraction to PGlite was measured. The Linux peak unit below is KiB. For comparable Mac results use platform footprint tools.

```bash
# From the Fil repository. No .env.local or user data copied.
scratch=$(mktemp -d)
git archive 53af51c | tar -x -C "$scratch"
cd "$scratch" || exit 1
npm ci --ignore-scripts --no-audit --no-fund
for pair in 1 2 3; do
  for pass in fresh reopen; do
    echo "$pair $pass"
    env -i PATH="$PATH" HOME="$scratch" FIL_DATA="$scratch/data$pair" \
      node --import ./tests/pretend.js --input-type=module <<'JS'
const {openFil} = await import('./server/local/app.js')
const app = await openFil({origin: 'http://127.0.0.1:4747'})
const ready = performance.now()
await new Promise(resolve => setTimeout(resolve, 5000))
console.log({ready, rss: process.memoryUsage.rss()/1048576,
             peak: process.resourceUsage().maxRSS/1024})
await app.close()
JS
  done
done
```

## Native UI and the graph

**Source, high confidence.** [Blood 0.0.26](https://github.com/anomalyco/blood/releases/tag/v0.0.26) was the release used for compatibility checks. Development source inspected at [8a0933c](https://github.com/anomalyco/blood/tree/8a0933c), [MIT](https://github.com/anomalyco/blood/blob/8a0933c/LICENSE).

- [Runner](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/app/runner.blood), [keyed views](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/view.blood), [controls](https://github.com/anomalyco/blood/tree/8a0933c/pkg/ui/kit) and [host bindings](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/package.blood) provide the native path. Use small state-update functions and effects. Keep long-running work off the input loop. Apple uses AppKit/Metal, Linux Wayland/XCB and wgpu, Windows Win32/D3D12. Verify platform coverage separately. [Desktop package](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/desktop/package.blood) uses a Linux stub. [External textures](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/window/shell.blood#L1039) need platform-specific handling.
- [Mac issue #4259](https://github.com/anomalyco/blood/issues/4259) reports roughly 69 ms drag lag at 60 Hz on 0.0.20. [Windows #7144](https://github.com/anomalyco/blood/issues/7144) concerns click/drag discrimination. These are regression cases, not evidence of today's Mac latency. [Canvas source](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/canvas.blood#L94) limits a context to 256 strokes and 128 triangles. Cubics can consume 16 strokes each. [PR #280](https://github.com/anomalyco/blood/pull/280) adds overflow accounting and [#1723](https://github.com/anomalyco/blood/pull/1723) grows Linux buffers. Neither guarantees all wires paint.
- [blood-canvas, MIT](https://github.com/0xZKnw/blood-canvas/blob/30da85e/LICENSE) supplies [hit tests](https://github.com/0xZKnw/blood-canvas/blob/30da85e/canvas/canvas.blood#L199), transforms, anchors and a codec. Its [painter](https://github.com/0xZKnw/blood-canvas/blob/30da85e/canvas/canvas.blood#L662) stops at 180 edges and 120 arrowheads. A zero overflow counter can hide missing edges. Index endpoints, test every expected visible ID and batch before the cap. Supply cards, ports, drag semantics, cycle checks and ordering separately. [Blood graph](https://github.com/anomalyco/blood/blob/8a0933c/pkg/graph/topo_scc.blood#L245) supplies cycle-aware topological sort. [Swap removal](https://github.com/anomalyco/blood/blob/8a0933c/pkg/graph/graph.blood#L770) rules out serializing dense indices as stable IDs.
- [Napkin Canvas input](https://github.com/rassul-red/napkin-canvas/blob/2d8b570/pkg/app/input.blood), [hit testing](https://github.com/rassul-red/napkin-canvas/blob/2d8b570/pkg/app/hit.blood) and [Mac bindings](https://github.com/rassul-red/napkin-canvas/tree/2d8b570/pkg/mac) are useful for interaction and calling native APIs in Blood. Its [architecture](https://github.com/rassul-red/napkin-canvas/blob/2d8b570/ARCHITECTURE.md) describes a static layout engine with custom hosts. [blooddesign operations](https://github.com/anything-that-has-blood/blooddesign/blob/c0dcd96/engine/change.blood) unify manual and agent edits. [FigFile](https://github.com/anything-that-has-blood/blooddesign/blob/c0dcd96/engine/figfile.blood) is a reader, not proof of Figma export. Both are MIT at the inspected roots, with third-party terms to audit.
- The literal WebView alternative is [Vasa's WKWebView bridge](https://github.com/untacorp/vasa/blob/0646e83/pkg/wkwebview/bridge_macos.m) and [WebView2](https://github.com/untacorp/vasa/tree/0646e83/pkg/webview2). [Blood issue #9194](https://github.com/anomalyco/blood/issues/9194) requests first-party support. Browser-based strategies are excluded by the language decision. No need to wait for them.

**Ran.** The [official 0.0.26 Linux x86-64 compiler](https://github.com/anomalyco/blood/releases/tag/v0.0.26) reported store vintage `33f2e756`. The unmodified blood-canvas lock failed the UI version check. In a throwaway copy, `blood pkg update` reported ten lock changes. `blood check canvas` then succeeded and `blood test canvas` passed **14/14** without source edits. Separately, copied only Zonda's `pkg/time` into `time/` beneath a fresh `Workspace { members: ["time"] }`. Both `blood check time` and `blood test time` succeeded, **36/36** including rational and sample conversion property tests. These prove two small packages can be reused. Neither test opened a window.

## Timeline shortlist

| Project | What the implementation shows | Decision |
| --- | --- | --- |
| [Bloodline](https://github.com/iway1/bloodline/tree/eb94182), [MIT](https://github.com/iway1/bloodline/blob/eb94182/LICENSE) | [Private timeline view](https://github.com/iway1/bloodline/blob/eb94182/app/window.blood#L259), [drag/snap state](https://github.com/iway1/bloodline/blob/eb94182/app/state.blood#L454), [in-process Bloodshot scene reader](https://github.com/iway1/bloodline/blob/eb94182/app/desk.blood#L135). [Package](https://github.com/iway1/bloodline/blob/eb94182/app/package.blood) links five Objective-C files. [Setup](https://github.com/iway1/bloodline/blob/eb94182/setup) pins another Bloodshot revision. | Adapt portable view logic to Fil’s layout on both systems. Replace app state, floating-point time, script execution and native bridges. [Merged #22](https://github.com/iway1/bloodline/pull/22) preserves the current clip through pending replacement, [#18](https://github.com/iway1/bloodline/pull/18) and [#25](https://github.com/iway1/bloodline/pull/25) bound media work. [Importer](https://github.com/iway1/bloodline/blob/eb94182/app/native/import.m#L83) covers a subset of rates and features. |
| [Zonda](https://github.com/nicolasLuduena/zonda/tree/958014d), [MIT](https://github.com/nicolasLuduena/zonda/blob/958014d/LICENSE) | [Exact 705,600,000 ticks/s](https://github.com/nicolasLuduena/zonda/blob/958014d/pkg/time/ticks.blood), [ruler](https://github.com/nicolasLuduena/zonda/blob/958014d/apps/zonda_ui/panels/timeline/scale.blood), [edits](https://github.com/nicolasLuduena/zonda/blob/958014d/apps/zonda_ui/panels/timeline/model.blood), [waveforms, keyframes and strips](https://github.com/nicolasLuduena/zonda/tree/958014d/apps/zonda_ui/panels/timeline). Its [Bloodshot tool](https://github.com/nicolasLuduena/zonda/blob/958014d/pkg/data/builtin_bloodshot.json) renders a film to MP4. | Adopt time. Extract useful gestures after the first view. Avoid importing its [patched UI](https://github.com/nicolasLuduena/zonda/blob/958014d/vendor/README.md), [second command bus](https://github.com/nicolasLuduena/zonda/blob/958014d/pkg/engine/bus.blood), daemon and [FFmpeg player](https://github.com/nicolasLuduena/zonda/blob/958014d/apps/player/package.blood). [Merged #483](https://github.com/nicolasLuduena/zonda/pull/483) preserves playback over edits. Test [recovery #246](https://github.com/nicolasLuduena/zonda/issues/246), [Windows packaging #503](https://github.com/nicolasLuduena/zonda/issues/503) and [Linux fix #514](https://github.com/nicolasLuduena/zonda/pull/514). |
| [Bloodshot Web](https://github.com/3Vis3/bloodshot-web/tree/4142c5e), MIT | [Native launcher](https://github.com/3Vis3/bloodshot-web/blob/4142c5e/native.mjs#L98) validates before render. [UI](https://github.com/3Vis3/bloodshot-web/blob/4142c5e/public/main.mjs) handles a narrower single-source workflow. | Use as contract precedent. No web code in the app. |
| [Blood video editor](https://github.com/Revaycolizer/blood-video-editor/blob/e73970e/ui/trim_geom.blood), MIT | Ratio-based trim handles and [ruler](https://github.com/Revaycolizer/blood-video-editor/blob/e73970e/ui/view_ruler.blood). | Small fallback for basic trimming if panel extraction stalls. |
| [DaniGarridoNunez/bloodshot](https://github.com/DaniGarridoNunez/bloodshot/blob/a51e329/reel/edit.blood), MIT | A separate Mac screen recorder with split, speed, trim and [caption logic](https://github.com/DaniGarridoNunez/bloodshot/blob/a51e329/reel/captions.blood). | Study for capture later. The shared name is incidental. |
| [Rocko Motion Studio](https://github.com/aivrar/rocko-motion-studio/blob/c987003/src/backends.py), MIT | Python runtime management includes an optional Bloodshot backend and side-by-side FFmpeg 8 handling. | Packaging precedent only. |

**Forecast, medium to low confidence.** Scores run from 1 (poor fit) to 5 (strong fit). Weights reflect the strict Blood requirement, Fil workflow and joint macOS/Linux release. Fork columns assume replacing non-Blood application code. No price per seat was assumed for these source packages. Check licenses, distribution and native dependency costs separately.

| Criterion | Weight | Selective reuse | Fork Zonda | Fork Bloodline | Custom Blood UI and edits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blood application fit | 10 | 5 | 5 | 5 | 5 |
| Graph as main workspace | 10 | 5 | 3 | 3 | 4 |
| Timeline depth available | 9 | 4 | 5 | 4 | 1 |
| Bloodshot integration | 9 | 5 | 3 | 5 | 4 |
| Delivery effort | 8 | 4 | 3 | 4 | 1 |
| Isolation from upstream changes | 7 | 3 | 2 | 2 | 3 |
| macOS and Linux readiness | 10 | 3 | 4 | 1 | 3 |
| Source license fit | 5 | 5 | 5 | 5 | 5 |
| **Weighted points / 340** | | **289** | **255** | **242** | **219** |

The score reflects architecture, not a performance benchmark. A Zonda fork becomes more attractive if deep multitrack editing takes priority over the node workflow. Bloodline’s Mac host cannot be the shared foundation for the joint release. Port selected interaction logic to stock Blood UI and test on both systems. Neither exposes a standalone, stable timeline component.

## Bloodshot release test

**Ran.** Downloaded the [v0.1.1 Linux x64 release](https://github.com/anomalyco/bloodshot/releases/tag/v0.1.1) and verified its published SHA-256 digest, as for the Blood compiler. The host's FFmpeg 7 and 9 did not satisfy the release's FFmpeg 8 library ABI. Staged [BtbN FFmpeg 8.1 shared](https://github.com/BtbN/FFmpeg-Builds/releases) with matching release digest, plus Debian GLU and Exif libraries, in a temporary directory. The GPL test build is not a distribution recommendation.

Tested outside a source checkout with a generated 2 s, 24 fps, 320×180 H.264 test pattern and a synthetic red PNG. Plain project initialization and validation worked. A split at frame 24 yielded two 24-frame clips, 48 total, with dirty range [24,48). Plain software H.264 exports of both edits produced identical decoded frame checksums. This test had no audio. A simple graphic over video is a substantially different code path.

| Operation on standalone 0.1.1 | Actual result |
| --- | --- |
| Init, validate, apply split, software render, frame-count check | Passed |
| Preview request for frame 0 | Failed with `no frame acknowledgement` |
| Validate with preflight, render with frame hashes | Failed looking for `scripts/bloodshot` |
| PNG on track 1 over video | Validation passed. Export failed looking for the same helper. |
| Point a temporary wrapper at the release executable | Failed with `unknown command '_project-render'`. A symlink cannot fix the missing subcommand. |

**Source, high confidence.** [Issue #76](https://github.com/anomalyco/bloodshot/issues/76) reports the same missing helper on Apple Silicon. [#104](https://github.com/anomalyco/bloodshot/issues/104) covers the misleading acknowledgement error. [Merged #106](https://github.com/anomalyco/bloodshot/pull/106) improves error handling. [Merged #277](https://github.com/anomalyco/bloodshot/pull/277) changes [runner discovery](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/render/runner.blood) and [internal dispatch](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/cli/bloodshot.blood#L215). **[Phase 0 follow-up](phase0.md).** The standalone build at c5612c0 passed both checks on macOS and Linux. These commands document the original release failure.

```bash
# Use absolute tool paths or a controlled PATH, with the matching runtime libraries.
ffmpeg -v error -f lavfi -i testsrc2=size=320x180:rate=24 -t 2 -c:v libx264 -pix_fmt yuv420p input.mp4
ffmpeg -v error -f lavfi -i color=c=red:s=320x180 -frames:v 1 card.png
bloodshot project init input.mp4 -o cut.json --rate 24 --size 320x180
bloodshot project validate cut.json
bloodshot project apply cut.json --ops '[{"op":"split","id":"clip1","at":24,"new_id":"right"}]' -o split.json
bloodshot project render cut.json -o whole.mp4 --no-audio
bloodshot project render split.json -o split.mp4 --no-audio
ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames,duration split.mp4
ffmpeg -v error -i whole.mp4 -f framemd5 - > whole.md5
ffmpeg -v error -i split.mp4 -f framemd5 - > split.md5
diff whole.md5 split.md5
cat > overlay.json <<'JSON'
{"version":1,"size":[320,180],"rate":"24","media":{"src1":"input.mp4","card":"card.png"},
 "clips":[{"id":"clip1","src":"src1","track":0,"at":0,"in":0,"duration":48},
          {"id":"card1","src":"card","track":1,"at":12,"in":0,"duration":12}]}
JSON
bloodshot project validate overlay.json
bloodshot project validate cut.json --preflight
echo '{"at":0}' | bloodshot project preview cut.json
bloodshot project render overlay.json -o overlay.mp4 --no-audio
```

Require the card only on frames 12 through 23. Repeat with a translucent title, monitored audio, fractional rates, multiple inputs, and an edit session saved after undo. Compare preview to decoded exports within codec tolerance.

**Implementation details checked.**

- [Bloodshot dev workspace](https://github.com/anomalyco/bloodshot/blob/a15d4db/workspace.blood) pins Blood 0.0.23. [PR #532](https://github.com/anomalyco/bloodshot/pull/532) proposing 0.0.26 was open at inspection. The app can start on 0.0.26 and talk to a worker built with the renderer's own pin. Avoid requiring one common compiler for Bloodline, Zonda and Bloodshot.
- [Project validation](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/doc/document.blood#L60), [strict fields](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/doc/clock.blood#L24), [operations](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/ops/ops_core.blood), [edit details](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/ops/ops_core_edit.blood) and [resident preview](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/project/render/preview_cli.blood#L364) justify a thin protocol adapter. Request `{"at":0}`, then send the returned revision as `base` with `at` and an `ops` array. Apply returned inverse operations for undo and save to a fresh sibling path. Handle rejection of unsupported edits such as a split inside a fade. This is inspected protocol behavior, not a successful preview run.
- The [viewer](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/host/viewer/viewer_app_ui.blood) and [in-process Sequence](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/edit/ops.blood) are useful references. They do not provide the complete track UI. [Blood timeline](https://github.com/anomalyco/blood/tree/8a0933c/pkg/timeline) supplies clocks, shot windows and ramps. [Blood PR #11119](https://github.com/anomalyco/blood/pull/11119) fixes cumulative rounding, absent from the inspected 0.0.23 and 0.0.26 tags. Test both ends of the bridge independently.
- [Open #479](https://github.com/anomalyco/bloodshot/issues/479) reports stale previews after an external rewrite. [Open #480](https://github.com/anomalyco/bloodshot/issues/480) reports 50–140 ms long-GOP cut stalls. Both reports used Windows. [Merged #133](https://github.com/anomalyco/bloodshot/pull/133) addresses preview/export timing and opacity. Include those cases in both macOS and Linux tests. See [setup by platform](https://github.com/anomalyco/bloodshot/blob/a15d4db/docs/setup.md).

## Providers, storage and native dependencies

- [Hollyblood](https://github.com/henriquemeireles7/hollyblood/blob/6c68874/LICENSE) is Apache-2.0 with other notices. It has [mock HTTP tests](https://github.com/henriquemeireles7/hollyblood/blob/6c68874/packages/gen/src/p3_live_gen_tests.blood), polling and cost guards worth studying. Its [shared image payload](https://github.com/henriquemeireles7/hollyblood/blob/6c68874/packages/gen/src/pipeline.blood#L118) differs from [Fil's size field](../../server/openai.js#L54). Its [transport](https://github.com/henriquemeireles7/hollyblood/blob/6c68874/packages/gen/src/transport.blood#L394) supports provider fallback and [cost handling](https://github.com/henriquemeireles7/hollyblood/blob/6c68874/packages/gen/src/pipeline.blood#L469) can record estimates. Avoid shipping these defaults. Zonda's [example connector](https://github.com/nicolasLuduena/zonda/blob/958014d/pkg/data/builtin_video_gen.json) is also insufficient. No verified drop-in substitute for Fil's connectors emerged.
- [Blood's explicit warning](https://github.com/anomalyco/blood/blob/8a0933c/releases/v0.0.26.md) applies to [HTTP](https://github.com/anomalyco/blood/blob/8a0933c/pkg/http/README.md) and [gRPC](https://github.com/anomalyco/blood/blob/8a0933c/pkg/grpc/README.md) when using its TLS. [Darwin credentials](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/desktop/cred_darwin.blood) implement Keychain. [Objective-C interop](https://github.com/anomalyco/blood/tree/8a0933c/pkg/objc) supplies handles and callbacks. Prototype a Blood binding to [URLSession](https://developer.apple.com/documentation/foundation/urlsession). [Anomaly's Switchblade](https://github.com/anomalyco/switchblade/blob/cb2fa99/libs/switchblade_host/mac/http_mac.m) uses an Objective-C ephemeral session and bounded queues. This is a design reference. A production-ready all-Blood binding remains **unverified**.
- [bsqlite](https://github.com/anomalyco/blood/blob/8a0933c/pkg/bsqlite/README.md) is a real Blood SQL and WAL implementation. Foreign keys default off and the direct API needs an explicit wall clock. Replacing Postgres with it would also require new ownership enforcement. Use project files first. [MCP](https://github.com/anomalyco/blood/tree/8a0933c/pkg/mcp) separates session logic from transports. Retain Redband-specific authorization and quoting.
- [Image](https://github.com/anomalyco/blood/blob/8a0933c/pkg/image/README.md) returns straight RGBA without automatic orientation or ICC conversion. [Audio](https://github.com/anomalyco/blood/tree/8a0933c/pkg/audio) provides DSP and WAV primitives. [Motion](https://github.com/anomalyco/blood/tree/8a0933c/pkg/motion) provides easing and springs. [PDF](https://github.com/anomalyco/blood/blob/8a0933c/pkg/pdf/README.md) is a foundational subset. Plan separate device, display, format and fidelity work.

## Discovery log and social signals

Searched GitHub by repository, README and topic, then checked implementation files, manifests, issues and PR bodies for the short list. Queried `awesome-blood in:name`, `topic:bloodshot`, `bloodshot timeline`, `bloodshot editor`, and README combinations of `anomalyco/bloodshot`, `timeline`, `editor`, `infinite canvas` and `node-based`. No issues or PRs were returned for blood-canvas or Hollyblood in the searches used. That is weak maintenance evidence.

| List snapshots inspected | Useful leads |
| --- | --- |
| [monikalnbo](https://github.com/monikalnbo/awesome-blood/tree/bcc7db1), [ExtraBinoss](https://github.com/ExtraBinoss/awesome-blood/tree/6a1b5f1) | blood-canvas, Bloodline, Zonda, Napkin, blooddesign, recording and trimming projects |
| [build-on-blood](https://github.com/build-on-blood/awesome-blood/tree/8af9110), [hashgraph-online](https://github.com/hashgraph-online/awesome-blood/tree/da18c0e) | Bloodshot, native apps, Vasa and Oxy for checking shell alternatives |
| [neiii](https://github.com/neiii/awesome-blood/tree/1a1cb6d), [rbobillot](https://github.com/rbobillot/awesome-blood/tree/b1d9881), [usamaejaz](https://github.com/usamaejaz/awesome-blood/tree/337741b) | Cross-checks on first-party packages and audio/video listings. Repeated names frequently refer to unrelated projects. |

[Bloodshot topic](https://github.com/topics/bloodshot), [Blood topic](https://github.com/topics/blood) and [Blood language topic](https://github.com/topics/blood-language) were discovery aids. [Nakkash's title bridge](https://github.com/lefinehq/nakkash-bridges/blob/9d11db2/nakkash-bloodshot/title.ts) is TypeScript, relevant to future title interchange. [Rollout films](https://github.com/Archee-Studio/rollout/tree/02353df/films) and [Uprift assets](https://github.com/nearbycoder/uprift/tree/28d8cae/bloodshot) are examples of reusable production patterns. [BloodBank](https://github.com/rbalage/bloodbank/tree/3cc2375) is useful for finding presets. Review individual licenses and code before accepting packages or assets. No auto-install or execution from public lists.

Direct X profile access was unavailable through the research tool. Read public mirrors of dated posts and linked the original status IDs below. Coverage is partial, with no private conversations or exhaustive hashtag feed. Treat posts as leads, never as benchmark evidence.

- 25 Dec · [Kit Langton announced Bloodshot](https://x.com/kitlangton/status/2136585468942893119) ([mirror](https://teapaw.org/kitlangton/status/2136585468942893119)). The short release history and multiple compiler pins argue for a compatibility suite. No Blender performance claim enters the forecasts.
- 28 Dec · [Dax on revising a scene with models and Bloodshot](https://x.com/thdxr/status/2137590323627131112) ([mirror](https://teapaw.org/thdxr/status/2137590323627131112)). This suggests fast comparison at the same frame and editable parameters as a product priority.
- 29 Dec · [Kit's Switchblade GUI post](https://x.com/kitlangton/status/2137776063476601055) ([mirror](https://teapaw.org/kitlangton/status/2137776063476601055)) led to the native host audit above.
- 29 Dec · [Gsimone's example](https://x.com/Gsimone/status/2137930801924706561) ([mirror](https://teapaw.org/Gsimone/status/2137930801924706561)) and [Dax's response](https://x.com/thdxr/status/2137945746662187381) ([mirror and community discussion](https://teapaw.org/thdxr/status/2137945746662187381)) point to the solo creator workflow. They do not establish a reusable GUI or a stable API.

## Release and license checks

Keep the working assumption that a derivative of this repository ships under [Fil's AGPL-3.0-only terms](../../LICENSE), including source availability where applicable. Review the actual distribution and any network use before shipping. Follow the [trademark rules](../../TRADEMARKS.md) and [existing notices](../../THIRD_PARTY_NOTICES.md). Replace the name and cube assets everywhere in the new product. Track incorporated files, commit, changes, copyright, license and notices, including vendored code and fonts.

[Bloodshot's MIT license](https://github.com/anomalyco/bloodshot/blob/a15d4db/LICENSE) does not cover every [native dependency](https://github.com/anomalyco/bloodshot/blob/a15d4db/THIRD-PARTY-NOTICES.md). [FFmpeg's licensing guidance](https://ffmpeg.org/legal.html) distinguishes build configurations. Check exact linked libraries, codecs, notices, source/relink obligations and distribution rights before bundling. The estimates assume using existing open-source packages and OS frameworks. They do not establish clearance or a fixed royalty cost.
