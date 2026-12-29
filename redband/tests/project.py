"""Cross-platform production project, transfer and long-form section regression."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

binary = Path(sys.argv[1]).resolve()

def call(*args, fail=False):
    proc = sp.run([binary, *args], capture_output=True, timeout=180)
    assert (proc.returncode != 0) == fail, (args, proc.stdout, proc.stderr)
    value = json.loads(proc.stdout)
    assert ('error' in value) == fail, value
    return value


def exercise():
    call("project.create","show","24","1","320","180")
    call("project.create","other",fail=True)
    for name, args in {
        'cam.mp4':['-f','lavfi','-i','testsrc2=s=320x180:r=24:d=4','-c:v','libx264'],
        'dialogue.wav':['-f','lavfi','-i','sine=f=330:r=48000:d=4'],
        'art.png':['-f','lavfi','-i','color=orange:s=200x180','-frames:v','1']
    }.items():
        sp.check_call(['ffmpeg','-v','error','-nostdin',*args,name])
    rows = [['asset.ingest',name.split('.')[0],name] for name in ['cam.mp4','dialogue.wav','art.png']]
    Path("imports.json").write_text(json.dumps(rows))
    call("--revision","0","batch.file","imports.json")
    call("--revision","0","batch.file","imports.json",fail=True)
    for invalid in [{"mask":"dialogue"},{"mask":"cam","offset":91},{"motion":[{"at":4},{"at":3}]}]:
        call("clip.put",json.dumps(dict(id="broken",src="art",track=1,at=0,duration=12,**invalid)),fail=True)
    call("--revision","0","asset.title","test","Wrong revision",fail=True)
    call("batch",json.dumps([["clip.add","intro","cam","0","0","32"],["clip.split","intro","37","bad"]]),fail=True)
    state = call("project.get")
    assert not state["clips"] and state["revision"] == 1
    Path(state["assets"][0]["path"]).unlink()
    call("asset.relink","cam","dialogue.wav",fail=True)
    call("asset.relink","cam","cam.mp4")
    panels = [{"id":"one","src":"art","at":24,"duration":24,"motion":"push","group":"intro","prompt":"The signed chart"}]
    story = dict(presenter="cam", voice="dialogue", duration=96, panel_width=200, panels=panels)
    call("story.compose",json.dumps(story))
    assert call("node.get","brief_one")["text"] == "The signed chart"
    assert call("node.get","art_one")["selected"] == "art"
    call("clip.replace","panel_one","cam")
    assert next(c for c in call("project.get")["clips"] if c["id"] == "panel_one")["node"] == ""
    call("undo")
    call("clip.split","panel_one","36","two")
    assert call("project.get")["clips"][-1]["motion"][0]["at"] == -12
    call("undo")
    call("redo")
    call("undo")
    before = call("project.get")
    call("session.set","desktop",json.dumps(dict(screen="Video",selected="panel_one",frame=25,zoom=110)))
    assert call("session.snapshot","desktop")["session"]["frame"] == 25
    Path("project.json").write_bytes(b'{"interrupted"')
    call("project.get",fail=True)
    call("project.recover",str(before["revision"]))
    assert before == call("project.get")
    call("project.recover","0",fail=True)
    call("reel.finish","48","episode",fail=True)
    for i in ("0","1"):
        assert not call("reel.part","48",i)["cached"]
        assert call("reel.part","48",i)["cached"]
    movie = call("reel.finish","48","episode")
    assert movie["frames"] == 96
    probe = json.loads(sp.check_output(["ffprobe","-v","error","-show_streams","-of","json",movie["path"]]))
    assert {s['codec_type'] for s in probe['streams']} == {'audio','video'}
    assert all(abs(float(s["duration"])-4) < 1/24 for s in probe["streams"]), probe
    # The alternate stem uses the same picture cache, with explicit source
    # selection on the export. An invalid envelope never commits a revision.
    cue = dict(src="dialogue", at=36000, offset=200,
               points=[dict(sample=0, gain=0), dict(sample=48000, gain=500000)])
    call("audio.effects","mix","dialogue",json.dumps([dict(cue,at=192000)]),fail=True)
    call("audio.effects","mix","dialogue",json.dumps([dict(cue,points=cue["points"][::-1])]),fail=True)
    call("audio.effects","mix","dialogue",json.dumps([cue]))
    assert Path("jobs/effects-mix.json").exists()
    call("reel.finish","48","other","art",fail=True)
    alternate = call("reel.finish","48","other","mix")
    assert movie["sections"] == alternate["sections"]
    assert movie["audio"] != alternate["audio"]
    call("clip.remove","panel_one")
    assert not call("reel.part","48","0")["cached"]
    assert call("reel.part","48","1")["cached"]
    call("undo")
    still = call("render","30","all")
    data = sp.check_output([binary,"render","30","all","--raw"])
    assert data == Path(still["path"]).read_bytes() and data.startswith(b'\x89PNG')
    fixture = os.getenv('RB_TRANSFER')
    if fixture:
        dest = Path(fixture)
        dest.mkdir()
        for directory in ["media","history","sessions","exports","jobs"]:
            shutil.copytree(directory,dest/directory)
        shutil.copy("project.json",dest)
    print("Project, relink, batch, motion, recovery, section reuse and sound passed.",hashlib.sha256(data).hexdigest())

with tempfile.TemporaryDirectory() as directory:
    os.chdir(directory)
    exercise()
