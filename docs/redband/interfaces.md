# Redband engine and hosted API contract

[Rewrite plan](README.md) · Proposed interfaces for review, not implemented endpoints

**Phase 1 ships the local Blood engine.** The desktop, CLI, socket and MCP clients use one operation catalog. **Phase 2 adds a separately deployed Blood backend.** It accepts explicitly authorized work and assets. No cloud session is required to open, edit, render or inspect a local project. A personal-key generation still needs access to its provider.

## One catalog for humans and agents

Every user-visible action maps to a typed command or query with a stable name, input and output schemas, required permission, side effects, errors and example. Generate CLI help, bindings, discovery and agent tool descriptions from it. Map each entry back to the Fil screen inventory. No action is considered complete with only a GUI handler. Shortcuts, menu actions, drags and agents dispatch identical semantic operations.

| Layer | Planned behavior |
| --- | --- |
| Blood engine | Own projects, selections, undo, resource resolution, plan inspection, jobs, cache, billing boundaries, preview and render. Accept commands without initializing the window system. Keep per-client viewport, navigation and selection separate from shared document edits. |
| Local transport | A per-user Unix domain socket on macOS and Linux. Restrict socket directory and peers, authenticate clients and authorize each operation. Framed versioned JSON for control plus binary streams or local handles for media. No JSON base64 frames. Measure before adding shared memory. Windows can add named pipes. |
| Clients | Blood GUI and CLI, direct socket callers and an MCP adapter. Let an agent discover every operation, inspect state, invoke it and watch events. A scoped client can focus an attached GUI session or use its own virtual session without mouse automation. |
| Remote transport | In Phase 2 expose an authenticated, versioned HTTPS gateway and resumable event stream for allowed operations. Never tunnel the desktop socket, local credential operations or arbitrary filesystem paths. Use the same resource and error semantics. |

Start with these command families. Expand the catalog as each screen is inventoried.

- `system.capabilities`, `command.list`, `command.describe`, `session.open`, `session.snapshot`, `view.set`, `selection.set`, `settings.read`, `settings.update`, `grant.create`, `grant.revoke`. Report available render backends, codecs, schema versions and blocked features before work starts. Use a secure credential input mechanism and return redacted status only.
- `project.create/open/save/package`, `revision.list/diff`, `history.undo/redo`, `asset.ingest/relink`, `canvas.list/read/snapshot`, `node.create/set/connect/disconnect/delete`, `graph.plan`, `take.select`. Expose intermediate snapshots, ordered inputs, output slots, job attempts, versions and branch state.
- `composition.read`, `track.edit`, `clip.split/trim/replace`, `layer.edit`, `group.edit`, `keyframe.set`, `effect.set`, `audio.mix`, `transport.seek/play/stop`, `render.read`, `export.start`. Model edits as intent such as “trim clip to frames 12–48” rather than virtual coordinates.
- `resource.get/list`, `recipe.get`, `cache.inspect/pin/release`, `quote.create`, `run.submit`, `job.get/cancel/reconcile`, `events.watch`. Extend the same catalog to documents, design, 3D and other editors with each release.

A request carries protocol version, request ID, operation, project and arguments. Resolve the actor and workspace from the authenticated session. Require an expected revision on document mutations and a durable idempotency key on side effects. Reject reused keys with changed payloads. Return a result, accepted job ID, or typed error with retry guidance and relevant resource links. Use monotonically ordered event cursors per project and a snapshot fallback on expired cursors. A disconnected CLI can resume progress without resubmitting a job. Queue work by interactive vs background priority, deduplicate simultaneous reads and enforce per-client backpressure.

**“Show me this layer at the playhead.”** Before alpha, support `session.snapshot` on an explicitly authorized GUI or virtual session. Return the project revision, active canvas and composition, selected IDs, playhead frame and rational rate in one read. Use those exact IDs, revision and frame for the agent’s request even if playback continues. Never guess another window’s selection.

## Addressing frames, layers and intermediate results

Use logical, revision-specific references such as `redband://project/p7/revisions/r18/compositions/c5/layers/l9`. Resolve “latest” once at request start. Never store machine paths as resource identity. The same project package should resolve on either OS. Authorize every dereference, including cache hits.

| Selector | Semantics |
| --- | --- |
| Canvas or graph | Any canvas, revision, branch, saved step, node, job, output port or intermediate artifact. Request structured state, a rendered snapshot or a typed artifact. Record intermediate steps even when hidden from the GUI. |
| Time | One zero-based frame, one or more half-open ranges, or an ordered list of frames. Carry rational project rate and exact source timestamps. Single-frame and range requests share cached frame entries. |
| Scope | Full composition, a named group, a layer or an ordered subset of layer IDs. Preserve composition stacking order. Include nested compositions, masks, mattes, adjustment and temporal dependencies in the recipe. |
| Stage | Original source, after a named processing step, isolated processed layer on transparency, group composite or final composited result. Record dependencies separately from visible layers. For background-dependent effects, offer an explicit contextual mode or report unsupported isolation. Never silently substitute the whole frame. |
| Quality | Dimensions, draft or final, color space, alpha convention, pixel format, encoder and optional audio sample range. Report exact backend and feature support. |

Example CLI spellings are provisional.

```bash
redband render read --project p7 --revision r18 --composition c5 --frame 120 --raw > frame.png
redband render read --project p7 --revision r18 --composition c5 --frame 120 --describe --out frame.png
redband render read --project p7 --revision r18 --composition c5 --frames 120:180 --layers l9,l4 --manifest
redband resource get redband://project/p7/revisions/r18/canvases/a2/nodes/n3/steps/s2/outputs/0 --raw > mask.png
```

**Raw** returns only the requested media bytes, with errors on a separate channel. **Describe** delivers the same media plus a compact structured envelope. The CLI writes the image to the requested output and JSON to stdout. Socket clients receive a binary part and a JSON part. **Manifest** returns JSON only and can inspect a planned result without triggering a paid run. For ranges, use a paged manifest and streamed frames or an archive. Keep large dependency trees behind links.

Example describe envelope for a frame, with links abbreviated relative to the revision root.

```json
{
  "version": 1,
  "base": "redband://project/p7/revisions/r18/",
  "image": {"part": "frame.png", "type": "image/png", "artifact": "artifacts/f120"},
  "recipe": {
    "composition": "compositions/c5",
    "frame": 120,
    "rate": [24, 1],
    "size": [1920, 1080],
    "color": "sRGB",
    "stackOrder": "bottom-to-top",
    "layers": [
      {"ref": "compositions/c5/layers/l4", "source": "assets/take8", "sourceFrame": 36},
      {"ref": "compositions/c5/layers/l9", "source": "canvases/a2/nodes/n3/outputs/0", "mask": "canvases/a2/nodes/n3/steps/s2/outputs/0"}
    ],
    "details": "recipes/q4"
  },
  "delivery": {"cache": "hit"}
}
```

The deterministic part excludes transient cache status, timing, paths and expiring URLs. The details link resolves to canonical parameters, ordered input digests, transforms, time mapping, effect chain, masks, model settings, stored take identity, seed if supplied, fonts, renderer version and output recipe. Redact secrets and restrict sensitive prompt access. Deep links let the agent request the original, mask, isolated layer, surrounding frames or next dependency individually. Provider provenance explains the recorded result without promising identical stochastic regeneration.

## Disk cache and portability

1. Resolve the request against an immutable snapshot. Compute a canonical key per processing step from operation/schema version, normalized parameters, ordered dependency digests, source timestamps, relevant asset and take identities, frame, selection, effect dependencies and output specification. Include rendering implementation, codec and backend fingerprints where output depends on them. A whole-project revision is a lookup context, not a blanket invalidator.
2. Store bytes by content digest within the authorized workspace. Maintain separate mappings from request to recipe, recipe to artifacts, and revision to resource links. Record dependencies for all materialized intermediate steps. Expose every user-addressable step in the Redband graph, including intermediate outputs. For the experiment, render a selected clip, layer or group by projecting its dependencies into a temporary cut. Materialize missing intermediate results on demand and persist them. This does not require access to private GPU passes. If a fused effect cannot yet be isolated, return `unsupported_isolation` with the step ID and available source or contextual views. Keep the limitation visible in capability discovery. Require isolated reads for each supported operation before declaring its agent coverage complete.
3. Write temporary files, verify size and digest, then atomically commit bytes and index records. Coalesce outstanding matching requests. On repeat reads, including after restart, reuse the persisted result without invoking the original computation. Raw and described reads share media. Different encodings can reuse a decoded or composited intermediate.
4. Invalidate only affected descendants and time spans, including transitions, temporal effects and audio tails. A title change should leave generation, background removal and unrelated frames cached. Retain older revisions for undo. A rate or renderer change must never serve an incompatible stale result.
5. Bound disk use with per-project quotas, pinning and least-recently-used eviction of reconstructible entries. Report cache hits, misses, eviction and disk pressure. Keep paid takes, originals, saved recipes, undo references and active jobs durable. A missing paid artifact returns a recovery error. A new take always requires an explicit new intent and appropriate authorization.
6. Package project-relative references, original media, paid outputs, fonts where permitted, recipes and optional pinned intermediates for Mac ↔ Linux interchange. Verify digests on import. Keep device caches, credentials, grants and machine paths out of the portable project.

## Phase 2 contracts to design in Phase 1

Define the interfaces and request and response types in Blood during Phase 1. Exercise the local asset, quote, execution and job paths with stable IDs and portable references. Check hosted-only types with static examples and report hosted services as unavailable locally. Defer hosted adapters, simulations and online workflows to Phase 2.

| Interface and operations | Phase 1 local behavior or type only | Phase 2 hosted implementation |
| --- | --- | --- |
| Identity and access · `session.resolve`, `permission.check`, `entitlement.get` | Local owner, agent grants and scope checks. Reserve account and entitlement types. | Account, tenant, membership, subscription rights and quota checks on every resource and job. |
| Storage · `artifact.resolve`, `upload.begin/part/commit`, `artifact.read` | Local disk and opaque artifact IDs. Use digest, byte size, media type and logical handles. | Scoped uploads, verified commits, range reads and short-lived downloads. Authorize cache access within each tenant. |
| Pricing · `catalog.get`, `quote.create/accept` | Direct provider estimate and user-authorized maximum in US cents. Define the managed quote shape. | Versioned provider cost, small markup, conversion rule, token ceiling, expiry, input fingerprint and funding source. Return a human-readable price breakdown. |
| Usage · `balance.get`, `hold.create/settle/release`, `usage.list` | Local spend limits and immutable usage records. Test local limits and duplicate settlement. | Authoritative token ledger. Reserve before dispatch, settle actual usage once, release unused tokens and record adjustments. |
| Commerce · `purchase.start`, `subscription.get/change`, `receipt.get` | Request and receipt types only. | Token purchases and separate recurring subscriptions. Reconcile payment events, issue receipts and apply entitlements once. |
| Execution · `job.submit/get/cancel/reconcile`, `events.watch` | Personal-key broker, local Bloodshot worker and pretend providers. | Managed provider gateway, tenant queues and remote workers behind the same lifecycle. Use server-held keys. No silent switch from personal to managed billing. |
| Preview · `preview.create/get/revoke` | Local proxy with a stable revision ID. Sharing grant type only. | Upload the chosen immutable proxy, bind viewer access to revision, issue revocable links and enforce retention. Avoid sharing the original project or its prompt history by default. |
| Publishing · `destination.list`, `publish.prepare/confirm/status` | Types for destination, visibility, export ID and confirmation only. | Optional account-linked destination such as YouTube. Check the destination, exact export and permission again before upload. Reconcile retries by delivery ID. |

**Accounting boundary.** Distinguish provider usage units, Redband prepaid tokens, US cents and subscription benefits. Use integer units and explicit versioned rounding. Preserve the quoted price and conversion rule on every receipt. A subscription may grant a feature without funding a job. Do not assume included tokens, rates, quotas or a payment processor. No local operation trusts a client-supplied balance. Prevent an expired or changed quote from starting a run. A pending external charge stays reserved for reconciliation. Cancellation after submission may still incur a cost. Cache reads never repeat a paid generation.

**Data boundary.** A user chooses exactly which assets leave the machine. Show the destination, cost basis and permissions before submission. A hosted worker receives scoped handles to required inputs, never the desktop project directory or personal provider vault. A preview grant authorizes only the published rendition. Treat publishing as a separate external action with explicit confirmation, revocable account access and an audit trail.

## Contract tests required on both platforms

- Select a clip in the GUI, take a session snapshot, then move the playhead and select another clip. An agent using the snapshot gets the original clip and frame. A second session keeps its own selection.
- Before enabling paid runs, create a take with a pretend provider, restart and branch from that take. The quote must show zero cost for the existing take. Assert only the newly authorized downstream job calls a provider and records a charge. Undo and reopen without another call.
- Build the same project by GUI and by direct commands. Exercise every registered action without a display, including settings and undo. Fail the feature review for any unmapped GUI-only action.
- Fetch frame 120 raw, restart, fetch described, then fetch frames 120–179. Frame 120 is a disk hit. Resolve each link under its original revision. A denied client must not learn whether an artifact is cached.
- Start with a layer and group over a known background. Compare isolated pixels, alpha and the original node output. Add a matte and nested composition when supported. Check unsupported isolation is reported explicitly. Modify a title and prove unchanged dependencies remain hits.
- Move a project between macOS and Linux with different paths and back. Check generation lineage, timing, identical source digests, backend-sensitive cache invalidation and missing-font reporting.
- Verify that local projects cause no background cloud transfer.

### Additional tests in Phase 2

- Run the same quote and job through local and simulated managed adapters. Replay the submission, settlement and purchase events. Confirm at most one provider call, one debit and one purchase credit. Simulate an uncertain response, cancellation, exhausted balance, expired plan and stale quote.
- Verify interrupted upload resumption, tenant isolation, revoked preview access and a rejected publish after the export changes. Verify that a preview grant cannot read the source project.
