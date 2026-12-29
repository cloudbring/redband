"""Encode the two plates and the independently editable transparent title."""
import subprocess as sp
from pathlib import Path

engine = Path('../redband').resolve()
raw = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '320x180', '-r', '24', '-i', '-']
ff = ['ffmpeg', '-v', 'error', '-y']
base = b''.join(Path(name + '.rgba').read_bytes() * 120 for name in ('first', 'second'))
sp.run(ff + raw + ['-f', 's16le', '-ar', '48000', '-ac', '1', '-i', 'audio.pcm',
                   '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', 'input.mp4'],
       input=base, check=True)
group = sp.check_output([engine, 'raw', 'group', '12'])
sp.run(ff + raw + ['-frames:v', '1', 'card.png'], input=group, check=True)
