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
