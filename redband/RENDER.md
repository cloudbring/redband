# Redband image and movie commands

Run the Blood CLI in a Redband project directory. Put the standalone Bloodshot binary from `phase0/package-shot.sh` on PATH as `bloodshot`, or set `REDBAND_SHOT` to its absolute path. The bridge targets Bloodshot c5612c0. Keep FFmpeg and FFprobe on PATH. Linux uses Vulkan and macOS uses Metal for layered projects. Rendering never invokes a generation service.

## Edit a title and animate it

Start with a video containing at least 96 frames at 24 fps. The example places a title above it for two seconds.

```sh
rb project.create news 24 1 1920 1080
rb asset.ingest camera /absolute/path/shot.mp4
rb clip.add opening camera 0 0 96
rb asset.title caption 'An opening title'
rb clip.put '{"id":"headline","src":"caption","track":1,"at":12,"duration":48,"group":"intro","x":80,"y":680,"width":1760,"height":280,"motion":[{"at":0,"ty":80,"opacity":0,"ease":"smooth"},{"at":12}]}'
rb render 24 all
rb export review
```

Repeat `asset.title caption TEXT` to change the shared text. Titles use white bold centered text and the system typeface. The project size determines the point size. For exact typography across machines, ingest a pre-rendered transparent title image.

Clip coordinates and sizes use even pixels. Width and height default to the canvas dimensions. Redband fits the source inside the rectangle, preserving its aspect ratio. A clip's `mask` names an imported image or video asset. Bloodshot multiplies its luminance into the subject's alpha. Higher track numbers cover lower tracks. Keep clips on each track non-overlapping. Audio gains use percent amplitude, with zero for mute. Fades use project frames and Bloodshot's equal-power curve.

Motion keys use increasing clip-local frames. Each key describes the complete pose. `tx` and `ty` are integer pixel offsets, `rotation` is clockwise degrees, and `scale` and `opacity` are percentages, both defaulting to 100. Choose `linear`, `smooth` or `hold` for the outgoing `ease`. The subject and mask move together.

## Read an image and follow its inputs

```sh
rb render 24 all tree
rb render 24 all --raw > frame.png
rb render 24 group:intro
rb render 24 layer:headline
rb render 24 layers:headline,opening
rb render 0 asset:caption
rb render 4:7,21,9:14 all manifest
rb resource.get redband://project/news/revisions/4/frames/24/layer:headline
```

Use `node:ID` for the selected visual take, `asset:ID` for a visual source, and `mask:CLIP_ID` for a mask producer. The first two use source time. Other scopes use composition time. A known layer outside its visible interval yields transparency. A missing layer or group fails. A full frame has an opaque background. Groups and layer selections preserve track order on transparency. The scope syntax addresses one flat composition.

Use `--raw` on an individual frame or its image URI to write just PNG bytes to stdout. For a JSON reply, the result's `path` identifies a PNG relative to the project root. `recipe` points to the compact Bloodshot project for that frame. `inputs` lists direct dependencies in compositing order. Pass each `uri` to `resource.get` to inspect it at the same revision, even after further edits. The separate `details` URI leads to the corresponding clip, node, asset or canvas record. These records link to related objects through `links`. Read a prompt or other nonvisual node with `resource.get redband://project/ID/revisions/REV/nodes/NODE_ID`. A page accepts up to 256 frames and preserves order and duplicates. Ranges exclude the end frame.

- By default the requested artifact is cached. Intermediate layers and sources are cached as they are requested.
- Add `tree` to materialize the requested image and its visual inputs recursively. Cached reads check the PNG digest and skip the renderer, including after a restart.
- Add `manifest` to inspect the recipe without rendering. A missing image returns an empty path.
- `cache.status` reports PNG bytes. `cache.trim BYTES` removes the oldest rendered PNGs and their sidecars until this target is met. Separate plan files, unrendered manifests, ingested media, take history and exports are retained. Reread an evicted image by its pinned URI.

## Export and inspect

```sh
rb export.plan
rb export excerpt 12:60
rb export master
```

`export.plan [START:END]` writes and preflights a Bloodshot project. The output JSON points to it and reports the range on the original timeline. `export NAME [START:END]` renders an SDR H.264 movie with audio when present. The completed movie replaces `exports/NAME.mp4` by rename. A separate atomic write saves `exports/NAME.json` with revision, frame range, plan path, engine and BLAKE3 digest. Repeating the request at the same revision checks the receipt and movie digest before any renderer call. If the receipt is missing or stale, repeat the command to recover. Keep the export name unique to preserve earlier files.

Bloodshot accepts even canvas dimensions from 16 to 7680 pixels, up to 64 simultaneous layers and up to 32 movie sources and 64 images per render window. For longer projects with more sources, select smaller ranges. The bridge drops non-intersecting clips from range plans and keeps original clip clocks and mix fades. The file-level cache assumes the pinned renderer, fonts and immutable media store. Clear frame caches after changing the renderer or system fonts.

On Linux the pinned renderer sometimes crashes with NVIDIA Vulkan on masked images. Redband can retry that failure once in a fresh process using the standard Mesa software Vulkan driver. Setting `VK_DRIVER_FILES` selects a driver explicitly and disables this retry.

Run `python3 redband/tests/render.py /absolute/path/to/rb` for an offline integration test. Set `RB_RENDER_HD=1` for a 1080p run.
