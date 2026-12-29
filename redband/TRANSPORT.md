# Local transport v1

Run all commands as the project owner in the project directory. The examples use an executable named `rb`. Create a project first with `rb project.create demo` in an empty directory.

## Start and authorize a client

1. Run `rb serve` in the foreground. It prints the socket path to stderr. Stop it with Ctrl-C. A lock prevents a second server from replacing a live socket. A new server removes the stale socket after acquiring the lock.
2. In another terminal in the same directory, run `rb grant read`. The JSON response includes `id`, `project`, `socket` and a one-time display of `token`. Keep the ID for revocation. Pass the token privately to the client in `REDBAND_TOKEN`. Keep it out of command arguments, source files and shared logs.
3. Run `rb call command.list`, `rb call project.get` or `rb call render 0 all manifest`. Replies are JSON. The client exits nonzero on error.
4. Use `rb grant.list` in the owner CLI or open Settings → Agents to see active rights and the 20 latest actions. The response omits tokens.
5. Run `rb revoke GRANT_ID` from the owner CLI. The next request, including a replay or a tool call on an open MCP session, must authenticate again. Revocation leaves work already authorized in progress.

Issue a separate grant for each client. Every grant includes `read`. Add rights with a comma-separated list, for example `rb grant read,edit`.

| Right | Authority |
| --- | --- |
| `read` | Discovery, project and revision data including node text, take comparisons, job status, event polling, frame renders, resource reads, story inspection, section planning, export planning and cache status. Rendering can consume local compute and populate caches. |
| `edit` | Timeline edits, story layouts, panel revisions, audio mixes, titles, local graph edits, undo, redo and batches of up to 256 allowed clip, title or node edits and panel revisions. No nested batches. |
| `session=ID` | Read the specified session with `session.snapshot ID`. With an explicit `edit` grant the same session can also receive `session.set ID JSON`. For example, `rb grant read,session=desktop` allows the desktop snapshot. Each additional session needs an explicit right. |
| `files` | Ingest and relink from owner-readable local paths. This can bring private files into the project. Reserve it for trusted clients. |
| `export` | Render sections and create or replace named exports within the project. |

All grants have a zero spending limit. Paid runs, credential management, grant administration, arbitrary dispatcher flags, unknown operations and cross-project reads are denied. `capabilities` reports engine support. `command.list` and `command.describe OP` report the caller's allowed operations and argument order.

Both socket endpoints check the peer's effective UID. The socket is mode 0600 under `$HOME/.redband/<identity>/`. Both private directories must be mode 0700. The identity includes the resolved project directory and project ID. Moving a project requires new grants. Reusing a directory and ID reuses its grants, so revoke them before replacing a project. Grant files are named by the digest of a random 32-byte token and hold rights only. The separate `audit.jsonl` records grant changes and authorization decisions without request arguments. Replay files and audit records stay local and have no automatic retention limit.

These checks apply at the socket boundary. A process with unrestricted access to the owner's files and CLI can act as the owner. Give an untrusted agent only the adapter's tools or a sandbox with access to its particular socket and token.

## Socket framing and replay

Open one Unix stream connection per request. Send a four-byte unsigned big-endian payload length followed by that many UTF-8 JSON bytes. Read one reply in the same format, then close. Requests are limited to 1 MiB and replies to 16 MiB. The server handles one connection at a time with a two-second budget for receiving each frame and another for writing the reply. Long renders can delay other requests. Media results use project-relative paths and logical references.

```json
{"version":1,"id":"read-1","project":"demo","token":"<token>","op":"project.get","args":[]}
```

Use a 1–96 character ASCII request ID made of letters, digits, hyphens and underscores. Args are positional strings. The envelope accepts only the fields shown plus an optional integer `revision`. Replies contain `version`, `id` and either `result` or `error` with a code and message. An undecodable request has an empty reply ID.

For mutations and exports, supply both the expected project revision and a unique request ID. For example, on a new project with an edit grant, run the following.

```sh
rb call --revision 0 --id title-1 asset.title intro 'First day'
rb call --revision 1 --id cut-1 batch '[["clip.add","opening","intro","0","0","48"],["clip.split","opening","24","second"]]'
rb call events.watch
```

The request ID doubles as the idempotency key within a grant. After a disconnect, repeat the exact command with the same ID and revision. A saved response survives restart. A different payload for that ID returns `id_conflict`. An interrupted operation with no durable result returns `pending`. Inspect `project.get`, revision history or the output before deciding whether another intent is needed. A stale revision is a command error. Refresh the project, review the change and use a fresh ID. Read IDs are for correlation only. Poll `events.watch` for the current revision and use `project.get REVISION` to fetch a missed snapshot. This version does not push events or stream media.

## MCP over stdio

Launch `rb mcp` with the project as its working directory and the grant token in its environment. Keep `rb serve` running separately. Each line is one JSON-RPC 2.0 message up to 1 MiB. The adapter supports MCP 2025-06-18 initialization, ping, tool discovery and calls. Notifications have no response. Tool discovery and execution each open a fresh socket connection, so the adapter can survive a server restart. Tool names match operation names. The text content of the tool result contains the socket envelope. Check `isError` before using it.

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"example","version":"1"}}}
{"jsonrpc":"2.0","method":"notifications/initialized"}
{"jsonrpc":"2.0","id":2,"method":"tools/list"}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"project.get","arguments":{}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"asset.title","arguments":{"id":"title-2","revision":2,"args":["intro","Second day"]}}}
```

The outer JSON-RPC ID correlates the message. The inner `arguments.id` identifies a durable intent. Reuse only the latter for an identical retry.

## Verification

Run `python3 redband/tests/transport.py /absolute/path/to/rb` from the repository root. It creates temporary projects and an isolated home under `/tmp`, starts real local sockets, checks malformed and stalled peers, replay after restart, grant separation, batch restrictions, render manifests and revocation during MCP use. It makes no provider calls.
