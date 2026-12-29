"""Linux only. Use a NEW Xvfb display via tests/input.sh, never a user's session."""
import ctypes as c
import json
import os
from pathlib import Path
import subprocess
import time

from screens import fixture, gui, rb, view

assert os.environ['REDBAND_XVFB'] == 'disposable'
x = c.CDLL('libX11.so.6')
test = c.CDLL('libXtst.so.6')
x.XOpenDisplay.restype = c.c_void_p
display = c.c_void_p(x.XOpenDisplay(None))
assert display.value
x.XGetImage.restype = c.c_void_p
x.XGetPixel.restype = c.c_ulong

fixture()
# The GUI must pick up the durable receipt for a run created before launch.
quote = rb('node.quote', 'cut', 'new')
assert quote['transport'] == 'pretend'
rb('node.confirm', quote['id'], str(quote['max_cents']))
assert rb('node.status', quote['id'])['state'] == 'pending'
view('Canvas', 'frame')
process = subprocess.Popen([gui])


def check(condition, label, seconds=20):
    start = time.monotonic()
    while time.monotonic() < start + seconds:
        if process.poll() is not None:
            raise RuntimeError(f'GUI exited {process.returncode} during {label}')
        if condition():
            print('ok', label, flush=True)
            return
        time.sleep(.09)
    raise RuntimeError(f'Timed out during {label}')


def flush():
    x.XFlush(display)
    time.sleep(.09)


def key(code, control=False):
    if control:
        test.XTestFakeKeyEvent(display, 37, True, 0)
    test.XTestFakeKeyEvent(display, code, True, 0)
    test.XTestFakeKeyEvent(display, code, False, 0)
    if control:
        test.XTestFakeKeyEvent(display, 37, False, 0)
    flush()


def point(px, py):
    test.XTestFakeMotionEvent(display, 0, px + dx.value, py + dy.value, 0)
    flush()


def click(px, py, dest=None):
    point(px, py)
    test.XTestFakeButtonEvent(display, 1, True, 0)
    flush()
    if dest:
        point(*dest)
    test.XTestFakeButtonEvent(display, 1, False, 0)
    flush()


def session():
    return json.loads(Path('sessions/desktop.json').read_text())


def nodes():
    return json.loads(Path('project.json').read_text())['nodes']


def clips():
    return json.loads(Path('project.json').read_text())['clips']


def pixel(px, py):
    img = c.c_void_p(x.XGetImage(display, window, px, py, 1, 1, c.c_ulong(-1), 2))
    assert img.value
    color = x.XGetPixel(img, 0, 0)
    x.XDestroyImage(img)
    return color


try:
    root = x.XDefaultRootWindow(display)
    window, mode = c.c_ulong(), c.c_int()
    dx, dy, child = c.c_int(), c.c_int(), c.c_ulong()
    check(lambda: x.XGetInputFocus(display, c.byref(window), c.byref(mode)) and window.value > 1, 'native window')
    x.XTranslateCoordinates(display, window, root, 0, 0, c.byref(dx), c.byref(dy), c.byref(child))
    check(lambda: pixel(245, 25) == 0x0e0f11, "canvas presentation")
    click(330, 215, (360, 245))
    check(lambda: nodes()[0]['x'] == 278 and nodes()[0]['y'] == 147, 'node drag')
    key(52, control=True)
    check(lambda: nodes()[0]['x'] == 248, 'undo')
    click(511, 267, (645, 510))
    click(563, 387)  # New connected Image.
    key(33)
    key(36)
    check(lambda: len(nodes()) == 4 and nodes()[3]['inputs'] == ['brief'], 'drop wire to create a node')
    key(52, control=True)
    check(lambda: len(nodes()) == 3, 'undo creation and wiring')
    click(511, 267, (885, 384))
    check(lambda: nodes()[2]['inputs'] == ['frame', 'brief'], 'wire from output to input')
    click(330, 215)
    test.XTestFakeKeyEvent(display, 50, True, 0)
    click(670, 270)
    test.XTestFakeKeyEvent(display, 50, False, 0)
    flush()
    key(42)
    key(33)
    key(36)
    check(lambda: [n['group'] for n in nodes()] == ['p', 'p', ''], 'Shift-click and group two nodes')
    key(52, control=True)
    check(lambda: not any(n['group'] for n in nodes()), 'undo two-node group')
    key(9)
    click(670, 270)
    check(lambda: session()["selected"] == "frame", "select generation node")
    key(42)
    for code in [33, 26, 33, 26]:
        key(code)
    rb("asset.title", "LowerThird", "Edited concurrently")
    key(36)
    time.sleep(.25)
    assert nodes()[1]["group"] == "", "Stale edit was committed"
    key(36)  # Resubmit the preserved draft after reading the conflict.
    check(lambda: nodes()[1]['group'] == 'pepe', 'group and text input')
    key(114)
    check(lambda: session()['selected'] == 'cut', 'keyboard navigation')
    key(21)
    check(lambda: session()['zoom'] == 110, 'keyboard zoom')
    key(38, control=True)  # Select the graph and duplicate as a single edit.
    key(40, control=True)
    check(lambda: len(nodes()) == 6, 'duplicate selected branch')
    copies = nodes()[3:]
    assert copies[1]['inputs'] == [copies[0]['id']]
    assert copies[2]['inputs'] == [copies[1]['id'], copies[0]['id']]
    key(119)
    check(lambda: len(nodes()) == 3, 'remove selected subgraph')
    key(52, control=True)
    check(lambda: len(nodes()) == 6, 'undo subgraph removal')
    key(52, control=True)
    check(lambda: len(nodes()) == 3, 'single undo for copied nodes and wires')
    view('Video', 'intro')
    check(lambda: pixel(280, 90) == 0, 'agent changes active screen')
    time.sleep(.25)
    key(39)
    check(lambda: len(clips()) == 3 and clips()[0]['duration'] == 13, 'split at the agent playhead')
    key(52, control=True)
    check(lambda: len(clips()) == 2, 'undo split')
    check(lambda: pixel(380, 160) != 0, 'automatic asynchronous frame preview', 30)
    click(97, 285, (176, 709))
    check(lambda: len(clips()) == 3 and clips()[2]['track'] == 2 and clips()[2]['at'] == 25,
          'drop a take from Media onto a lane')
    key(52, control=True)
    check(lambda: len(clips()) == 2, 'undo media placement')
    click(152, 591)  # Return to frame 13.
    check(lambda: session()['frame'] == 13, 'scrub the ruler')
    click(196, 666)
    check(lambda: session()['selected'] == 'lower', 'pick title clip')
    click(1166, 85)
    key(38, control=True)
    key(33)
    key(36)
    check(lambda: rb('project.get')['assets'][1]['text'] == 'p', 'edit title')
    click(1170, 321)
    key(36)
    check(lambda: clips()[1]['motion'][0]['at'] == 3 if clips()[1]['motion'] else False,
          'keyframe at clip-local time')
    click(850, 492)
    point(128, 40)
    check(lambda: pixel(380, 160) == 0 and pixel(856, 480) == 0x222329, 'isolate title layer')
    click(780, 492)
    check(lambda: pixel(380, 160) != 0, 'return to composition', 30)
    key(31)  # I starts at frame 13.
    key(114)
    key(32)  # O includes frame 14.
    click(1200, 27)
    key(36)
    check(lambda: len(list(Path('exports').glob('*.json'))) == 1, 'export sheet and receipt', 180)
    receipt = json.loads(next(Path('exports').glob('*.json')).read_text())
    assert receipt['range'] == [13, 15] and receipt['frames'] == 2
    check(lambda: pixel(380, 160) != 0, 'presentation after range export')
    click(42, 24)
    check(lambda: session()['screen'] == 'Canvas', 'return to canvas')
    click(65, 125)
    check(lambda: session()['screen'] == 'Library', 'open library')
    click(376, 184)
    point(60, 56)
    check(lambda: pixel(412, 185) == 0x222329 and pixel(540, 250) == 0x0e0f11, 'filter library by image')
    key(41, control=True)
    key(52)
    key(36)
    check(lambda: pixel(295, 310) == 0x0e0f11, 'search within filtered media')
    click(78, 757)
    check(lambda: session()['screen'] == 'Settings', 'open settings')
    click(524, 463)
    check(lambda: session()['screen'] == 'Agents', 'open project grants')
    click(1160, 220)
    key(9)
    assert len(rb('grant.list')['grants']) == 1, 'Escape revoked a grant'
    click(1160, 220)
    click(720, 510)
    check(lambda: not rb('grant.list')['grants'], 'revoke with explicit confirmation')
    click(1060, 116)
    check(lambda: pixel(1133, 196) == 0x151619, 'show recent activity')
    assert rb('grant.list')['audit'][0]['action'] == 'revoke'
    click(74, 719)
    check(lambda: session()['screen'] == 'Usage', 'open usage')
    click(1082, 222)
    check(lambda: nodes()[2]['selected'], 'resume offline video after opening an existing project')
    assert rb('node.status', quote['id'])['state'] == 'complete'
    click(345, 208)
    check(lambda: session()['selected'] == 'cut' and session()['screen'] == 'Canvas', 'reveal node from usage')
    view('Video', 'intro')
    check(lambda: pixel(280, 90) == 0, 'return to video')
    click(44, 711)
    click(54, 24)
    check(lambda: session()['screen'] == 'Canvas', 'choose the third lane')
    view('Canvas', 'frame')
    time.sleep(.5)  # Let the window poll the changed active selection.
    check(lambda: pixel(188, 538) == 0x151619, 'add-to-timeline control')
    first_take = nodes()[1]['selected']
    click(1002, 85)
    check(lambda: pixel(426, 267) == 0x151619, 'review offline generation')
    key(9)
    assert nodes()[1]['takes'] == [first_take]
    click(1002, 85)
    key(36)
    check(lambda: len(nodes()[1]['takes']) == 2, 'confirm fresh offline take')
    click(867, 756)
    click(570, 340)
    check(lambda: nodes()[1]['selected'] == first_take, 'reselect original take')
    click(75, 535)
    check(lambda: len(clips()) == 3 and clips()[-1]['node'] == 'frame', 'add pinned take')
    click(1196, 82)
    check(lambda: session()['selected'] == 'frame' and session()['screen'] == 'Canvas', 'source node from clip')
    click(79, 572)
    check(lambda: session()['selected'] == clips()[-1]['id'] and session()['screen'] == 'Video', 'return to pinned clip')
    if os.environ.get('REDBAND_PLAYER'):
        key(65)
        check(lambda: list(Path('exports').glob('desktop-preview-*.json')), 'playback movie receipt', 180)
        # The player opens its own SDL window on the disposable display.
        active = c.c_ulong()
        check(lambda: x.XGetInputFocus(display, c.byref(active), c.byref(mode))
              and active.value > 1 and active.value != window.value, 'native player from playhead')
        key(9)  # Escape in the player.
finally:
    process.terminate()
    process.wait(timeout=10)
    x.XCloseDisplay(display)
