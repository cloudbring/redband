"""End-to-end local transport checks. Pass the built rb executable as argv[1]."""

import json
import os
from pathlib import Path
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time


binary = str(Path(sys.argv[1]).resolve())


def run(*args, token="", ok=True):
    result = subprocess.run(
        [binary, *args], capture_output=True, text=True, timeout=float(os.environ.get("RB_TEST_TIMEOUT", "10")),
        env={**os.environ, "REDBAND_TOKEN": token},
    )
    assert (result.returncode == 0) == ok, (args, result.returncode, result.stderr)
    return json.loads(result.stdout) if result.stdout else None


def start(path):
    proc = subprocess.Popen([binary, "serve"], stdout=subprocess.DEVNULL)
    for _ in range(250):
        assert proc.poll() is None
        with socket.socket(socket.AF_UNIX) as probe:
            if probe.connect_ex(str(path)) == 0:
                return proc
        time.sleep(0.02)
    stop(proc)
    raise AssertionError("Socket did not start")


def stop(proc):
    proc.terminate()
    proc.wait(timeout=5)


def connect(path):
    client = socket.socket(socket.AF_UNIX)
    client.settimeout(float(os.environ.get("RB_TEST_TIMEOUT", "6")))
    client.connect(str(path))
    return client


def frame(body):
    return struct.pack(">I", len(body)) + body


def read_reply(client):
    with client.makefile("rb") as stream:
        size, = struct.unpack(">I", stream.read(4))
        assert 0 < size <= 16 << 20
        return json.loads(stream.read(size))


def wire(path, grant, op, *args, **extra):
    request = dict(version=1, id="direct", op=op, args=args,
                   token=grant["token"], project=grant["project"])
    request.update(extra)
    payload = frame(json.dumps(request).encode())
    with connect(path) as client:
        client.sendall(payload[:2])
        client.sendall(payload[2:7])
        client.sendall(payload[7:])
        return read_reply(client)


def malformed(path, reader):
    for packet in [frame(b"!"), frame(b"{}"), frame(b"\xff"), frame(b""),
                   struct.pack(">I", (1 << 20) + 1), frame(b"[]")[:-1]]:
        with connect(path) as client:
            client.sendall(packet)
            client.shutdown(socket.SHUT_WR)
            assert read_reply(client)["error"]["code"] == "bad_request"
    duplicate = dict(version=1, id="a", project="demo", token=reader["token"], op="project.get")
    with connect(path) as client:
        client.sendall(frame((json.dumps(duplicate)[:-1] + ',"op":"undo"}').encode()))
        assert read_reply(client)["error"]["code"] == "bad_request"
    # Silent, truncated and disconnected peers cannot kill or hold the listener forever.
    with connect(path) as client:
        client.sendall(b"\x00")
        assert wire(path, reader, "project.get")["result"]["revision"] == 0
    for _ in range(4):
        with connect(path) as client:
            client.sendall(frame(b"{}"))
    for extra, code in [({"version": 9}, "version"), ({"token": "x"}, "denied"),
                        ({"project": "other"}, "denied"), ({"id": "../"}, "bad_request"),
                        ({"revison": 1}, "bad_request"), ({"revision": "1"}, "bad_request")]:
        assert wire(path, reader, "project.get", **extra)["error"]["code"] == code


def mcp_edit(editor, commands, expected):
    # The outer RPC ID changes while the durable socket ID and payload stay the same.
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
        {"jsonrpc": "2.0", "id": "rpc-2", "method": "tools/call", "params": {
            "name": "batch", "arguments": {"id": "direct", "revision": 0, "args": [commands]}}},
    ]
    result = subprocess.run(
        [binary, "mcp"], env={**os.environ, "REDBAND_TOKEN": editor["token"]},
        input="".join(json.dumps(message) + "\n" for message in messages), text=True,
        capture_output=True, timeout=10, check=True,
    )
    response = json.loads(result.stdout.splitlines()[1])
    assert response["id"] == "rpc-2"
    assert json.loads(response["result"]["content"][0]["text"]) == expected


def mcp(reader):
    proc = subprocess.Popen(
        [binary, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        env={**os.environ, "REDBAND_TOKEN": reader["token"]},
    )

    def rpc(method, params=None, ident=1):
        request = dict(jsonrpc="2.0", method=method, params=params or {})
        if ident is not None:
            request["id"] = ident
        proc.stdin.write(json.dumps(request).encode() + b"\n")
        proc.stdin.flush()
        if ident is not None:
            reply = json.loads(proc.stdout.readline())
            assert reply["id"] == ident
            return reply

    try:
        proc.stdin.write(b"{\n" + b"x" * ((1 << 20) + 1) + b"\n")
        proc.stdin.flush()
        assert json.loads(proc.stdout.readline())["error"]["code"] == -32700
        assert json.loads(proc.stdout.readline())["error"]["code"] == -32600
        assert rpc("tools/list")["error"]["code"] == -32002
        assert "tools" in rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]["capabilities"]
        rpc("notifications/initialized", ident=None)
        tools = rpc("tools/list", ident='a"b')["result"]["tools"]
        names = {item["name"] for item in tools}
        assert "project.get" in names and "undo" not in names and "asset.ingest" not in names
        assert rpc("unknown")["error"]["code"] == -32601
        assert rpc("tools/call", {"name": "project.get", "arguments": {"args": [9]}})["error"]["code"] == -32602
        assert rpc("tools/call", {"name": "undo"})["result"]["isError"]
        project = rpc("tools/call", {"name": "project.get"}, ident=0)["result"]
        assert json.loads(project["content"][0]["text"])["result"]["id"] == "demo"
        run("revoke", reader["id"])
        assert rpc("tools/call", {"name": "project.get"})["result"]["isError"]
        assert rpc("tools/list")["error"]["code"] == -32001
        proc.stdin.close()
        assert proc.wait(timeout=5) == 0
    finally:
        stop(proc)


def check():
    run("project.create", "demo")
    run("grant", "read,paid", ok=False)
    reader = run("grant", "read")
    editor = run("grant", "read,edit")
    files = run("grant", "read,files,export")
    session = run("grant", "read,session=desktop")
    run("grant", "read,session=../other", ok=False)
    state = dict(screen="Video", selected="c", frame=7, zoom=100)
    run("session.set", "desktop", json.dumps(state))
    path = Path(reader["socket"])
    assert path == Path(editor["socket"])
    assert stat.S_IMODE(path.parent.stat().st_mode) == 0o700
    path.parent.chmod(0o755)
    run("grant", "read", ok=False)
    path.parent.chmod(0o700)
    Path("copy").mkdir()
    os.chdir("copy")
    run("project.create", "demo")
    other = run("grant", "read")
    assert other["socket"] != str(path)
    os.chdir("..")
    server = start(path)
    try:
        assert wire(path, other, "project.get")["error"]["code"] == "denied"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        run("serve", ok=False)
        malformed(path, reader)
        assert wire(path, reader, "session.snapshot", "desktop")["error"]["code"] == "denied"
        assert wire(path, session, "session.snapshot", "other")["error"]["code"] == "denied"
        assert wire(path, session, "session.snapshot", "desktop")["result"]["session"] == state
        assert wire(path, session, "session.set", "desktop", "{}")["error"]["code"] == "denied"
        run("call", "project.get", ok=False)
        assert run("call", "project.get", token=reader["token"])["result"] == run("project.get")
        for grant, op, args in [
            (reader, "undo", []), (reader, "clip.put", ["{}"]),
            (editor, "asset.ingest", ["a", "/missing"]),
            (editor, "asset.relink", ["a", "/missing"]),
            (editor, "export", ["example"]), (editor, "node.run", []),
            (editor, "node.confirm", ["unknown", "99"]),
            (editor, "batch", ['[["node.confirm","unknown","99"]]']),
            (editor, "grant", ["read"]), (editor, "--revision", ["0", "undo"]),
            (editor, "batch", ['[["asset.ingest","a","/missing"]]']),
            (editor, "batch", ['[["node.run","id"]]']),
            (editor, "batch", ['[["batch","[]"]]']),
        ]:
            assert wire(path, grant, op, *args, revision=0)["error"]["code"] == "denied"
        assert wire(path, editor, "undo")["error"]["code"] == "revision_required"
        permitted = {x["name"] for x in wire(path, files, "command.list")["result"]}
        assert {"asset.ingest", "asset.relink", "export", "reel.part", "reel.finish"} <= permitted
        assert "undo" not in permitted
        assert wire(path, files, "asset.ingest", "a", "missing.png", revision=0)["error"]["code"] == "command_failed"
        assert wire(path, files, "export", "../invalid", id="export", revision=0)["error"]["code"] == "command_failed"
        commands = json.dumps([
            ["asset.title", "t", "Private title"], ["clip.add", "c", "t", "0", "0", "4"],
            ["node.create", "prompt", "prompt", "Private prompt", "10", "20"],
            ["node.create", "art", "image", "", "0", "0"], ["node.connect", "prompt", "art"],
        ])
        first = wire(path, editor, "batch", commands, revision=0)
        assert first["result"]["revision"] == 1, first
        assert wire(path, reader, "node.get", "art")["result"]["inputs"] == ["prompt"]
        assert wire(path, reader, "capabilities")["result"] == run("capabilities")
        assert wire(path, editor, "node.quote", "art")["error"]["code"] == "denied"
        assert wire(path, editor, "undo", revision=0)["error"]["code"] == "id_conflict"
        assert wire(path, editor, "undo", revision=0, id="stale")["error"]["code"] == "command_failed"
        assert wire(path, reader, "events.watch")["result"]["revision"] == 1
        assert wire(path, reader, "project.get", "0")["result"]["revision"] == 0
        assert wire(path, reader, "resource.get", "file:///etc/passwd")["error"]["code"] == "command_failed"
        assert wire(path, reader, "render", "0", "all", "manifest")["result"]["revision"] == 1
    finally:
        stop(server)
    assert run("call", "project.get", token=reader["token"], ok=False)["error"]["code"] == "unavailable"
    server = start(path)
    try:
        assert wire(path, editor, "batch", commands, revision=0) == first
        mcp_edit(editor, commands, first)
        assert run("project.get")["revision"] == 1
        assert run("call", "--id", "back", "--revision", "1", "undo",
                   token=editor["token"])["result"]["revision"] == 2
        # Simulate an interrupted commit after the intent was durably recorded.
        record = next(p for p in path.parent.glob("request-*") if '"id":"back"' in p.read_text())
        record.write_bytes(record.read_bytes().split(b"\n")[0] + b"\n")
        assert wire(path, editor, "undo", id="back", revision=1)["error"]["code"] == "pending"
        assert run("project.get")["revision"] == 2
        mcp(reader)
        # Exercise short writes and a lost reply on a payload larger than the socket buffer.
        large = json.dumps([["asset.title", f"title{i}", "x" * 8000] for i in range(48)])
        intent = dict(version=1, id="large", token=editor["token"], project="demo",
                      op="batch", args=[large], revision=2)
        with connect(path) as client:
            client.sendall(frame(json.dumps(intent).encode()))
        assert wire(path, editor, "batch", large, id="large", revision=2)["result"]["revision"] == 3
        assert len(wire(path, files, "project.get")["result"]["assets"]) == 48
        run("revoke", editor["id"])
        assert wire(path, editor, "batch", commands, revision=0)["error"]["code"] == "denied"
        audit = (path.parent / "audit.jsonl").read_text()
        assert "denied" in audit and "revoke" in audit and "Private title" not in audit
        for file in path.parent.iterdir():
            if file.is_file():
                data = file.read_bytes()
                assert reader["token"].encode() not in data and editor["token"].encode() not in data
    finally:
        stop(server)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=os.environ.get("RB_TEST_TMP", "/tmp")) as scratch:
        os.environ["HOME"] = scratch
        os.chdir(scratch)
        Path("project").mkdir()
        os.chdir("project")
        check()
    print("Transport passed")
