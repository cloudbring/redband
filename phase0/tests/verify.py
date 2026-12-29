"""Check the decoded movie, including the audible change at the cut."""
import array
import hashlib
import json
import subprocess as sp
from pathlib import Path

streams = json.loads(sp.check_output([
    'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', 'export.mp4'
]))['streams']
video, audio = [next(s for s in streams if s['codec_type'] == k) for k in ('video', 'audio')]
assert video['r_frame_rate'] == '24/1' and audio['sample_rate'] == '48000'
assert all(abs(float(s['duration']) - 10) < 1 / 24 for s in (video, audio))
frames = json.loads(sp.check_output([
    'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'frame=pts',
    '-of', 'json', 'export.mp4'
]))['frames']
num, den = map(int, video['time_base'].split('/'))
assert len(frames) == 240
for n, frame in enumerate(frames):
    # Stay within one timestamp tick, including when one tick is a whole frame.
    assert abs(frame['pts'] * num * 24 - n * den) < num * 24, (n, frame['pts'])
pixels = Path('preview.rgba').read_bytes()
assert len(pixels) == 240 * 230400
for n in range(240):
    at = n * 230400
    assert (pixels[at + (80 * 320 + 82) * 4] > 200) == (12 <= n < 24), n
    assert max(abs(a-b) for a, b in zip(pixels[at:at + 3], (22, 40, 70) if n < 120
                                         else (23, 95, 87))) < 12, n
pcm = array.array('h', Path('preview.pcm').read_bytes())
assert len(pcm) >= 480000
for frame, rate in [(119, 440), (120, 660)]:
    part = pcm[frame * 2000:(frame + 1) * 2000]
    crossings = sum(a <= 0 < b for a, b in zip(part, part[1:]))
    assert max(part) > 300 and abs(crossings - rate / 24) < 2, crossings
print('240 frames, title 12–23, picture and tone cut at 120')
print('Reference', hashlib.sha256(sp.check_output(['../redband', 'describe', 'frame', '12'])).hexdigest())
