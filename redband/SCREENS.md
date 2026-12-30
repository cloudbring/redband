# Redband desktop workflow

Run `rb desktop` from the project directory. An empty directory opens a project creation dialog. Use `REDBAND_PRETEND=1 rb desktop` for simulated generation. Personal-key confirmation, credential management and granting new access are owner CLI operations. [Build and launch](README.md) · [Graph commands](GRAPH.md) · [Frame commands](RENDER.md)

## Screen inventory

The Fil links identify the source of the layout and interaction being checked. Open the named Redband screen from the sidebar or type its name in the command palette. The project, undo history and clip and node IDs are shared with the engine. Window-local state includes pan, extra selections, track, filters, isolation and In/Out marks. No secret belongs in a project file.

| Fil reference | Redband surface | Commands and checks | Remaining gaps |
| --- | --- | --- | --- |
| [Workspace](../src/backend/Workspace.jsx) · [Home](../src/backend/HomePane.jsx) | Home has creation shortcuts and media. The sidebar opens editors. Search, undo, redo and Import are in the header. | `project.create`, `project.get`, `session.set`, `undo`, `redo`. Test a fresh folder and an open project. | No project switcher or multiple canvases in one project. |
| [Library](../src/backend/LibraryPane.jsx) | Filter the media grid by kind and search IDs or title text. Choose a still to add a reference. Other media opens Video. | `asset.ingest`, `node.create`, `project.get`. Drop local files or use the OS picker. | Inline image previews use PNG. Video posters, trash and full file details are missing. |
| [Canvas](../src/backend/WorkspaceCanvas.jsx) | Cards, ports and wires sit above a bottom toolbar. Drag an output onto an input to toggle the connection, or into empty space to create a linked node. | `node.create`, `node.connect`, `node.disconnect`, `node.set`, `node.move`, `node.group`, `node.remove`, `batch`. A duplicate copies prompts and connections. It starts with no generated takes. | No marquee, nested sections or canvas chat. Arrow keys navigate nodes. Shift-arrows nudge by ten units. |
| [Generation and takes](../src/backend/WorkspaceCanvas.jsx) | Select a generator and choose Run or New take. Review the offline quote. Takes opens the selectable gallery. Add to timeline pins a take on a free track. | `node.quote`, `node.confirm`, `node.deny`, `node.select`, `node.pin`, `clip.add`. A changed revision preserves a text draft and requires resubmission. | Offline confirmations only. No synchronized side-by-side take playback. |
| [Video](../src/backend/video/VideoEditor.jsx) · [layout](../src/backend/video/video.css) | Media on the left, stage in the center, inspector on the right, tracks below. Drag a media row to a track. Select a clip to edit gain, fades, timing, transforms and motion or revisit its source. | `clip.put`, `clip.move`, `clip.trim`, `clip.audio`, `clip.group`, `clip.snap`, `clip.split`, `clip.ripple`, `clip.remove`, `asset.title`. Editing a shared title changes every use. | Numeric transform and motion fields. No visual easing curve, waveform, captions or recording. The minimum window is 960 × 660. |
| [Stage](../src/backend/video/Stage.jsx) · [Export](../src/backend/video/ExportMenu.jsx) | Scrub to preview the full composition, selected layer or selected group. Mark In and Out for a range export. The export sheet shows the current revision, size, rate and exclusive end. | `render FRAME all`, `render FRAME layer:ID`, `render FRAME group:NAME`, `export NAME [START:END]`. Isolation only affects the still preview. Review playback and exports include the full composition. | Playback opens a separate native player after rendering a short movie. Exports use the current project size and SDR MP4. |
| [Settings](../src/backend/Settings.jsx) · [Usage](../src/backend/UsageSettings.jsx) | Settings lists provider modes. Usage shows requests, estimated or recorded amounts, reservations and job state. Select a target to jump to its node. Refresh to see external jobs. | Local job receipts, `node.status`, `node.poll`, `node.cancel`. A pending offline job can resume after restarting. | Local records cover this project. Check real billing with the provider. |
| [Agents](../src/backend/AgentsPane.jsx) | Open Settings → Agents and access. Inspect active scopes and recent actions. Confirm revocation with the full grant ID. Escape dismisses without revoking. | Owner-only `grant.list`, `revoke ID`. The desktop never needs an agent token. | Issue new grants through the CLI. Revocation blocks future calls and leaves running work alone. |

## Findings from the desktop review

I compared seven native screens and five compact layouts on Apple Silicon macOS and x86-64 Linux with Fil's source and its published Canvas picture. The two Redband builds use the same placement and commands. The workflow review covered creating a prompt, connecting a generator, choosing a take, placing it in Video, adjusting motion, inspecting the source and exporting a range. The Linux run also exercised pending and conflicting edits in the window. The Mac run used native captures and an engine replay.

- **Canvas** retains the dotted background, ports, wires and bottom tools. Fil keeps more of the prompt, cost and run controls on the card. Redband requires moving between the toolbar, confirmation sheet and Usage. The third card is partly offscreen in the 960-pixel fixture. Fit all brings it back. Plain arrows select the next node, while Shift-arrows move it.
- **Video** has the closest layout match. For timing a label against speech, the biggest interruptions are preparing a short preview in a separate window and entering keyframes numerically. Continuous playback, a waveform and a visible motion curve would help here.
- **Home and Library** use familiar navigation and media tiles. Without movie posters it is hard to distinguish similar takes. Settings, Usage and Agents cover local jobs and revocation, with credential setup and grant creation in the CLI.

## Shortcuts

Use Command on macOS and Control on Linux. Tab and Shift-Tab move keyboard focus. Return activates a focused control. Escape closes a dialog or clears canvas selection.

| Where | Keys | Result |
| --- | --- | --- |
| Workspace | Command/Control + K, U, comma | Command palette, import, settings |
| Edits | Command/Control + Z, Shift-Z or Y with the same modifier | Undo or redo |
| Prompt editor | Shift + Return, Return | Insert a line break or apply the text |
| Library | Command/Control + F | Find media |
| Canvas | T or N, I, Return | Add text, add an image generator, edit the selected prompt or request a quote |
| Canvas | Shift-click, Command/Control + A, D, G | Toggle an extra node, select all, duplicate, group |
| Canvas | F or Shift + 1, Shift + 2, Shift + 0 | Fit all, fit selection, reset zoom |
| Video | Left/right, Shift-left/right, up/down, Shift-up/down | Move a frame, move about a second, visit cuts, change the active track |
| Video | S, Delete, Shift + Delete | Split, remove, ripple delete |
| Video | G, Home, End, Shift + Z | Go to a frame, start, last frame, fit the timeline |
| Video | I, O, Alt/Option + X | Mark first and last included frames, clear marks |
| Video | Space | Prepare and play up to five seconds from the playhead |

A short playback preview writes `exports/desktop-preview-rREV-fFRAME.mp4` and its receipt. Reserve that naming pattern for playback. The files remain on disk for reuse. The still monitor waits for 160 ms of settled selection and playhead state and drops results for obsolete revisions or scopes. Preview retries a failed still. One foreground export or playback may wait behind a still request. A 64-entry cache of fitted images is also capped at five million pixels, about 20 MB for pixel data. Full-size decode surfaces and the window are separate.

## Repeat the checks

Set `REDBAND_BIN`, `REDBAND_SHOT`, `REDBAND_DESKTOP` and `REDBAND_PLAYER` to the absolute paths of the packaged engine, Bloodshot, desktop and player. Use an empty output directory on an active graphical session.

```sh
python3 redband/desktop/tests/screens.py /absolute/path/to/empty-output
sh redband/desktop/tests/input.sh
```

The first command captures seven screens at 1280 × 800, five compact views at 960 × 660 and a canvas with 500 nodes and 1,000 wires. The second is Linux-only. It creates a disposable Xvfb display, directs audio to a dummy device and sends native input. Both use synthetic media, pretend providers and a temporary home for access tests. Set the player path to include the five-second playback check.

For a timed pan and pixel comparison, run the following on the capture fixture. Set the same engine environment as above. On Linux you can prefix the command with `xvfb-run -a`. The test builds an instrumented copy of the desktop in a temporary directory.

```sh
python3 redband/desktop/tests/pan.py /absolute/path/to/empty-output/scale
```

At 80 or more nodes, the canvas can reuse one padded image while panning up to 168 pixels. A 10-million-pixel limit bounds this image to 40 MB plus the separate thumbnail cache. Wider viewports fall back to drawing directly. Changing the revision, zoom, size or selection rebuilds the image. Hit targets are calculated at the current offset. The 95th percentile and the slowest refill are both useful when comparing machines.

These checks exercise the implemented controls. Side-by-side visual review against every Fil dialog, state and platform remains open. The other Fil editors, including design, drawing, 3D, audio and decks, are outside this inventory.
