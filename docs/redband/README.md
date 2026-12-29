# Redband · A native Blood rewrite of Fil

Decision draft · 29 December 2026 · Fil [53af51c](https://github.com/cloudbring/redband/tree/53af51c67eea6170bdc29c83d1f4c2921d472086) · [Evidence and reproducible checks](research.md) · [Engine and hosted API contract](interfaces.md) · [Workflow demo and estimate calculator](review.html)

**Build one Blood application engine for macOS and Linux together.** Treat Fil as the visual and interaction specification. Design Redband’s project format around versioned graphs, cuts, media and reproducible requests. Fil import can wait until that format has shipped.

| Milestone | Deliverable |
| --- | --- |
| Phase 1 · Local video production | Both desktop apps and a headless engine. Use personal provider keys, local storage and local rendering. Every shipped action has a programmatic equivalent. No Redband account, subscription or connection to a Redband server is needed. |
| First release scope | Screen parity for the production workflow, typed nodes, two image connectors, one asynchronous video route, take history, media import, multitrack edits, a motion title, monitored sound, isolated layer access and 1080p SDR export. Use the same release criteria for both OSes. |
| Phase 1 interfaces | Versioned commands, queries and events shared by the GUI, CLI, socket and MCP. Implement the local paths and define versioned types for the hosted services. Leave simulations of online business workflows for Phase 2. |
| Phase 2 · Online | Blood backend for managed generation, token sales with a small markup, subscriptions and a hosted preview platform. Optional publishing destinations such as YouTube follow separately. |
| Later desktop work | Windows after the dual-platform release. Continue screen-by-screen coverage through the remaining Fil editors. A separate one-way Fil converter can follow format stabilization, independent of either phase. |
| Planning estimate | **87–160 person-weeks** for the joint local beta before contingency. [Estimate details](#delivery-and-economics) separate hosted work and full editor coverage. |

**What “strictly Blood” means here.** All new shipping application code, the native GUI, workers, APIs and hosted backend use Blood. [Blood UI](https://github.com/anomalyco/blood/blob/8a0933c/pkg/ui/package.blood) and [Bloodshot](https://github.com/anomalyco/bloodshot/blob/a15d4db/src/package.blood) already link native dependencies. Allow those, OS APIs called from Blood and required codecs. No React, WebView, Node or Python application service. The HTML review file is a planning aid.

**[Phase 0 results](phase0.md).** The pinned Bloodshot build passed resident preview and layered export with audio on both systems. Linux playback passed on physical audio hardware and the Mac picker returned the expected PNG. Next, test a bounded frame queue in the native editor. [Run the probes](../../phase0/README.md).

## Fil is the UI reference

Use [the reference commit](https://github.com/cloudbring/redband/tree/53af51c67eea6170bdc29c83d1f4c2921d472086) to inventory every route, nested screen, dialog, menu, button, shortcut and state. Keep navigation, control placement, names and behavior recognizable. Allow native differences in typography, spacing and platform conventions. Use distinct Redband branding. The [interactive example](review.html) illustrates swapping a take only. It does not define a new layout.

| Reference surfaces | What the parity checklist must capture |
| --- | --- |
| [Workspace](../../src/backend/Workspace.jsx), [home](../../src/backend/HomePane.jsx), [library](../../src/backend/LibraryPane.jsx) | Sidebar, projects, new canvas, search, breadcrumbs, creation panes, library views, trash, file details and command palette |
| [Canvas](../../src/backend/WorkspaceCanvas.jsx), [open targets](../../src/backend/canvasLinks.js) | Tools, zoom, node cards, ports, wires, selection menus, prompt and reference controls, galleries, run states, chat and transitions into each editor |
| [Video editor](../../src/backend/video/VideoEditor.jsx#L6785), [layout](../../src/backend/video/video.css#L8) | Menu/title and undo/redo at top, media and insert tools left, stage center, inspector right, timeline across the bottom. Preserve narrow layouts, export, captions, recording and agent panels as they ship. |
| [Settings](../../src/backend/Settings.jsx), [agents](../../src/backend/AgentsPane.jsx), [chat](../../src/backend/ChatHome.jsx) | Keys, usage, permissions, pending approvals, limits, activity trail, revocation, settings sections and error recovery |
| [Image](../../src/backend/ImageEditor.jsx), [layers](../../src/backend/LayerEditor.jsx), [documents](../../src/backend/DocEditor.jsx), [design](../../src/backend/design/DesignEditor.jsx), [decks](../../src/backend/deck/DeckEditor.jsx), [3D](../../src/backend/model3d/ModelEditor.jsx) | Extend the same inventory into every remaining editor, including nested inspectors, previews, export sheets and destructive confirmations. |

**First experimental screens** are the workspace and media picker, canvas with generation node and take selector, video editor with export sheet, and key settings. The joint beta adds library and project management, usage, and agent grants and activity. Inventory the remaining screens as their editors come into scope. For each surface record a Fil screenshot and fixture, entry path, control positions, actions, associated command IDs, and macOS and Linux review status. Capture empty, loading, selected, disabled, failure and success states. Review side by side at two window sizes. Require a scripted headless replay of the same operations before marking a screen complete. Track missing screens explicitly until coverage is complete.

### Production workflow

1. **Wire a shot.** Drop a reference, add a prompt, and connect both to an Image node. Drag an output onto empty space to see compatible next steps. Ports explain rejected inputs. Cards show the chosen take, job status, cost and a small preview.
2. **Run deliberately.** Select a branch. Show the exact inputs leaving the machine, provider, missing keys, cached steps, and per-step and total maximum. Confirm once for a fixed plan. A changed input, provider or price invalidates consent. Running a new take is explicit.
3. **Cut without waiting.** Drop a take onto a lane. A graphic title can be a Bloodshot preset with editable text, color, timing and easing. Pin the actual take by default. Select a clip to reveal its source node and the exact revision used.
4. **Revise in context.** Queue a variation. Keep playing the old clip, mark the pending candidate, then offer A/B at the same playhead. Replace only compatible ranges, preserving trims, keyframes and downstream edits. Ask how to fit a shorter take. Undo restores the old reference without spending again.
5. **Deliver.** Mark a range, preflight missing media, unsupported effects, fonts and color, then export from a frozen revision. Reopen the result as a library item with its source cut. Failed exports leave the last good file intact.

The first demo should go from a prompt and reference to two pretend images, through an imported or pretend moving shot, into a titled ten-second cut with sound. Kill the app during a pending run, reopen, finish the replacement, undo it, and export. No real providers are needed for acceptance.

## What changes underneath

[Fil starts a loopback HTTP server](../../server/start.js). [React and Vite](../../package.json) supply the client in the user's browser. [PGlite](../../server/local/database.js) runs Postgres in Node and [local adapters](../../server/local/app.js) emulate Supabase. There is no Electron installation to remove. The native rewrite can remove the browser dependency, local HTTP round trips for ordinary UI actions, and the resident Postgres/Wasm runtime.

**The closest equivalents** are `ui.app` for window lifetime and event delivery, keyed `ui.View<Msg>` plus a state update function for React components, `ui.kit` for controls, `ui.desktop` for OS integration, and `ui.canvas` for custom painting. Bloodshot draws the creative output. Keep the graph, playhead, selection handles and cursors responsive while it works. See [the inspected packages and alternatives](research.md#native-ui-and-the-graph).

| Fil responsibility and source | Blood replacement | Work Redband owns |
| --- | --- | --- |
| [Workspace](../../src/backend/Workspace.jsx), menus, CSS, tabs, settings | Native app runner, kit, theme tokens, desktop and accessibility APIs | Dock layout, typography, focus, IME, clipboard, drops, shortcuts, file association, undo routing, update and signing |
| [Canvas](../../src/backend/WorkspaceCanvas.jsx), [wires](../../src/backend/noodles.js), selection | blood-canvas transforms, Napkin interaction patterns, Blood canvas and motion | Spatial index, zoom about cursor, culling, batched wires, typed ports, lasso, keyboard wiring, alignment, groups, copy/paste |
| [Connections and input rules](../../server/canvasGraph.js), [history](../../src/backend/nodeRuns.js) | Blood graph algorithms with durable project IDs | Port schemas, input ordering, run planning, invalidation, branching, reusable subgraphs, gallery and version lineage |
| [Models](../../server/models.js), [quotes](../../server/studio.js), [jobs](../../server/jobs.js), [upkeep](../../server/local/upkeep.js) | Typed Blood catalog, broker and durable job queue, mock effects | Provider-specific validation, pricing, cents ledger, retries, cancellation, restart reconciliation, usage and diagnostics |
| [Keys](../../server/keys.js), [link fetches](../../server/fetchLink.js), [outgoing files](../../server/outgoing.js) | One restricted Blood broker, Keychain or Secret Service, platform HTTPS through Blood bindings | Host policies, secure upload, multipart, response limits, redaction, missing-key flow and consent |
| [Local database, auth, storage and realtime](../../server/local), [schema](../../server/db/schema.sql) | Owner-scoped document files, append journal, immutable media, in-process change events | Atomic publication, recovery, search, locking, backup, project version upgrades, grants, signed access if exposed. No SQL tables required for beta. |
| [Video model](../../src/backend/video/edit.js), [commands](../../src/backend/video/ops.js), [timeline](../../src/backend/video/Timeline.jsx) | Redband edit commands, Bloodshot project adapter, Zonda time, adapted Bloodline view | Lane mapping, drag previews, snapping, keyboard trims, ripple, markers, waveforms, thumbnail strips, revision conflicts |
| [Player](../../src/backend/video/player.js), [frame](../../src/backend/video/frame.js), [render](../../src/backend/video/render.js), WebCodecs and Mediabunny | Bloodshot preview and render, native audio clock, platform decode and proxy cache | A/V sync, cancellation, color and alpha, proxy/full reconciliation, codec capability tests, export queue |
| [Image tools](../../src/backend/imageTools.js), Sharp, PDF, fonts | Blood image, SVG, text, platform ImageIO/CoreText and PDF services | Orientation, color profiles, masks, layers, HEIC, thumbnails, font permissions, large-file limits and PDF fidelity |
| [Chat](../../server/chat.js), [Auto](../../server/nodePlan.js), [review](../../server/review.js), [MCP](../../server/mcpTools.js) | Blood MCP/JSON-RPC, shared commands and catalog | Schema-constrained suggestions, plan diff, approvals, grants, daily limits, revoke, audit and context selection |
| [Design](../../src/backend/design), [drawing](../../src/backend/draw), [slides](../../src/backend/deck), [3D](../../src/backend/model3d), [Figma](../../plugins/figma) | Separate later editors using the same store, commands and asset IDs | See the full rewrite budget below. Track all unimplemented surfaces on the parity checklist. |

### Headless operation is a release requirement

The GUI, CLI, MCP and direct socket clients use [one versioned command and resource model](interfaces.md). The engine starts without a window, display server, audio device or interactive prompt. Any supported canvas, node output, intermediate stage, frame, range, layer or group can be queried by revision. Full application control includes settings, view state, history, exports and job management, subject to grants. The GUI never owns a private edit path. Selecting a file programmatically uses an authorized asset handle.

Cache completed reads and intermediates on disk. The second identical request must survive an engine restart and bypass rendering, decoding and provider calls while retained. Return just the media, the media with a compact deterministic recipe and links, or only the manifest. Preserve irreplaceable paid outputs as project assets. Test partial invalidation and cross-client reuse on both platforms.

### Data and execution rules

- **One document writer.** Keep a versioned project manifest, append-only committed edits and job events, immutable asset files, and separate evictable thumbnails and proxies. Fsync staged files before publishing a revision. Recover to the last complete record, retain a previous snapshot, and delay deletion while undo, exports or jobs still reference an asset. Rebuild indexes on demand. Test low disk, interrupted writes and concurrent opens.
- **One source of truth for each cut.** The authoritative cut is a Redband revision with stable track, layer, clip and take IDs. Compile its supported operations to a versioned Bloodshot project projection. Keep lineage and UI state outside the strict renderer schema. A projection can be rebuilt on a toolchain change. Implement edit semantics in Blood in Redband. Reuse Bloodshot operations where they agree. If a shortcut rejects a valid edit, compile the resulting clip list directly for validation, preview and export. For example, [Fil’s split](../../src/backend/video/edit.js#L843) keeps the entrance fade on the left and exit fade on the right. Use one undo stack across graph and cut. Keep Zonda as a source of time arithmetic and interactions, without introducing its daemon or a second edit model.
- **Plan only executable edges.** Use external stable IDs mapped to transient graph indices. Distinguish dependencies from annotations and gallery references. Port Fil's `canFeed`, `planOf` and attachment precedence as fixtures. Reject cycles on execution links. Walk upstream, topologically order only required work, and bound concurrency by provider, memory and quoted budget. A successful sibling can survive another branch's failure.
- **Make reuse visible.** Fingerprint normalized inputs, ordered asset revisions, model and adapter versions, settings, seed and output format. Mark downstream results stale when dependencies change. A new stochastic take gets a fresh intent ID. Never silently regenerate or bill on reopen, undo, relink or cache eviction.
- **Commit charges safely.** Quote → authorize a maximum in integer US cents → persist reservation and request ID → submit → reconcile → settle or release. Use provider idempotency where supported. An ambiguous timeout goes to “Check run” until reconciled. Local cancellation can detach a clip even when the remote job may still bill. Never retry an ambiguous charge or switch providers automatically. UI, Auto and MCP call the same service.
- **Start with two image routes.** Port one OpenAI image generation/edit path, then one Google image path and one asynchronous video path, provisionally Kling. This exercises multipart, inline data and polling. Validate current model names, prices, capabilities and limits from vendor documentation at implementation. No static prices in this plan. Use [pretend responses](../../tests/providers.js) and [request assertions](../../tests/generate.test.js) as the behavioral specification.
- **Confine secrets.** Leave Fil's existing key module and checks intact. In the separate application, a broker alone reads the platform credential store when building the request, reports missing keys as an action, and never returns plaintext to UI, logs, projects, command lines, renderer or agents. Use OS HTTPS via Blood interop. [Blood's release warning](https://github.com/anomalyco/blood/blob/8a0933c/releases/v0.0.26.md) rules out its current TLS and crypto for production. Try URLSession on macOS and system libcurl on Linux from Blood. Both bindings need proof. Before beta, run every shipped route end to end through its native HTTPS binding to a local pretend provider. Verify credential lookup, upload, polling where applicable, download and saved output. Use synthetic keys and fixtures only. If a binding fails, keep the affected route explicitly experimental and unavailable for paid use.
- **Keep untrusted data inert.** Restrict provider destinations, poll hosts and redirects. Never forward auth to arbitrary result URLs. Defer arbitrary URL imports until a single safe-fetch implementation enforces Fil's private-address, DNS, redirect and size checks. Accept only allowlisted project operations, files inside scoped roots and trusted bundled presets. Reject executable takes, scripts, external sessions and arbitrary paths from projects or models. No compilation of generated code. Keep existing sandbox rules on the Fil side.
- **Keep local boundaries.** Default to a private Unix socket and MCP stdio with per-client grants. Require explicit project rights, revocation, spend caps and a separate audit trail. A local HTTP adapter, if added, must stay loopback-only with host, origin, auth and ownership checks. Preserve RLS on every existing table. A new SQL store would need a separate RLS design. Blood's SQLite engine alone does not supply those policies.

### How the timeline connects to Bloodshot

Use a **separately built Blood worker** so the app, UI imports and renderer can have different compiler pins. Run it from an application-controlled directory with a minimal environment, restricted scratch and no provider keys. Stage only referenced local assets in a private render directory. Pin the executable and its helper paths. Never discover a helper from a user's project directory.

| User action | Boundary |
| --- | --- |
| Open | Validate the project and allowed sources, then launch one resident `bloodshot project preview` for the active interactive cut on first cache miss. Negotiate the exact binary's schema and supported effects with fixture tests. |
| Scrub | Coalesce seeks. Request a low-resolution picture by integer frame. Copy returned temporary BGRA bytes before reuse. Tag replies by request and revision and discard stale frames. A process-local texture pointer cannot cross this boundary. |
| Edit | Draw a local drag outline. On release apply the Redband command against the current base revision and journal the edit. Validate the derived Bloodshot projection separately. If preview fails, keep the edit, mark the viewer stale and explain what failed. Never export stale frames. |
| Play | Use the audio device clock. Prefetch adjacent short-GOP proxies and waveform peaks. Keep the viewer on the last valid frame during a miss. The preview request protocol alone does not provide synchronized transport. |
| Replace | Match pending intent, clip, source and revision. Keep original media until compatibility checks pass. Rebase trims made while waiting or ask for review. Update only affected time ranges. |
| Export | Freeze original media, fonts, preset versions and revision. Preflight, render to staging, check duration, audio and representative frames, then publish atomically. Announce unsupported effects before rendering. |
| Recover | Restart the worker after a crash or an external file change. Reopen the saved revision and seek again. Never resubmit generation as part of recovery. |

Keep edit positions in exact ticks or rational time. Convert to Bloodshot frames at a single boundary using cumulative endpoints and half-open ranges. Store audio offsets in samples. Test 23.976, 24, 25, 29.97, 30 and 60 fps, variable-rate phone footage, rotated media, opacity and alpha. A split into 1, 11 and 3 source frames at 30 fps must still deliver 12 frames at 24 fps. Keep source timestamps when a conversion is lossy.

For graphics, ship a vetted title preset first, followed by lower thirds, masks and a prebuilt 3D insert. Render expensive scenes as draft and final assets with the same parameter manifest. Only the affected shot needs rebuilding. The [project protocol and failed release tests](research.md#bloodshot-release-test) determine the supported subset. If interactive preview misses budget, keep Bloodshot for authoritative frames and export, and play baked proxies with clearly marked draft quality.

## Delivery and economics

A person-week is five focused engineering days, including ordinary tests and review. These are planning ranges for experienced desktop/media engineers using coding assistants. No assumed AI speed multiplier. The custom comparison uses the same native foundation, OS codecs and quality targets, with custom editor, edit engine and integration code. It excludes building a compiler, codecs or a general path tracer. The savings compare matched low and high cases. They do not imply that rewriting is faster than keeping Fil.

| Joint macOS and Linux beta work | Reuse, person-weeks | Custom, person-weeks | Done when |
| --- | ---: | ---: | --- |
| Feasibility and pinning | 3–5 | 3–5 | Packaged proof and measured risks |
| Native shell and controls | 3–5 | 5–8 | Keyboard, text input, panels, drag/drop and dialogs work |
| Native projects, recovery and media ingest | 4–6 | 5–8 | No missing active assets after forced exits |
| Graph painting and interaction | 6–10 | 9–15 | Select, wire, group, undo, zoom, navigate by keyboard |
| Typed plan, queue and history | 4–7 | 5–9 | Partial rerun and replacement survive restart |
| Credential broker, HTTPS and quotes | 4–7 | 5–8 | Native HTTPS passes local transfer tests. Fake provider jobs handle denial, timeout and replay. |
| Two image routes and one video route | 3–5 | 4–6 | Request, result, cancel and error fixtures agree |
| Track UI, time, gestures and edits | 4–7 | 9–15 | Cut, trim, move, snap, ripple and undo |
| Graphics, project bridge and export | 4–8 | 16–30 | Layered title and two sources export correctly |
| Playback, sound, proxies and color | 5–9 | 9–16 | Ten-minute playback and export sync tests pass |
| Headless daemon and private socket | 5–9 | 5–9 | Start without UI, negotiate capabilities and reconnect |
| Command coverage, CLI, MCP and grants | 6–12 | 6–12 | Replay every shipped GUI action headlessly under the same permissions |
| Persistent result and intermediate cache | 5–10 | 5–10 | Warm reads after restart and targeted invalidation |
| Resource addressing and provenance | 4–8 | 4–8 | Stable revision links, compact manifests and raw reads |
| Layer, group and range access | 6–14 | 6–14 | Verify masks, dependencies, time ranges and isolated results |
| Dual-platform integration | 10–18 | 10–18 | Concurrent Mac and Linux media, graphics, secrets, audio and headless tests |
| Fil screen inventory and first workflow parity | 4–7 | 4–7 | Both desktop reviews and command mappings complete |
| Hosted API types and edit compatibility | 3–6 | 3–6 | Check portable request examples and compare Redband edits with Fil where renderer operations differ |
| Packaging, regression, accessibility, profiling | 4–7 | 5–8 | Clean-machine packages, backup and restore on both targets |
| **Total** | **87–160** | **118–212** | **31–52 person-weeks saved** |

Reuse saves about **25%** at the midpoint. The earlier estimate covered a narrower Mac-only beta. This rebuild of the estimate replaces the limited MCP allowance, removes Fil conversion, includes Linux from the start and counts shared infrastructure once. The custom comparison still uses Blood and platform libraries. The estimate redirects time from hosted simulations to edit compatibility. Reprice edits, graphics and playback after the two-week test if the adapter needs substantial custom work.

### Sequence and team

1. **First two weeks, two engineers.** Start both platforms on day one. One owns headless commands and cache, the other owns rendering and timeline interaction. Each runs the same project on both systems. Time included above.
2. **First usable experiment, 18–32 cumulative person-weeks.** Put a build in an editor’s hands on both platforms. Import their own footage, trim and split on two tracks, add a title, play with sound, save, reopen and export 1080p SDR. Connect one personal-key image route with quote and confirmation, tested with pretend responses. The edit works without a key. Replay the same cut headlessly and retrieve a cached frame and layer after restart. Collect feedback before expanding scope.
3. **Private alpha, 48–90 cumulative person-weeks.** Add branching, multi-step quotes, take swaps, ripple edits, crash recovery, richer layer isolation and durable manifests. Check the hosted request and response types with static examples.
4. **Phase 1 joint beta, 87–160 cumulative person-weeks.** Pass the full release matrix below, including CLI and socket parity, on both platforms. Allow 25% reserve for upstream changes and integration uncertainty.
5. **After the joint beta.** Phase 2 can proceed independently of Windows or other editors. Estimate Windows at 14–26 additional person-weeks for the beta surface, including named pipes, credentials, WinHTTP, input, D3D12, codec packaging, headless tests and signing.

| Capacity assumption | Joint beta, elapsed weeks incl. reserve |
| --- | ---: |
| One engineer, 85% focused | 128–235 |
| Two engineers, 80% each | 68–125 |
| Three engineers, 75% each | 48–89 |

Calendar weeks = effort × 1.25 ÷ (people × focus fraction), rounded. These forecasts assume experienced engineers, access to real test machines and no long upstream block. Recalculate after the first packaged proof. Hardware, signing, provider usage, hosting, payment charges and ongoing support are separate.

### Phase 2 · Hosted Blood services

Build a separately deployed Blood service using the [Phase 1 interfaces](interfaces.md#phase-2-contracts-to-design-in-phase-1). Keep local projects, personal keys and caches private by default. Make managed generation an explicit choice. The service quotes the provider cost plus a small configurable markup and meters prepaid tokens separately from subscription entitlements. Freeze the quoted rate through settlement. Exact markup, token denomination, plan benefits and pricing remain business decisions.

| Hosted work | Additional person-weeks | Deliverable |
| --- | ---: | --- |
| Accounts and online API | 5–9 | Tenant isolation, scoped grants, quotas and authenticated transport |
| Managed generation and storage | 7–13 | Service-owned credentials, upload, dispatch, progress, cancellation and recovery |
| Tokens and subscriptions | 7–14 | Purchases, subscriptions, rate versions, holds, reconciliation, refunds and receipts |
| Preview platform | 6–12 | Opt-in proxy uploads, revision-specific viewer, review links, expiry and revocation |
| Operations and release | 5–10 | Monitoring, abuse controls, backup, recovery, rollout and support tools |
| **Hosted launch** | **30–58** | **Separate from desktop totals. Low confidence until scope and pricing are tested.** |

Assume the first online release offers hosted generation, account management and a web preview experience. A full interactive browser editor would need separate design and estimates. Optional YouTube publishing adds an estimated 3–6 person-weeks for one destination, subject to integration review. No online billing, public listener, live uploads or publishing in Phase 1.

### Full rewrite after the beta

These are **additional** estimates for comparable user workflows, including port follow-through on the three platforms. The further down the list, the lower the confidence. Keep parity decisions explicit. The [catalog inventory](research.md#fil-baseline) is larger than the headline counts in Fil's README.

| Extension | Additional person-weeks | Reuse and gaps |
| --- | ---: | --- |
| Remaining providers and specialty jobs | 18–34 | Use the same catalog, price fixtures, polling and uploader. Port image tools, speech, music, captions, avatar, 3D, cleanup and gRPC-specific transports per provider. Recheck limits and pricing at each release. |
| Auto, chat and skills | 10–18 | Reuse MCP and typed commands. Rebuild conversation context, branch planning, prompt review, skill management and editor-specific tools using the existing command layer. |
| Advanced video and recording | 18–34 | Study Zonda wave/keyframe panels and the unrelated DaniGarridoNunez recorder. Add screen, mic, camera, prompter, captions, retiming, masks, stabilization, multicam, track mattes and richer audio mixing. |
| Pages, SVG, sites and data | 28–56 | Evaluate Napkin's static HTML/CSS/layout and blooddesign's layer model. Build editable constraints, responsive previews, components, interactions, forms, data, site packaging and source-preserving edits. Static subset only for scripts. |
| Image, drawing, animation and motion assets | 20–42 | Blood image, SVG, motion, GPU and Bloodshot. Add brushes, selections, masks, non-destructive effects, high-bit-depth and color handling, conversion or flattened previews for Rive/Lottie. |
| Interactive 3D | 26–52 | Bloodshot for offline shots. Build viewport, gizmos, picking, GLB/texture import, rigs, animation, material authoring, geometry, physics and export. No verified complete Three.js/Rapier substitute. |
| Documents, decks, posts and structured tools | 14–28 | Reuse text/layout, chart primitives, ZIP/XML and PDF services. Add slide masters, PPTX, document editing, tables, calendars, tasks and branded post templates. |
| Library, transfer and interoperability | 8–18 | Large archives, fonts, folders, duplicate detection, sharing controls and Figma-friendly SVG/layer interchange. |
| Cross-editor hardening | 8–16 | Format corpus, localization, migration rehearsals, accessibility, large projects, per-platform regressions and release automation. |
| Remaining screen parity | 4–9 | Cross-check later surfaces against Fil and close gaps. Each editor budget already includes its UI and API implementation. |
| **Extensions** | **154–307** | **Excludes the beta and initial platform ports** |

**Desktop total** is 87–160 for the joint beta, 14–26 for Windows and 154–307 for extensions, or **255–493 person-weeks** before reserve. The optional converter, online platform and publishing are separate. Revisit scope and estimates after each editor.

Two explicit limits remain. Preserve generated HTML/React code as source or export files and show safe static previews. Arbitrary interactive browser fidelity requires a browser runtime. Preserve the Figma handoff as exchange files while a Figma-hosted plugin would require its own runtime. Neither exception is assumed or priced as delivered. Keep existing Fil available for unconverted features.

### Memory and time saved while using it

**Measured baseline.** On Linux x64 with Node 24.22.1, three fresh data folders reached Fil backend readiness in 7.89–8.15 s and three reopens in 2.43–2.68 s. Five seconds after readiness, RSS was 567–590 MiB fresh and 410–447 MiB reopened. One separate 60-second reopen sample was 490 MiB. These are empty backends with pretend providers, no browser, development server or loaded movie. [Method and raw readings](research.md#fil-baseline).

**Forecast.** No Redband executable exists. Budget 40–80 MiB for UI and text, 15–35 for document, broker and queues, 32–64 for thumbnails and 33–61 for libraries, buffers and slack. That makes **120–240 MiB** for a small project with Bloodshot stopped. Against the 412 MiB five-second reopen median, that would save **172–292 MiB, or 42–71%**. This compares a forecast with a partial Linux baseline. No complete app-to-app measurement exists. A renderer left resident or oversized texture cache could eliminate it.

| Workload | Proposed budget or time goal | What could dominate |
| --- | --- | --- |
| Warm open, small local project | 0.4–1.2 s to first editable frame | Fonts, scanning, project recovery. Versus 2.52 s backend readiness this suggests 1.3–2.1 s of headroom. Milestones differ. |
| 500 nodes, 1,000 edges | 180–360 MiB, p95 frame time ≤16.7 ms at 60 Hz | 200 decoded 256² RGBA thumbnails alone are 50 MiB. Virtualize offscreen cards. |
| 1080p SDR cut, 720p draft | 350–850 MiB combined processes plus separately reported GPU allocations | Eight 1080p BGRA pictures cost 63 MiB per copy. Decoder pools, sound, fonts and upload buffers add more. |
| 4K multilayer export | Allow 1–3+ GiB and enforce adjustable cache limits | Eight 4K pictures cost 253 MiB per copy, before effects and textures. No savings assumed. |
| Regeneration | Remote inference speedup assumed zero | If one of four equal serial 30 s tasks changes, correct reuse saves 90 s and three charges versus rerunning all. Parallel runs or an already selective Fil workflow shrink that gain to zero. |
| Review and replacement | Target ≤3 actions from an alternate take to a revised cut | At 20 swaps/day and an assumed 15 s saved each, about 5 min/day. Time both paths before claiming this. |

Measure Fil and Redband on the same machine for each OS, holding displays, assets, output dimensions and cooling state constant. Include headless runs with no GUI, disk-cache size, cold and warm reads, and restart behavior. Use the production Fil build with pretend transport, subtract an idle dedicated browser baseline, report Node and browser separately, then all Redband processes with idle and active worker. Record physical footprint, peak RSS, GPU allocations and shared/unified memory separately without double counting. Alternate 10 fresh and 20 warm runs, record median/p95, first editable frame, pointer-to-present, p95 seek, dropped frames, export time, output quality and drift. Test 500 nodes, 1,000 wires, 200 thumbs, a ten-minute two-video/two-audio cut, and a repeated 4K stress export. A renderer throughput gain is an open question.

## First two weeks and release gates

Start with Apple Silicon macOS and Linux x86-64 as the hardware assumptions. Choose minimum OS versions and GPU tiers from measured results. Run the same tests on both machines from day one. A display-free process may still require an offscreen graphics device. Verify that requirement explicitly.

| Days | Parallel work on both platforms | Evidence required |
| --- | --- | --- |
| 1–2 | Package Bloodshot with the standalone fix. Run outside a checkout with no developer tools on the runtime path. | Preflight, split, overlay PNG on frames 12–23, preview, save and render with audio. Capture failures per backend. |
| 3–4 | Read the same small project through a headless Blood socket prototype. | Fetch the composition frame, group, isolated layer with a visible mask and the node’s source before masking. Check actual pixels and transparency. Restart and retrieve the same bytes from disk with zero renders. |
| 5–6 | Play a titled ten-second two-shot cut with sound in a Blood UI window at 24 or 30 fps, paced by the audio device. | Cross the cut, scrub and resume. Record stalls, dropped frames, seek latency and A/V drift. Split inside an audio fade, verify the result against Fil, undo and replay via CLI. |
| 7–8 | Pick a local file and retrieve a synthetic credential on each OS. Test the Linux file portal and headless secret fallback explicitly. | From Blood, use URLSession on macOS and system libcurl on Linux to POST and GET media against a loopback HTTPS fixture. Verify returned bytes and rejection of an untrusted certificate. No external providers. |
| 9–10 | Transfer the same self-contained Redband project Mac → Linux → Mac. Kill one worker during a job. | Reopen without path fixes or duplicate charges. Compare frames, timing, cache behavior and memory. Update the forecast from observed gaps. |

**Day-ten decision.** Use a small fixed project and disposable test drivers. Continue if both machines can play through the cut in sync, seek, export the visible layers with sound and return the right isolated pixels after restart. If one fails, isolate that failure and repeat the test before expanding UI scope. A broken HTTPS binding holds paid generation while local editing continues.

**Joint beta release matrix.** Run the following on release candidates. These are later targets, outside the two-week experiment.

- **macOS** — AppKit/Metal, Keychain, platform HTTPS, file access, audio monitoring, codecs and a signed clean-machine package. Test the engine outside a GUI launch.
- **Linux** — Wayland and X11 interaction, portal dialogs, Secret Service or an explicitly provisioned headless credential source, HTTPS, Vulkan, audio, font resolution and versioned media libraries. Test with display variables unset and no audio device. If GPU support is missing, report capabilities before rendering and test a supported software route where available.
- **Both** — Play and export a ten-minute two-video/two-audio project within one frame of sync. Verify layer masks, alpha, font availability, color, fractional rates, cut boundaries, offline media, proxies and recovery. Aim for warm p95 seek ≤100 ms, 60 Hz p95 frame time ≤16.7 ms, pointer-to-present ≤33 ms and no missing visible wires on the 500-node fixture. Require equivalent timing and content within declared backend tolerances, rather than byte identity across GPUs.
- **Automation** — Replay every shipped action without mouse or keyboard simulation. Verify cache hits after restart, safe invalidation, agent revocation and complete requests through the local engine and pretend providers. Automatic playback proxies are fine if the layers remain editable and final export uses the originals. Flattening the user’s project to make a test pass is out of scope. Keep the release blocked if layered video production fails on either target.

## Keeping up with Blood and Bloodshot

Track upstream continuously while keeping a reproducible release for active productions. Give the app and renderer independent toolchain locks. Record exact compiler, package, Bloodshot, codec, driver/backend and schema versions with each build and render receipt.

1. During the experiment, review upstream changes weekly or when blocked. Once the first workflow is repeatable, automate daily checks of new releases and development revisions. Build candidate combinations in CI on both platforms. Test a new compiler against the current renderer, a new renderer against the current app, then the pair.
2. Keep platform code and Bloodshot translation behind Blood adapters. Compare command schemas, effect support, fixture outputs, preview latency and memory against the last good combination. Refresh lockfiles and upstream small fixes instead of maintaining a long-lived fork.
3. Review compatible updates weekly, or sooner for critical fixes. Promote only tested combinations. Pin active exports to their starting version. Keep old binaries and schema readers for rollback. Preserve immutable media and regenerate only derived entries affected by changed implementations.
4. Rehearse opening an older Redband project, upgrading a copy and rolling back. Budget maintenance time during each iteration and track how much reserve upstream changes consume. Never auto-upgrade a project in place just because a dependency changed.

## Optional Fil import, later

After the native format is established, scope a stand-alone, one-way Fil → Redband converter. A lossy conversion is acceptable. Work on a copy, report dropped or flattened data and expose unresolved references to repair commands for agents. Do not import credentials or active paid jobs. No Fil writer, round trip, legacy IDs, schema constraints, converter work or Fil project fixtures are required to design or release Redband. This is independent of using Fil as the UI reference.

Keep Redband branding and review [distribution and attribution](research.md#release-and-license-checks) before shipping desktop or hosted versions.
