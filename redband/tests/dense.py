"""Repeated 4K stills and a section above the pinned renderer's texture limit."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

rb = Path(sys.argv[1]).resolve()


def call(*args):
    out = subprocess.run([rb, *args], capture_output=True, timeout=300)
    assert out.returncode == 0, (out.stdout[:500], out.stderr[:500])
    return json.loads(out.stdout)


with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    start = time.monotonic()
    call("project.create", "dense", "24", "1", "3840", "2160")
    subprocess.check_call(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                           "sine=frequency=220:sample_rate=48000:d=2", "mix.wav"])
    subprocess.check_call(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                           "testsrc2=size=3840x2160:rate=24:duration=1",
                           "-threads", "2", "-start_number", "0", "a%d.png"])
    edits = [["asset.ingest", "mix", "mix.wav"], ["clip.add", "sound", "mix", "1", "0", "48"]]
    for i in range(24):
        edits += [["asset.ingest", f"a{i}", f"a{i}.png"],
                  ["clip.add", f"image{i}", f"a{i}", "0", str(i+24), "1"]]
    edits.append(["clip.add", "intro", "a0", "0", "0", "24"])
    call("batch", json.dumps(edits))
    for t in ("0", "35", "36", "47"):
        assert not call("render", t, "all")["cached"]
        assert call("render", t, "all")["cached"]
    normal = call("reel.part", "24", "0")
    part = call("reel.part", "24", "1")
    assert Path(part["path"]).with_suffix(".ffconcat").exists()
    assert call("reel.part", "24", "0")["cached"]
    def clock(path):
        return subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                        "-show_entries", "stream=time_base", "-of", "csv=p=0", path])
    assert clock(normal["path"]) == clock(part["path"])
    receipt = call("reel.finish", "24", "dense")
    assert receipt["frames"] == 48
    subprocess.check_call(["ffmpeg", "-v", "error", "-xerror", "-i", receipt["path"],
                           "-f", "null", "-"])
    stamps = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                      "-show_entries", "packet=pts_time", "-of", "csv=p=0", receipt["path"]])
    pts = sorted(float(x) for x in stamps.splitlines())
    assert len(pts) == 48 and all(abs(t-i/24) < .0001 for i,t in enumerate(pts))
    print("4K split, cache, join and decode passed in", round(time.monotonic()-start, 2), "s")
