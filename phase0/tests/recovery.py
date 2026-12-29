"""A fake provider accepts the key, then the worker dies before receiving its reply."""
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

engine = Path('../redband').resolve()
with tempfile.TemporaryDirectory() as d:
    for name in ('first.rgba', 'second.rgba', 'title.rgba', 'mask.gray'):
        shutil.copy(name, d)
    Path(d, 'cache').mkdir()
    charges = {}

    def start():
        p = sp.Popen([engine, 'pretend'], cwd=d, stdin=sp.PIPE, stdout=sp.PIPE)
        key = p.stdout.readline().strip()
        assert key.startswith(b'pretend-')
        return p, charges.setdefault(key, b'accepted ' + key)

    worker, _ = start()
    worker.kill()
    worker.wait()
    worker, receipt = start()
    result, _ = worker.communicate(receipt, timeout=5)
    assert worker.returncode == 0 and len(charges) == 1
    assert result == sp.check_output([engine, 'raw', 'frame', '12'], cwd=d)
    assert result == sp.check_output([engine, 'pretend'], cwd=d, input=b'')
    print('One simulated charge after lost acknowledgement and restart')
