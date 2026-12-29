"""Two independent microphone tracks, cut and joined on a fractional clock."""
import array
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import wave

rb = Path(sys.argv[1]).resolve()

def run(*a):
    return json.loads(sp.check_output([rb,*a]))

with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    run("project.create","interview","24000","1001","1920","1080")
    for i, name in enumerate(["host","guest"]):
        path = name+".wav"
        sp.check_call(["ffmpeg","-v","error","-f","lavfi","-i",f"sine=f={440*(i+1)}:r=48000:d=8",path])
        run("asset.ingest",name,path)
    rows = [dict(at=i*36,duration=36,offset=i*36,mic=mic)
            for i,mic in enumerate(["host","guest","mute","both"])]
    run("audio.dialogue","mix","host","guest",json.dumps(rows))
    path = run("project.get")["assets"][-1]["path"]
    with wave.open(path) as wav:
        assert wav.getframerate() == 48000
        n = 36*2002
        assert abs(wav.getnframes()-4*n) <= 1
        samples = array.array("h",wav.readframes(n*4))
        assert max(map(abs,samples[n*2+1000:n*3-1000])) < 3
        for i in (0,1):
            segment = samples[i*n+1000:(i+1)*n-1000]
            pitch = sum(x<0<=y for x,y in zip(segment,segment[1:]))*48000/len(segment)
            assert abs(pitch-440*(i+1)) < 2
    bad = sp.run([rb,"audio.dialogue","other","host","guest",json.dumps(rows[1:])],capture_output=True)
    assert bad.returncode != 0 and "error" in json.loads(bad.stdout)
    print("Dialogue timing, mic selection and silence passed.")

    # An offset cue crosses a one-second mix buffer boundary. Verify both
    # the silent lead and the exact duration after loudness normalization.
    with wave.open("silent.wav","wb") as w:
        w.setparams((1,2,48000,144000,"NONE","NONE"))
        w.writeframes(bytes(288000))
    run("asset.ingest","silence","silent.wav")
    cue = dict(src="host", at=42000, offset=12000, points=[
        dict(sample=0, gain=150000), dict(sample=6000, gain=500000),
        dict(sample=24000, gain=500000), dict(sample=36000, gain=0)])
    run("audio.effects","score","silence",json.dumps([cue]))
    with wave.open(run("project.get")["assets"][-1]["path"]) as w:
        assert w.getnframes() == 144000
        pcm = array.array("h", w.readframes(144000))
        assert max(map(abs, pcm[:41500])) < 5
        assert max(map(abs, pcm[79000:])) < 5
        assert min(max(map(abs,pcm[i:i+2000])) for i in range(44000,72000,2000)) > 500
    print("Sound cue timing and gain ramps passed.")
