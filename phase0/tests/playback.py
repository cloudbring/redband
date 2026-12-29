"""Run the real window and audio device, including the scripted backward seek."""
import re
import subprocess

run = subprocess.run(['../play'], check=True, timeout=30, stdout=subprocess.PIPE, text=True)
print(run.stdout, end='')
metrics = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', run.stdout)}
if not {'prime_us', 'seek_us', 'drops', 'stalls', 'max_queue_lag_us'} <= metrics.keys():
    raise SystemExit('Playback ended before the scripted seek and replay finished.')
if metrics['drops'] or metrics['stalls'] or metrics['max_queue_lag_us'] * 24 > 1_000_000:
    raise SystemExit('Playback dropped a frame, stalled, or lagged the audio queue by over one frame.')
