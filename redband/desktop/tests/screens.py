"""Offline GUI acceptance. The provided output directory must be empty."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

root = Path(sys.argv[1]).resolve()
root.mkdir(exist_ok=True)
assert not list(root.iterdir()), 'Supply an empty directory'
os.chdir(root)
# Grants belong outside the project, including in a disposable test.
test_home = tempfile.TemporaryDirectory(prefix='redband-desktop-')
if sys.platform == 'linux' and 'XAUTHORITY' not in os.environ:
    os.environ['XAUTHORITY'] = str(Path.home() / '.Xauthority')
os.environ['HOME'] = test_home.name
os.environ['REDBAND_PRETEND'] = '1'
os.environ.pop('REDBAND_SNAPSHOT', None)
gui = os.environ['REDBAND_DESKTOP']
engine = os.environ['REDBAND_BIN']


def rb(*args):
    raw = subprocess.check_output([engine, *args])
    return json.loads(raw)


def view(screen, selected='', zoom=100):
    rb('session.set', 'desktop', json.dumps(dict(screen=screen, selected=selected, frame=13, zoom=zoom)))


def capture(name):
    start = time.monotonic()
    subprocess.run([gui], env=dict(os.environ, REDBAND_SNAPSHOT=name + '.png'), check=True, timeout=30)
    png = Path(name + '.png').read_bytes()
    assert png[:8] == b'\x89PNG\r\n\x1a\n' and len(png) > 5000
    print(name, len(png), round(1000 * (time.monotonic() - start)), 'ms including app launch', flush=True)


def fixture():
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi', '-i',
                    'testsrc2=size=320x180:rate=24:duration=4', '-c:v', 'libx264', 'fixture.mp4'], check=True)
    rb('project.create', 'Studio')
    rb('asset.ingest', 'Interview', str(root / 'fixture.mp4'))
    rb('asset.title', 'LowerThird', 'The interview')
    rb('clip.add', 'intro', 'Interview', '0', '0', '96')
    rb('clip.add', 'lower', 'LowerThird', '1', '10', '52')
    rb('batch', json.dumps([
        ['node.create', 'brief', 'prompt', 'A paper boat at dawn', '248', '117'],
        ['node.create', 'frame', 'image', 'Warm key light', '548', '117'],
        ['node.create', 'cut', 'video', 'Follow the boat', '850', '234'],
        ['node.connect', 'brief', 'frame'],
        ['node.connect', 'frame', 'cut'],
    ]))
    q = rb('node.quote', 'frame', 'new')
    assert q['transport'] == 'pretend'
    rb('node.confirm', q['id'], str(q['max_cents']))
    assert rb('project.get')['nodes'][1]['selected']
    rb('grant', 'read,edit,session=desktop')
    assert len(rb('grant.list')['grants']) == 1


def stress():
    # 500 nodes and 1,000 valid, directed input connections.
    commands = []
    for i in range(500):
        commands.append(['node.create', f'asset{i}', 'prompt' if i < 250 else 'image',
                         f'Shot {i}', str(245 + (i % 25) * 265), str(25 + (i // 25) * 191)])
        if i >= 250:
            for k in range(4):
                commands.append(['node.connect', f'asset{(i + k) % 250}', f'asset{i}'])
    for start in range(0, len(commands), 300):
        rb('batch', json.dumps(commands[start:start+300]))
    data = rb('project.get')
    assert len(data['nodes']) == 500 and sum(len(n['inputs']) for n in data['nodes']) == 1000
    view('Canvas', 'asset262', 35)
    capture('Graph500')


if __name__ == '__main__':
    fixture()
    for screen, selected in [('Home', ''), ('Library', ''), ('Canvas', 'frame'), ('Video', 'intro'),
                             ('Settings', ''), ('Usage', ''), ('Agents', '')]:
        view(screen, selected)
        if screen == 'Video':
            path = rb('render', '13', 'all')['path']
            assert Path(path).is_file()
        capture(screen)
    os.environ['REDBAND_COMPACT'] = '1'
    for screen in ['Library', 'Canvas', 'Video', 'Usage', 'Agents']:
        view(screen, 'frame' if screen == 'Canvas' else 'intro')
        capture(screen + '-compact')
    os.environ.pop('REDBAND_COMPACT')
    Path('scale').mkdir()
    os.chdir('scale')
    rb('project.create', 'Graph')
    stress()
