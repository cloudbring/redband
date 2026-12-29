"""Optional end-to-end variant with an editable Redband project and Bloodshot export."""
import argparse
import json
from pathlib import Path
import subprocess

from check import audit


def create(engine, folder, seconds):
    def rb(*args):
        result = subprocess.check_output([engine, *args], cwd=folder, text=True)
        return json.loads(result)

    folder.mkdir()
    rb("project.create", "sync", "24", "1", "320", "180")
    frames = seconds * 24
    for i, pattern in enumerate(("testsrc2", "testsrc")):
        vid, tone = f"v{i}", f"a{i}"
        offset = i * 48
        start = offset * 2000
        channel = "c0=c0|c1=0*c0" if i == 0 else "c0=0*c0|c1=c0"
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-n",
            "-f", "lavfi", "-i", f"{pattern}=size=160x180:rate=24:duration={seconds}",
            "-f", "lavfi", "-i", f"sine=frequency={440 * (i+1)}:sample_rate=48000:duration={seconds}",
            "-map", "0:v", "-vf", f"drawbox=c=white:t=fill:enable='between(mod(n,120),{offset},{offset+5})'",
            "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-g", "24",
            "-pix_fmt", "yuv420p", f"{vid}.mp4",
            "-map", "1:a", "-af", f"aeval='val(0)*between(mod(n,240000),{start},{start+11999})',"
            f"aformat=channel_layouts=mono,pan=stereo|{channel}", f"{tone}.wav"
        ], cwd=folder, check=True)
        rb("asset.ingest", vid, f"{vid}.mp4")
        rb("asset.ingest", tone, f"{tone}.wav")
        rb("clip.put", json.dumps(dict(id=f"video{i}", src=vid, track=i, at=0,
                                        duration=frames, x=160*i, width=160, height=180)))
        rb("clip.add", f"sound{i}", tone, str(2+i), "0", str(frames))
    assert len(rb("project.get")["clips"]) == 4
    receipt = rb("export", "sync")
    print(receipt, flush=True)
    assert receipt["frames"] == frames
    audit(folder / receipt["path"], frames)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("engine", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--seconds", type=int, default=600)
    args = parser.parse_args()
    create(args.engine.resolve(), args.folder.resolve(), args.seconds)
