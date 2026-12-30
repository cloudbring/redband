"""Run under Xvfb or a local desktop with the path to screens.py's scale fixture.

Set REDBAND_BIN to the engine and make Blood available on PATH. For example,
xvfb-run -a python3 redband/desktop/tests/pan.py /absolute/screens-output/scale
The first 64 frames oscillate within the cache. The next 64 move through a refill.
Only a temporary copy of the app and the fixture are changed.
"""
import json
import math
import os
import shutil
import statistics
import subprocess as sp
import sys
import tempfile
from pathlib import Path

desktop = Path(__file__).resolve().parents[1]
fixture = Path(sys.argv[1]).resolve()
assert len(json.loads((fixture / 'project.json').read_text())['nodes']) == 500
probe = r'''
    if s.view.screen != "Canvas" { return 10 }
    defer drop_backdrop(s.backdrop)
    if !redraw(mut s,r,"initial.png") { return 11 }
    let initial_x = s.pan_x
    let initial_y = s.pan_y
    for k in 0..128 {
        let start = std.sys.Clock.now()
        s.pan_x += if k >= 64 || k%2 == 0 { 4 } else { -4 }
        if !redraw(mut s,r,"") { return 12 }
        std.sys.Stdio.write_out("frame_us=${(std.sys.Clock.now()-start)/1000}\n")?
    }
    for k in 0..5 {
        s.pan_x = initial_x+if k == 0 { 4 } else { 159 }
        s.pan_y = initial_y+if k == 0 { 0 } else { -168 }
        if k == 2 {
            if !apply(mut s,["node.move","asset262","3370","2000"]) { return 13 }
        }
        if k == 3 { s.view.zoom = 41 }
        if k == 4 { s.view.selected = "asset263" }
        if !redraw(mut s,r,"first$k.png") { return 14 }
        let n = s.p.nodes[262]
        let x = zx(s,n)
        let y = zy(s,n)+150*s.view.zoom.to_i64()/100/2
        if hit(s,x,y) != "in asset262" || hit(s,x+31,y) != "node asset262" ||
            hit(s,x+228*s.view.zoom.to_i64()/100,y) != "out asset262" { return 18 }
        drop_backdrop(s.backdrop)
        s.backdrop = Backdrop {}
        if !redraw(mut s,r,"fresh$k.png") { return 15 }
    }
    // Exercise a maximized UHD viewport even on a smaller test display.
    s.w = 3840
    s.h = 2160
    s.pan_x = initial_x
    if !redraw(mut s,r,"") || s.backdrop.image == 0 || s.backdrop.width < s.w { return 16 }
    s.pan_x += 4
    if !redraw(mut s,r,"") || s.backdrop.x != initial_x { return 17 }
    return 0
'''


with tempfile.TemporaryDirectory(prefix='redband-pan-') as temp:
    root = Path(temp)
    code = root / 'desktop'
    shutil.copytree(desktop, code)
    (root / 'core').mkdir()
    shutil.copy(desktop.parent / 'core/document.blood', root / 'core')
    app = code / 'app/main.blood'
    source = app.read_text()
    marker = '    let dirty = true'
    assert source.count(marker) == 1
    app.write_text(source.replace(marker, '    if s.p.nodes.len() == 500 {\n' + probe + '    }\n' + marker))
    sp.run(['sh', code / 'build.sh', root / 'probe'], check=True)
    project = root / 'fixture'
    shutil.copytree(fixture, project)
    output = sp.check_output([root / 'probe'], cwd=project, text=True, timeout=90,
                             env=dict(os.environ, REDBAND_PRETEND='1', REDBAND_SNAPSHOT=''))
    times = [int(r.split('=')[1]) / 1000 for r in output.splitlines() if r.startswith('frame_us=')]
    assert len(times) == 128
    for label, sample in [('Warm', times[:64]), ('Continuous', times[64:])]:
        p95 = sorted(sample)[math.ceil(.95*len(sample))-1]
        print(f"{label} median {statistics.median(sample):.2f} ms, p95 {p95:.2f} ms, max {max(sample):.2f} ms")
    for i in range(5):
        assert (project / f'first{i}.png').read_bytes() == (project / f'fresh{i}.png').read_bytes(), i
    assert (project / 'first1.png').read_bytes() != (project / 'first2.png').read_bytes()
    print('Fresh and cached pixels and hit areas agree through pan, revision, zoom and selection changes.')
