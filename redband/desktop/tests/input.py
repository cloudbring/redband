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
    click(511, 267, (885, 384))
    check(lambda: nodes()[2]['inputs'] == ['frame', 'brief'], 'wire from output to input')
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
    view('Video', 'intro')
    check(lambda: pixel(280, 90) == 0, 'agent changes active screen')
    time.sleep(.25)
    key(39)
    check(lambda: len(clips()) == 3 and clips()[0]['duration'] == 13, 'split at the agent playhead')
    key(52, control=True)
    check(lambda: len(clips()) == 2, 'undo split')
    key(65)
    check(lambda: pixel(380, 160) != 0, 'asynchronous frame preview', 30)
    click(1200, 27)
    key(36)
    check(lambda: len(list(Path('exports').glob('*.json'))) == 1, 'export sheet and receipt', 180)
    check(lambda: pixel(380, 160) != 0, 'presentation after export')
    click(42, 24)
    check(lambda: session()['screen'] == 'Canvas', 'return to canvas')
finally:
    process.terminate()
    process.wait(timeout=10)
    x.XCloseDisplay(display)
