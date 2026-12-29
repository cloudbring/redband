"""Replay a presenter edit over the socket, revise one image and test recovery."""
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

from transport import run, start, stop, wire


def author():
    run("project.create", "fixture", "24", "1", "320", "180")
    os.environ["REDBAND_PRETEND"] = "1"
    os.environ["RB_TEST_TIMEOUT"] = "120"
    for name, src, args in [
        ("host.mp4", "testsrc2=s=320x180:r=24:d=2", ["-pix_fmt", "yuv420p"]),
        ("voice.wav", "sine=frequency=330:sample_rate=48000:d=2", []),
        ("alt.png", "color=orange:s=180x180", ["-frames:v", "1"]),
    ]:
        sp.check_call(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", src, *args, name])
    token = run("grant", "read,edit,session=desktop,files,export")
    path = token["socket"]
    owner = run("grant.list")
    assert token["token"] not in json.dumps(owner)
    assert owner["grants"][0]["id"] == token["id"]
    assert owner["audit"][0]["action"] == "grant"
    proc = start(path)
    try:
        def call(op, *args, change=False):
            fields = {}
            if change:
                rev = wire(path, token, "events.watch")["result"]["revision"]
                fields = dict(id=f"edit-{op.replace('.', '-')}-{rev}", revision=rev)
            data = wire(path, token, op, *args, **fields)
            assert "result" in data, data
            return data["result"]

        for name in ["host.mp4", "voice.wav", "alt.png"]:
            call("asset.ingest", Path(name).stem, name, change=True)
        call("batch", json.dumps([["node.create", "words", "prompt", "Example", "1", "2"],
                                  ["node.create", "art", "image", "", "3", "4"],
                                  ["node.connect", "words", "art"]]), change=True)
        # Only the owner CLI can confirm. This job always uses the offline fixture.
        quote = run("node.quote", "art")
        run("node.confirm", quote["id"], str(quote["max_cents"]))
        take = call("node.get", "art")["selected"]
        assert take
        panels = [dict(id=str(i), src=take, at=24*i, duration=24, group="intro",
                       prompt="Original prompt", motion="push") for i in range(2)]
        story = dict(presenter="host", voice="voice", duration=48, panel_width=180, panels=panels)
        call("story.compose", json.dumps(story), change=True)
        state = dict(screen="video", selected="panel_0", frame=12, zoom=100)
        call("session.set", "desktop", json.dumps(state), change=True)
        assert call("session.snapshot", "desktop")["session"] == state
        first, second = call("story.inspect", "intro")["panels"]
        old = call("render", "12", "all", "tree")
        assert call("resource.get", first["isolated"])["cached"]
        assert call("resource.get", first["preview"])["cached"]
        assert call("resource.get", first["recipe"])["item"]["src"] == take
        warm = call("resource.get", second["preview"])
        run("story.revise", "panel_0", "host", ok=False)
        assert not any(x["present"] for x in call("reel.plan", "24")["sections"])
        for i in ["0", "1"]:
            assert not run("reel.part", "24", i)["cached"]
        original = call("reel.plan", "24")["sections"]
        assert all(x["present"] for x in original)
        call("story.revise", "panel_0", "alt", change=True)
        assert call("node.get", "art_0")["takes"] == [take, "alt"]
        assert call("resource.get", first["preview"])["path"] == old["path"]
        assert call("render", "12", "all")["path"] != old["path"]
        assert call("render", "36", "all")["path"] == warm["path"]
        changed, kept = call("reel.plan", "24")["sections"]
        assert not changed["present"] and kept == original[1]
        assert run("reel.part", "24", "1")["cached"]
        assert not run("reel.part", "24", "0")["cached"]
        assert run("reel.finish", "24", "cut")["frames"] == 48
        section = Path("cache/reels") / (changed["key"] + ".mp4")
        section.write_bytes(b"incomplete")
        run("reel.finish", "24", "cut", ok=False)
        assert not run("reel.part", "24", "0")["cached"]
        assert run("cache.trim", "0")["frames"] == 0
        assert Path("exports/cut.mp4").is_file()
        assert run("node.quote", "art")["max_cents"] == 0
        assert not run("resource.get", first["preview"])["cached"]
        assert run("resource.get", first["preview"])["cached"]
        call("undo", change=True)
        assert call("story.inspect", "intro")["panels"][0]["take"] == take
        assert run("reel.part", "24", "0")["cached"]
        run("revoke", token["id"])
        assert not run("grant.list")["grants"]
        assert wire(path, token, "story.inspect", "intro")["error"]["code"] == "denied"
    finally:
        stop(proc)
    shutil.copytree(".", "../restored", ignore=shutil.ignore_patterns("cache", "exports"))
    os.chdir("../restored")
    assert not run("render", "12", "all")["cached"]
    assert run("node.quote", "art")["max_cents"] == 0


with tempfile.TemporaryDirectory(dir=os.environ.get("RB_TEST_TMP", "/tmp")) as folder:
    os.environ["HOME"] = folder
    os.environ.pop("REDBAND_PERSONAL", None)
    os.chdir(folder)
    Path("edit").mkdir()
    os.chdir("edit")
    author()
    print("Presenter workflow, scoped edit, revision, retention and restore passed.")
