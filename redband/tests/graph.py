"""Run standalone against an absolute or relative rb executable. No vendor requests."""
import base64
import http.server
import json
import os
from pathlib import Path
import ssl
import subprocess as sp
import sys
import tempfile
import threading

binary = Path(sys.argv[1]).resolve()
env = {**os.environ, "REDBAND_PRETEND": "1"}
marker = "synthetic-local-only"


def rb(*args, fail=False):
    result = sp.run([binary, *map(str, args)], capture_output=True, env=env, timeout=18)
    assert marker.encode() not in result.stdout + result.stderr
    assert (result.returncode != 0) == fail, (args, result)
    data = json.loads(result.stdout or "{}")
    assert ("error" in data and bool(data["error"])) == fail, (args, data)
    return data


def node(name, kind, text):
    rb("node.create", name, kind, text, 10, 20)


def confirm(q, **kwargs):
    return rb("node.confirm", q["id"], q["max_cents"], **kwargs)


def status(q):
    return rb("node.status", q["id"])


def local():
    rb("project.create", "trial")
    rb("asset.ingest", "ref", Path("../ref.png").resolve())
    node("r", "reference", "ref")
    node("p", "prompt", 'light\n"blue"')
    node("a", "image", "dawn")
    node("b", "google", "variation")
    node("v", "video", "zoom in")
    for source, target in [("p", "a"), ("r", "a"), ("a", "b"), ("b", "v")]:
        rb("node.connect", source, target)
    sp.check_call(["ffmpeg", "-v", "error", "-i", "../ref.png", "bad.bmp"])
    rb("asset.ingest", "bmp", "bad.bmp")
    node("badref", "reference", "bmp")
    rb("node.connect", "badref", "b")
    rb("node.quote", "v", fail=True)
    rb("node.disconnect", "badref", "b")
    rb("node.connect", "b", "a", fail=True)
    rb("node.connect", "a", "v", fail=True)
    env["REDBAND_PRETEND"] = ""
    q = rb("node.quote", "v")
    assert all(s["missing_key"] for s in q["steps"])
    confirm(q, fail=True)
    env["REDBAND_PRETEND"] = "1"
    q = rb("node.quote", "v")
    assert q["max_cents"] == 53 and q["steps"][0]["prompt"] == 'light\n"blue"\ndawn'
    rb("node.confirm", q["id"], 52, fail=True)
    rb("node.deny", q["id"])
    confirm(q, fail=True)
    q = rb("node.quote", "v")
    rb("node.set", "p", "new light")
    confirm(q, fail=True)
    q = rb("node.quote", "v")
    confirm(q)
    confirm(q, fail=True)
    assert status(q)["state"] == "pending" and status(q)["settled"] == 11
    rb("node.cancel", q["id"])
    assert rb("node.poll", q["id"])["state"] == "cancelled"
    q = rb("node.quote", "v")
    assert [s["cached"] for s in q["steps"]] == [True, True, False]
    confirm(q)
    before = Path("project.json").read_bytes()
    rb("node.poll", q["id"])
    assert status(q)["state"] == "complete" and status(q)["reserved"] == 0
    assert rb("node.get", "v")["selected"]
    # Simulate exiting after writing the result receipt and before committing.
    Path("project.json").write_bytes(before)
    rb("node.poll", q["id"])
    assert rb("node.quote", "v")["max_cents"] == 0
    first = rb("node.get", "a")["selected"]
    rb("clip.add", "cut", first, 0, 0, 24)
    rb("node.pin", "a", "cut")
    confirm(rb("node.quote", "a", "new"))
    second = rb("node.get", "a")["selected"]
    assert rb("project.get")["clips"][0]["src"] == first != second
    assert [a["id"] for a in rb("node.compare", "a", first, second)["takes"]] == [first, second]
    rb("node.pin", "a", "cut", second)
    assert rb("project.get")["clips"][0]["src"] == second
    rb("undo")
    assert rb("project.get")["clips"][0]["src"] == first
    rb("redo")
    assert rb("project.get")["clips"][0]["src"] == second
    rb("node.select", "a", first)
    assert rb("node.quote", "v")["max_cents"] == 0
    rb("node.set", "b", "another variation")
    assert [s["cached"] for s in rb("node.quote", "v")["steps"]] == [True, False, False]
    rb("node.set", "p", "sunset")
    assert rb("node.quote", "v")["max_cents"] == 53


class Fixture(http.server.BaseHTTPRequestHandler):
    posts = []
    mode = "ok"

    def log_message(self, *args):
        pass

    def respond(self, data):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.posts.append(self.path)
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        image = base64.b64encode(Path("../ref.png").read_bytes()).decode()
        if self.path == "/v1beta/interactions":
            assert self.headers["x-goog-api-key"] == marker
            assert data["input"][1]["data"] == image and data["store"] is False
            return self.respond({"usage": {"total_input_tokens": 400,
                                            "output_tokens_by_modality": [{"modality": "image", "tokens": 1120}]},
                                 "steps": [{"content": [{"type": "image", "data": image}]}]})
        assert self.headers["Authorization"] == f"Bearer {marker}"
        if self.path == "/v1/images/edits":
            assert data["images"][0]["image_url"] == "data:image/png;base64," + image
            if self.mode == "error":
                return self.respond({"error": {"message": marker}})
            if self.mode == "interrupted":
                self.close_connection = True
                return
            return self.respond({"data": [{"b64_json": image}],
                                 "usage": {"input_tokens_details": {"text_tokens": 60, "image_tokens": 0},
                                           "output_tokens": 1300}})
        assert self.path == "/image-to-video/kling-3.0"
        assert data["contents"][1]["type"] == "first_frame"
        return self.respond({"code": 0, "data": {"id": "job1"}})

    def do_GET(self):
        if self.path == "/tasks?task_ids=job1":
            assert self.headers["Authorization"] == f"Bearer {marker}"
            return self.respond({"code": 0, "data": [{"id": "job1", "status": "succeeded",
                                 "billing": [{"charge_type": "unit", "package_type": "video", "amount": "3"}],
                                 "outputs": [{"url": "/results/job1.mp4"}]}]})
        assert self.path == "/results/job1.mp4" and "Authorization" not in self.headers
        self.respond(Path("../test.mp4").read_bytes())


def https(root):
    env.update(REDBAND_PRETEND="https", REDBAND_FIXTURES=str(root))
    sp.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
            "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
            "-addext", "extendedKeyUsage=serverAuth", "-keyout", str(root / "key.pem"),
            "-out", str(root / "ca.pem")], check=True, stderr=sp.PIPE)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(root / "ca.pem", root / "key.pem")
    for service in ("openai", "google", "kling"):
        path = root / (service + ".key")
        path.write_text(marker + "\n")
        path.chmod(0o600)
    with http.server.HTTPServer(("127.0.0.1", 0), Fixture) as server:
        env["REDBAND_FIXTURE_PORT"] = str(server.server_port)
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            for mode, expected in [("error", "failed"), ("interrupted", "check-run")]:
                Fixture.mode = mode
                q = rb("node.quote", "a")
                confirm(q)
                assert status(q)["state"] == expected, status(q)
                confirm(q, fail=True)
                rb("node.poll", q["id"])
            assert len(Fixture.posts) == 2
            Fixture.mode = "ok"
            q = rb("node.quote", "v")
            confirm(q)
            assert status(q)["state"] == "pending", status(q)
            rb("node.poll", q["id"])
            assert status(q)["state"] == "complete", status(q)
            assert rb("node.quote", "v")["max_cents"] == 0
            assert len(Fixture.posts) == 5
            assert status(q)["settled"] == 50 and status(q)["estimated_steps"] == 0, status(q)
            for f in Path(".").rglob("*"):
                if f.is_file():
                    assert marker.encode() not in f.read_bytes(), f
        finally:
            server.shutdown()


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    (root / "project").mkdir()
    os.chdir(root / "project")
    sp.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=160x90",
            "-frames:v", "1", "../ref.png"], check=True)
    sp.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=d=1:s=160x90",
            "-c:v", "libx264", "../test.mp4"], check=True)
    env["HOME"] = str(root)
    env["REDBAND_CREDENTIAL_DIR"] = str(root / "mock-keys")
    local()
    https(root)
    # No vendor submission. Test the explicit refusal with no approved amount,
    # isolated credentials, no fourth argument and no real credential lookup.
    del env["REDBAND_PRETEND"]
    env["REDBAND_PERSONAL"] = "1"
    q = rb("node.quote", "a")
    assert "may exceed" in q["billing"] and q["steps"][0]["missing_key"]
    confirm(q, fail=True)
    rb("node.deny", q["id"])
    # An explicit pretend flag always overrides personal configuration.
    env["REDBAND_PRETEND"] = "1"
    assert rb("node.quote", "v")["transport"] == "pretend"
    print("Graph history, quotes, recovery and three local HTTPS routes passed.")
