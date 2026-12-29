"""Test a single-client disposable server. Always run inside a fixture copy."""
import contextlib
import json
import shutil
import socket
import statistics
import subprocess as sp
import tempfile
import time
from pathlib import Path


@contextlib.contextmanager
def server(project="."):
    with tempfile.TemporaryDirectory(dir='/tmp') as directory, tempfile.TemporaryFile() as log:
        path = directory + '/engine'
        worker = sp.Popen([Path('../redband').resolve(), 'serve', path], cwd=project, stderr=log)
        try:
            for _ in range(500):
                if Path(path).exists():
                    break
                assert worker.poll() is None
                time.sleep(.01)
            assert Path(path).stat().st_mode & 0o777 == 0o600

            def ask(query):
                with socket.socket(socket.AF_UNIX) as client:
                    client.settimeout(4)
                    client.connect(path)
                    client.sendall((query + '\n').encode())
                    return client.makefile('rb').read()

            yield ask, log
        finally:
            worker.kill()
            worker.wait()


def pixel(data, x, y):
    i = (320 * y + x) * 4
    return tuple(data[i:i + 4])


with server() as (get, _):
    assert get('raw frame 240') == b''
    replies = {}
    pending = ['frame 12']
    while pending:
        key = pending.pop()
        data = get('describe ' + key)
        header, rgba = data.split(b'\n', 1)
        meta = json.loads(header)
        assert meta['resource'] == key and len(rgba) == 230400
        assert rgba == get('raw ' + key)
        pending.extend(meta['inputs'])
        replies[key] = data
    assert set(replies) == {'frame 12', 'base 12', 'group 12', 'layer 12', 'node 12'}
    assert pixel(get('raw node 12'), 0, 0)[3] == 255
    assert pixel(get('raw layer 12'), 0, 0)[3] == 0
    assert pixel(get('raw layer 12'), 82, 80) == (245, 240, 225, 255)
    assert pixel(get('raw layer 12'), 80, 116)[3] == 0
    assert pixel(get('raw group 12'), 80, 116) == (255, 90, 72, 255)
    assert pixel(get('raw frame 12'), 0, 0) == (22, 40, 70, 255)
    for n in (11, 12, 23, 24, 119, 120):
        assert (pixel(get(f'raw frame {n}'), 82, 80)[0] > 200) == (12 <= n < 24)
        assert (pixel(get(f'raw frame {n}'), 0, 0)[1] > 60) == (n >= 120)

with server() as (get, log):
    for key, data in replies.items():
        assert get('describe ' + key) == data
    times = []
    for _ in range(100):
        start = time.perf_counter_ns()
        assert get('describe frame 12') == replies['frame 12']
        times.append((time.perf_counter_ns() - start) / 1000)
    assert log.tell() == 0
    print('100 warm reads, zero renders. Median/p95 microseconds',
          statistics.median(times), sorted(times)[94])

# Edit a copy, carrying over the original cache to catch stale hits.
with tempfile.TemporaryDirectory() as directory:
    project = Path(directory)
    for name in ('first.rgba', 'second.rgba', 'title.rgba'):
        shutil.copy(name, project)
    shutil.copytree('cache', project / 'cache')
    (project / 'mask.gray').write_bytes(bytes(57600))
    with server(project) as (get, _):
        assert pixel(get('raw frame 12'), 82, 80)[0] == 22
        edited = get('describe frame 12').split(b'\n', 1)[0]
        assert edited != replies['frame 12'].split(b'\n', 1)[0]
