"""Exercise the packaged Redband CLI and native Bloodshot without a display or a provider."""

import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile


def ffmpeg(*args):
    return sp.check_output(["ffmpeg", "-nostdin", "-v", "error", *args], timeout=60)


def pixels(path, frame=0):
    return ffmpeg("-i", path, "-vf", f"select=eq(n\\,{frame})", "-frames:v", "1",
                  "-pix_fmt", "rgba", "-f", "rawvideo", "-")


def invoke(*args, fail=False, offline=False):
    env = os.environ.copy()
    if offline:
        env["REDBAND_SHOT"] = "/no/renderer/installed"
    result = sp.run([binary, *args], text=True, capture_output=True, env=env, timeout=180)
    assert bool(result.returncode) == fail, (args, result.stdout, result.stderr)
    obj = json.loads(result.stdout)
    assert ("error" in obj) == fail, obj
    return obj


def check():
    # Independent compressed video sources, each with its own synchronized sound.
    for name, colour, hz in (("one", "red", "440"), ("two", "blue", "880")):
        ffmpeg("-f", "lavfi", "-i", f"color={colour}:s=320x180:r=24:d=2",
               "-f", "lavfi", "-i", f"sine=f={hz}:r=48000:d=2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", f"{name}.mp4")
    for name, colour, draw in (("green", "lime", "null"),
                               ("half", "black", "drawbox=x=0:y=0:w=160:h=180:color=white:t=fill")):
        ffmpeg("-f", "lavfi", "-i", f"color={colour}:s=320x180", "-vf", draw,
               "-frames:v", "1", f"{name}.png")
    width, height = (1920, 1080) if os.environ.get("RB_RENDER_HD") else (320, 180)
    invoke("project.create", "report", "24", "1", str(width), str(height))
    for path in ("one.mp4", "two.mp4", "half.png", "green.png"):
        invoke("asset.ingest", Path(path).stem, str(Path(path).resolve()))
    invoke("asset.title", "heading", "Redband")
    invoke("node.create", "greenSource", "reference", "green", "0", "0")
    commands = [
        ["clip.add", "a", "one", "0", "0", "24"],
        ["clip.add", "b", "two", "0", "24", "24", "12"],
        ["clip.audio", "b", "70", "3", "3"],
        ["clip.put", json.dumps(dict(id="card", src="green", track=1, at=4,
                                    duration=12, mask="half", group="title"))],
        ["clip.put", json.dumps(dict(id="t", src="heading", track=2, at=4,
                                    duration=12, group="title", motion=[
                                        dict(at=0, tx=-40, opacity=30, ease="smooth"),
                                        dict(at=11, tx=40)]))],
    ]
    invoke("batch", json.dumps(commands))
    manifest = invoke("render", "8", "all", "manifest", offline=True)
    assert manifest["path"] == "" and not manifest["cached"]
    full = invoke("render", "8", "all", "tree")
    assert [item["id"] for item in full["inputs"]] == ["a", "card", "t"]
    assert Path(full["path"]).is_file() and not full["alpha"]
    assert sp.check_output([binary, "render", "8", "all", "--raw"]) == Path(full["path"]).read_bytes()
    assert invoke("resource.get", full["details"])["item"]["rate"] == [24, 1]
    clip = invoke("resource.get", full["inputs"][1]["uri"], offline=True)
    assert invoke("resource.get", clip["details"])["item"]["mask"] == "half"
    node = invoke("render", "4", "node:greenSource", offline=True)
    assert node["cached"]
    ref = invoke("resource.get", node["details"])
    assert ref["item"]["text"] == "green"
    assert invoke("resource.get", ref["links"][0])["item"]["id"] == "green"
    assert [item["op"] for item in clip["inputs"]] == ["source", "luma"]
    mask = invoke("resource.get", clip["inputs"][1]["uri"], offline=True)
    source = invoke("resource.get", clip["inputs"][0]["uri"], offline=True)
    assert mask["frame"] == 8 and source["frame"] == 4
    rgba = pixels(clip["path"])
    assert len(rgba) == width * height * 4 and rgba[1] > 210 and rgba[3] > 240 and rgba[width * 4 - 1] < 8
    group = invoke("render", "8", "group:title")
    subset = invoke("render", "8", "layers:t,card", offline=True)
    assert group["alpha"] and subset["cached"] and group["path"] == subset["path"]
    assert invoke("render", "8", "layer:t")["inputs"][0]["id"] == "heading"
    assert invoke("render", "8", "all", offline=True)["cached"]
    # Ordered, half-open, and shared between single reads and ranges.
    page = invoke("render", "24,23:25,8", "all")["frames"]
    assert [f["frame"] for f in page] == [24, 23, 24, 8]
    assert page[2]["cached"] and page[3]["cached"]
    assert pixels(page[1]["path"])[0] > 220 and pixels(page[0]["path"])[2] > 220
    invoke("asset.title", "heading", "Modified")
    assert invoke("render", "24", "all", offline=True)["cached"]
    assert invoke("render", "8", "layer:card", offline=True)["cached"]
    assert invoke("resource.get", full["uri"], offline=True)["path"] == full["path"]
    revised = invoke("render", "8", "all")
    assert revised["path"] != full["path"] and not revised["cached"]
    Path(revised["path"]).write_bytes(b"interrupted")
    assert not invoke("render", "8", "all")["cached"]
    assert invoke("cache.status")["bytes"] > 0
    assert invoke("cache.trim", "0")["frames"] == 0
    assert not invoke("render", "8", "all")["cached"]
    for args in [("render", "0:99999", "all"), ("render", "8", "group:unknown"),
                 ("render", "48", "all"), ("resource.get", full["uri"].replace("report", "other")),
                 ("export", "../outside"), ("export", "bad", "13:12")]:
        invoke(*args, fail=True)
    result = invoke("export", "review", "12:36")
    assert result == json.loads(Path("exports/review.json").read_text())
    assert result == invoke("export", "review", "12:36", offline=True)
    assert result["frames"] == 24 and result["range"] == [12, 36]
    metadata = json.loads(sp.check_output(["ffprobe", "-v", "error", "-of", "json",
                                          "-show_streams", result["path"]]))["streams"]
    video = next(s for s in metadata if s["codec_type"] == "video")
    audio = next(s for s in metadata if s["codec_type"] == "audio")
    assert video["width"] == width and video["height"] == height
    assert int(video["nb_frames"]) == 24 and video["codec_name"] == "h264"
    assert abs(float(audio["duration"]) - 1) <= 1 / 24
    assert pixels(result["path"], 11)[0] > 210 and pixels(result["path"], 12)[2] > 210
    assert Path(invoke("export.plan")["path"]).is_file()
    print("Passed layered Redband preview, cache recovery, provenance, edit and range export.")


if __name__ == "__main__":
    binary = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="rb-render-") as folder:
        os.chdir(folder)
        check()
