# Phase 1 contract checks

This standalone Blood workspace covers the [Phase 2 interfaces](../../docs/redband/interfaces.md#phase-2-contracts-to-design-in-phase-1). The package and its tests have no host capabilities. There is no listener, upload, provider call, billing workflow or Fil importer here.

## Run offline

From the repository root, with Blood 0.0.24 installed, run

```sh
export PATH="$HOME/.blood/bin:$PATH"
(cd redband/contracts && blood check && BLOOD_NO_VERDICT_CACHE=1 blood test && blood lint)
```

For the [edit comparison](../tests/semantics.test.js), use Node 22.12 or newer with the repository dependencies installed, FFmpeg and ffprobe on PATH, and a local Redband CLI. Set `RB` to its executable path or put `rb` on PATH.

```sh
RB=/path/to/rb node --test redband/tests/semantics.test.js
```

## Hosted wire examples

[Messages](v1/messages.blood) pair 32 operation tags with reply types. A version 1 request identifies the project and request. Its operation is either a name for a query without arguments or an object with one named operation. A mutation carries an idempotency key. The session supplies the actor and workspace. Artifact IDs, input references and preview grants use opaque identifiers. Upload bytes travel separately. Sizes and offsets are bytes, and expiry times are Unix seconds.

```json
{"version":1,"request_id":"r1","project":"p7","operation":{"artifact.read":{"artifact":"a1","offset":128,"size":32}}}
```

The local `unavailable` helper returns a typed error for any hosted request. It is available to callers of this workspace. The standalone checks do not register hosted commands in the desktop CLI.

```json
{"version":1,"request_id":"r1","result":{"Error":{"code":"HostedUnavailable","retryable":false,"resources":[]}}}
```

[Pricing](v1/pricing.blood) keeps cents, prepaid tokens and provider units distinct. A generation receipt includes the quoted conversion, rounding and funding source. Subscription receipts carry their separate plan and cost. All prices, plans, identifiers and conversion rates in the [static examples](v1/examples_tests.blood) are fictional. Tests decode and re-encode both sides, match each request to its reply and reject invalid versions, paths in IDs, missing keys and fractional token counts. Authorization, settlement and retry behavior remain Phase 2 work.

## Editing evidence

The Node fixture makes two eight-second videos with silent audio in a temporary directory for each rate. It applies Fil's [editor commands](../../src/backend/video/ops.js) and [snapping functions](../../src/backend/video/edit.js) alongside Redband's [timeline commands](../core/edit.blood). Each read starts a new CLI process. The comparison maps generated Fil IDs to stable names, reverses the video lane order to count from the bottom, and rounds timeline endpoints to project frames.

Checks cover source offsets, trims, gain, asymmetric fades across a split, rejected cuts at both boundaries, replacement with the in-point retained, movement, snapping inside and outside tolerance, group membership, removal with and without ripple, undo and redo. The comparison uses freely positioned overlays and checks the edit data. Magnetic story edits, snapping ties and markers, group transforms, rendered pixels and audio samples are outside this fixture.

On x86-64 Linux with Blood 0.0.24, Node 24.22.1, FFmpeg 9.0.2 and the development CLI at `/tmp/rbp1/rb`, all nine Blood tests passed with zero lint findings. All six editing comparisons passed at 24000/1001, 24, 25, 30000/1001, 30 and 60 fps. Apple Silicon macOS still needs the same checks.
