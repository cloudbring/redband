"""Exercise the standalone executable without a compiler, shell or checkout."""
import json
import os
import subprocess as sp
import sys
from pathlib import Path

command = [Path('../shot').resolve(), 'project']
env = {**os.environ, 'PATH': str(Path('../runtime').resolve())}


def shot(*args):
    try:
        return sp.check_output([*command, *args], env=env, timeout=120)
    except sp.CalledProcessError as error:
        print(error.output.decode(), file=sys.stderr)
        raise


if sys.argv[1] == 'new':
    shot('init', 'input.mp4', '-o', 'cut.json', '--rate', '24', '--size', '320x180', '--replace')
    shot('apply', 'cut.json', '--ops', '[{"op":"split","id":"clip1","at":120,"new_id":"right"}]',
         '-o', 'split.json', '--replace')
    project = json.loads(Path('split.json').read_text())
    assert [clip['duration'] for clip in project['clips']] == [120, 120]
    project['media']['card'] = 'card.png'
    project['clips'].append(dict(id='card1', src='card', track=1, at=12, duration=12, **{'in': 0}))
    Path('overlay.json').write_text(json.dumps(project))
report = json.loads(shot('validate', 'overlay.json', '--preflight'))
assert report['ok'] and report['frames'] == 240 and report['clips'] == 3
# The same preview path is reused and deleted at EOF. Read it before each seek.
with sp.Popen([*command, 'preview', 'overlay.json'], env=env,
              stdin=sp.PIPE, stdout=sp.PIPE) as player:
    for frame in (11, 12, 23, 24, 119, 120):
        player.stdin.write(b'{"at":%d}\n' % frame)
        player.stdin.flush()
        message = json.loads(player.stdout.readline())
        assert message['ok'] and message['at'] == frame and message['format'] == 'bgra'
        pixels = Path(message['out']).read_bytes()
        assert len(pixels) == 230400
        assert (pixels[(80 * 320 + 82) * 4 + 2] > 200) == (12 <= frame < 24)
        assert (pixels[1] > 60) == (frame >= 120)
        print('Preview', frame, message['elapsed_ms'], 'ms')
    player.stdin.close()
    assert player.wait(timeout=15) == 0
shot('render', 'overlay.json', '-o', 'export.mp4', '--replace')
