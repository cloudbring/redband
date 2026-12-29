"""Check actual SDL colors and frame stepping on a private Xvfb display."""
import array
import ctypes as c
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import threading
import time

from check import decoder


def key(symbol):
    code = x.XKeysymToKeycode(display, symbol)
    for down in (True, False):
        test.XTestFakeKeyEvent(display, code, down, 0)
    x.XSync(display, 0)


def read(proc):
    assert select.select([proc.stdout], [], [], 8)[0], "player timed out"
    return proc.stdout.readline().decode()


def shown(proc):
    return int(re.search(r"start_frame=(\d+)", read(proc))[1])


def player_window():
    tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
    return int(re.search(r'(0x[0-9a-f]+) "Redband"', tree)[1], 16)


def compare(frame):
    # The 640x360 SDL software window displays a 320x180 RGBA texture.
    # Read the actual window, independent of the decoder's trace.
    img = c.c_void_p(x.XGetImage(display, window, 0, 0, 640, 360, c.c_ulong(-1), 2))
    assert img.value
    try:
        for row in range(6, 180, 17):
            for col in range(6, 320, 17):
                offset = 4 * (row * 320 + col)
                expected = int.from_bytes(pixels[frame][offset:offset + 3], "big")
                got = x.XGetPixel(img, 2 * col, 2 * row)
                assert got == expected, (frame, col, row, hex(got), hex(expected))
    finally:
        x.XDestroyImage(img)


def listen(stream, tones):
    # Timestamp 2 ms blocks from PulseAudio independently of video polling.
    sounding = [False, False]
    while data := stream.read(96 * 4):
        stamp = time.monotonic()
        pcm = array.array("h", data)
        for side in (0, 1):
            tone = max(pcm[side::2]) > 1024
            if tone and not sounding[side]:
                tones.append((side, stamp))
            sounding[side] = tone


def watch(window, flashes):
    deadline = time.monotonic() + 12
    bright = [False, False]
    while len(flashes) < 5 and time.monotonic() < deadline:
        row = c.c_void_p(x.XGetImage(display, window, 0, 161, 640, 1, c.c_ulong(-1), 2))
        stamp = time.monotonic()
        assert row.value
        try:
            for side in (0, 1):
                colors = [x.XGetPixel(row, 320 * side + p, 0) for p in (10, 89, 187, 266)]
                white = all((color >> shift) & 255 > 220 for color in colors for shift in (0, 8, 16))
                if white and not bright[side]:
                    flashes.append((side, stamp))
                bright[side] = white
        finally:
            x.XDestroyImage(row)
        time.sleep(.003)


def monitor(player, path):
    # Start between flashes. Expect R, L, R, L, R over 13 seconds.
    tones, flashes = [], []
    capture = ["parec", "-d", "redband.monitor", "--raw", "--format=s16le",
               "--rate=48000", "--channels=2", "--latency-msec=4", "--process-time-msec=2"]
    with subprocess.Popen(capture, stdout=subprocess.PIPE) as rec:
        thread = threading.Thread(target=listen, args=(rec.stdout, tones), daemon=True)
        thread.start()
        try:
            args = [player, path, "--seek", "24", "--frames", "312"]
            with subprocess.Popen(args, stdout=subprocess.PIPE, bufsize=0) as child:
                try:
                    assert "prime_us=" in read(child)
                    assert shown(child) == 24
                    watch(player_window(), flashes)
                    assert child.wait(timeout=5) == 0
                finally:
                    if child.poll() is None:
                        child.terminate()
        finally:
            rec.terminate()
            thread.join(timeout=2)
    for events in [flashes, tones]:
        assert [side for side, _ in events] == [1, 0, 1, 0, 1], events
    delta = [1000 * (a - v) for (_, a), (_, v) in zip(tones, flashes)]
    print("PulseAudio monitor minus Xvfb flash, ms", [round(d, 1) for d in delta])
    assert max(map(abs, delta)) <= 1000 / 24, delta


if __name__ == "__main__":
    assert os.environ.get("REDBAND_XVFB") == "disposable", "Use tests/linux.sh"
    player, path = (Path(arg).resolve() for arg in sys.argv[1:3])
    with decoder(path, "-vf", "scale=320:180", "-frames:v", "7",
                 "-pix_fmt", "rgba", "-f", "rawvideo") as video:
        pixels = [video.stdout.read(320 * 180 * 4) for _ in range(7)]
        assert video.wait() == 0 and pixels[5] != pixels[6]
    x = c.CDLL("libX11.so.6")
    test = c.CDLL("libXtst.so.6")
    x.XOpenDisplay.restype = c.c_void_p
    display = c.c_void_p(x.XOpenDisplay(None))
    assert display.value
    x.XGetImage.restype = c.c_void_p
    x.XGetPixel.restype = c.c_ulong
    with subprocess.Popen([player, path, "--paused", "--seek", "5"],
                          stdout=subprocess.PIPE, bufsize=0) as proc:
        try:
            assert "prime_us=" in read(proc)
            assert shown(proc) == 5
            window = player_window()
            x.XSetInputFocus(display, window, 2, 0)
            time.sleep(.3)
            compare(5)
            for symbol, target in ((".", 6), (",", 5)):
                key(ord(symbol))
                assert shown(proc) == target
                time.sleep(.3)
                compare(target)
            key(0xff53)  # right, resume with one-second jump
            assert shown(proc) == 29
            time.sleep(.25)
            key(32)  # pause
            time.sleep(.6)
            key(0xff51)  # left
            assert 5 < shown(proc) < 18
            key(0xff1b)
            assert proc.wait(timeout=5) == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
    print("Displayed RGB, paused stepping, one-second jumps, pause and exit passed")
    if sys.argv[3:] == ["--sync"]:
        monitor(player, path)
