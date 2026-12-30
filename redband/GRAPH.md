# Redband graphs and provider runs

Run the CLI from a project directory. Work stays local by default. For the offline demo, add `REDBAND_PRETEND=1` to the environment of the CLI or the desktop app. It generates a colored PNG per take and a five-second test pattern with FFmpeg. No credentials, vendor calls or charges are involved.

## Make a shot

```sh
export REDBAND_PRETEND=1
rb project.create trial
rb asset.ingest ref /absolute/path/to/reference.png
rb node.create source reference ref 40 260
rb node.create idea prompt 'Sunrise over the ocean' 40 40
rb node.create still image 'Backlit clouds' 360 80
rb node.connect idea still
rb node.connect source still
rb node.create motion video 'Pan slowly left' 680 80
rb node.connect still motion
rb node.quote motion
```

Inspect the returned quote. Each step shows the exact prompt, ordered reference IDs, model, output settings, reuse, missing credential status and hold in US cents. Original references carry the content hash. An upstream result carries its take ID and recipe fingerprint, including the planned output of a preceding step. Node coordinates and group labels do not affect reuse.

For each uncached step, inspect `outbound`. It names the HTTPS destination or says `offline`, gives the pricing basis and shows the JSON request in `body_template`. Each `<base64:ASSET_ID>` stands for the encoded image bytes. The ordered `files` list gives the MIME type, BLAKE3 hash and size of each available attachment. A `deferred` file is the output of an earlier step in this run. Its bytes are unknown until that step completes. If you want to review those bytes before sending them to the next provider, generate the upstream take separately and then quote the next node. A fully cached plan has no outbound requests.

Pass the returned `id` and `max_cents` to `rb node.confirm ID CENTS`. Any project edit invalidates the quote. It expires after five minutes. Use `rb node.deny ID` to decline. A confirmation can return a revision summary after committing new assets or a job record when no project change was necessary. Run `rb node.status ID` to check progress. Use `rb node.poll ID` for a pending video and again after restart to recover completed outputs. Async work requires an explicit poll. Inspect `check-run` with the provider before submitting anything else. An interrupted submission never retries automatically.

## Edit the graph

| Command | Behavior |
| --- | --- |
| `node.create ID KIND TEXT X Y` | Accepts `prompt`, `reference`, `image`, `google` and `video`. For a reference, text is the ID of an imported still image. |
| `node.connect SOURCE TARGET`, `node.disconnect SOURCE TARGET` | Prompt and image outputs feed image and video generators. Video accepts one first frame. Input order follows connection order. |
| `node.set ID TEXT`, `node.move ID X Y`, `node.group ID NAME` | An empty group name clears the group. |
| `node.get ID`, `node.remove ID` | Disconnect outgoing links and unpin any dependent clips before removing a node. |
| `node.quote ID new` | Make a fresh take at the target. Reuse matching ancestors. |
| `node.compare ID TAKE_A TAKE_B`, `node.select ID TAKE` | Inspect both assets or choose the preferred take. Existing clips retain their original source. |
| `node.pin ID CLIP [TAKE]` | Replace an existing clip with the selected or named take. A shorter replacement requires a trim first. Use `undo` and `redo` for the same history as timeline edits. |
| `node.cancel QUOTE_ID` | Detach a pending request locally. A remote request may still complete and incur charges. |
| `node.reconcile QUOTE_ID poll` | Resume checking a detached or uncertain video task with a known ID and its original credential. This never submits a new generation. |
| `node.reconcile QUOTE_ID settle ACTUAL_CENTS` | After checking the provider, close an uncertain, detached or unimportable result. Supply the charge for that one step, including zero if unbilled. This releases the remaining local hold and records an owner settlement. It cannot change the provider bill or fetch a result later. |

The CLI schedules one step at a time in dependency order. Completed takes and their recovery records live in the project under `media/` and `jobs/`. Back up both. There is no automatic purge or paid regeneration. Unrelated branches remain untouched. The project writer stays locked during synchronous generation.

## Recover a run

Use `node.status` after an interruption. Run `node.poll` for a `pending` video or to recover completed files. If the state is `received`, the full result is on disk. Fix local media or codec problems and run `node.poll` again. Redband verifies the received file and finishes importing it offline. A restart between steps leaves the remaining work `interrupted`. Get a new quote to continue from the recovered takes.

An interrupted POST, a timeout or an ambiguous server response leaves the submitted step in `check-run`. Check the provider before starting another generation. A definite rejection releases its hold. Failed status checks keep an outstanding video pending. After a local cancellation, ordinary polls leave the request detached. Use the local owner's `node.reconcile` commands above to recover the video or close the receipt.

## Personal credentials and costs

**Experimental, off by default.** Live vendor calls have not been tested. The acceptance suite uses synthetic credentials and a private loopback HTTPS server. Use only projects you trust. Protect the whole project directory since quotes include the prompt and source IDs.

The broker uses an account named `openai`, `google` or `kling` in macOS Keychain under service `com.cloudbring.redband`. On Linux it uses Secret Service through `/usr/bin/secret-tool` with attributes `application=com.cloudbring.redband` and `provider=NAME`. An explicitly configured `REDBAND_CREDENTIAL_DIR` overrides the store for headless use. Supply one private file per provider named `NAME.key` with mode 0600 in an absolute directory with mode 0700 outside the project. Supply only the raw key. Keep secrets out of project files, prompts, environment variables and command arguments.

A quote binds every uncached step to its provider credential. Redband stores a private, per-quote check under the owner's `~/.redband` directory. The project and CLI never include the keys or their fingerprints. Changing a key before confirmation invalidates the quote, including when that key belongs to a later step. A key change during generation stops the affected request before sending it. Check `node.status` for `credential-changed`. Completed takes and charges remain, and Redband releases the unused hold. Request a fresh quote for the remaining steps.

A submitted video can still incur charges. Restore its original credential before polling. If the original credential or local receipt is unavailable, including for older jobs created before account checks, verify the bill with the provider. Use `node.cancel` on a pending job and `node.reconcile QUOTE_ID settle ACTUAL_CENTS` to close its local hold without another submission.

Personal generation requires `REDBAND_PERSONAL=1` with `REDBAND_PRETEND` completely unset. Inspect `node.quote` before authorizing. A paid run requires a direct local `node.confirm ID CENTS accept-variable-provider-bill`. **The hold is an estimate. Provider billing can exceed it.** Do not authorize if you need a hard spending limit. When a step exceeds the estimate, subsequent paid work stops. `node.status` reports the remaining reservation, settled cents and a count of steps with estimated settlement because billing data was absent. The receipt is local bookkeeping. Your provider has the definitive bill.

| Node | API and estimate |
| --- | --- |
| `image` | [OpenAI Images](https://developers.openai.com/api/docs/guides/image-generation), GPT-Image-2.6 Sunburst. One low-quality 1024 × 1024 PNG. Generation or JSON edits with data URLs. |
| `google` | [Google Interactions](https://ai.google.dev/gemini-api/docs/image-generation), Nano Banana 3. One 1K image, inline inputs and medium thinking. |
| `video` | [Kling 3.0](https://kling.ai/document-api/pricing/base/video), 720p, five seconds, no audio. Poll a task ID and download only from the allowed media host `v1.klingai.com`. Other result hosts require manual review. |

The hold formulas follow [Fil's pricing tables](../server/models.js) with a larger input allowance for long prompts. Estimates may drift with model updates. The adapters send native HTTPS requests through the system `/usr/bin/curl` executable, pass authorization over stdin and disable redirects and proxy discovery. The image request limit is 16 MB of local PNG, JPEG or WebP references combined. The broker sends no personal keys to the local fixture.

## Verification

Run `python3 tests/graph.py /absolute/path/to/rb` from this directory with Python 3, OpenSSL, FFmpeg, ffprobe and system curl installed. The fixture creates a temporary certificate and project. No trust settings change. It compares quoted templates with captured request bodies and exercises credential scope, attachment upload, rejection, timeout, interrupted submissions, polling and a credential-free download. It also checks account changes before approval, between submissions and during polling, plus denial, replay, changed inputs, take comparison, undo, settlement and recovery after local import failure. Test keys require the prefix `synthetic-`.
