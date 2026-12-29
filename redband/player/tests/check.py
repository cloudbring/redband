"""Offline integration and timing proof for fixture.sh. No providers or project state."""
import argparse
import array
import math
from pathlib import Path
import re
import statistics
import subprocess
import tempfile
import zlib

from rss import sample


def fields(log, key):
    return [int(n) for n in re.findall(rf"\b{key}=([0-9]+)", log)]


def stats(log, count):
    def one(name):
        [n] = fields(log, name)
        return n

    print(log.splitlines()[0], log.splitlines()[-1], flush=True)
    assert one("shown") + one("drops") == count
    assert one("drops") == one("stalls") == one("underruns") == 0
    assert one("max_queue_lag_us") <= 41667
    assert 0 < one("peak_frames") <= 8
    assert 0 < one("peak_pcm_bytes") <= 64000


def decoder(path, *output):
    return subprocess.Popen([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-filter_threads", "1",
        "-threads", "2", "-i", str(path), "-threads", "1", *output, "pipe:1"
    ], stdout=subprocess.PIPE)


def audit(path, frames):
    # Stream from zero with no input seeks. Inspect every frame and both channels.
    with decoder(path, "-vf", "scale=2:1:flags=area,format=gray", "-f", "rawvideo") as video, \
         decoder(path, "-ar", "48000", "-ac", "2", "-f", "s16le") as audio:
        for f in range(frames):
            image = video.stdout.read(2)
            pcm = array.array("h", audio.stdout.read(8000))
            assert len(image) == 2 and len(pcm) == 4000, ("early EOF", f)
            for channel, offset in enumerate((0, 48)):
                expected = offset <= f % 120 < offset + 6
                tone = max(pcm[channel::2]) > 1024
                flash = image[channel] > 230
                assert tone == flash == expected, (f, channel, tone, flash, expected)
        assert not video.stdout.read(1)
        # AAC may pad the last packet by less than 1024 samples.
        assert len(audio.stdout.read(4096)) < 4096
        assert video.wait() == audio.wait() == 0
    print(f"audited {frames} frames and {frames * 2000} stereo sample pairs", flush=True)


def reference(path, targets, video):
    # The first frame after a jump must match the corresponding bytes in a
    # linear decode. Skip no GOPs and do not use ffmpeg -ss for this comparison.
    output = (["-vf", "scale=320:180:force_original_aspect_ratio=decrease,"
               "pad=320:180:(ow-iw)/2:(oh-ih)/2", "-fps_mode", "passthrough",
               "-pix_fmt", "rgba", "-f", "rawvideo"] if video else
              ["-ar", "48000", "-ac", "2", "-f", "s16le"])
    size = 230400 if video else 8000
    checksums = {}
    with decoder(path, *output) as child:
        for frame in range(max(targets) + 1):
            data = child.stdout.read(size)
            assert len(data) == size, frame
            if frame in targets:
                checksums[frame] = zlib.crc32(data)
        while child.stdout.read(65536):
            pass
        assert child.wait() == 0
    return [checksums[f] for f in targets]


def seek_test(player, path, frames):
    targets = [0, 48, frames - 1, 5, 6, 47, 53, 54, 1, 119, 0]
    targets += [(f * 3791 + 13) % frames for f in range(10)]
    args = [player, path, "--trace", "--seek", str(targets[0]), "--frames", "4"]
    for frame in targets[1:]:
        args += ["--jump", str(frame)]
    log = subprocess.check_output(args, text=True, timeout=40)
    stats(log, sum(min(4, frames - f) for f in targets))
    assert fields(log, "start_frame") == targets
    first, *times = fields(log, "present_us")
    assert len(times) == 20
    print(f"first_us={first} warm_n={len(times)} median_us={statistics.median(times)} "
          f"p95_us={sorted(times)[math.ceil(.95 * len(times)) - 1]} max_us={max(times)}", flush=True)
    for name in ("video", "audio"):
        expected = reference(path, targets, name == "video")
        actual = fields(log, name + "_crc32")
        assert len(actual) == len(expected)
        for frame, got, want in zip(targets, actual, expected):
            assert got == want, (name, frame, got, want)
    print("all seek video and PCM checksums match linear decode", flush=True)


def errors(player, path, frames):
    with tempfile.TemporaryDirectory() as tmp:
        broken = Path(tmp) / "broken file.mp4"
        broken.write_bytes(b"not media")
        for args in ([], [broken], [broken.with_suffix(".missing")], [path, "--seek", frames],
                     [path, "--frames", "0"], [path, "--jump", "bad"]):
            run = subprocess.run([player, *map(str, args)], capture_output=True, timeout=8)
            assert run.returncode == 2 and (run.stdout or run.stderr), args
        # Depending on MP4 header placement, either probe or decode will fail.
        with path.open("rb") as f:
            broken.write_bytes(f.read(path.stat().st_size // 2))
        run = subprocess.run([player, broken, "--seek", str(frames - 1)], capture_output=True, timeout=12)
        assert run.returncode in (2, 4) and run.stderr, run
    print("rejected missing, malformed, truncated and out-of-bounds inputs", flush=True)


def fractional(player):
    # Exercise paths with spaces and shell metacharacters as literal arguments.
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "silent $clip (1).mp4"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi",
            "-i", "testsrc2=size=320x180:rate=30000/1001", "-frames:v", "60",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)
        ], check=True)
        log = subprocess.check_output([player, path, "--seek", "59", "--frames", "12",
                                       "--jump", "0", "--trace"], timeout=12, text=True)
        stats(log, 13)
        assert fields(log, "video_crc32") == reference(path, [59, 0], True)
        assert fields(log, "audio_crc32") == [zlib.crc32(bytes(n * 4)) for n in (1602, 1601)]
        assert fields(log, "max_queue_lag_us")[0] <= 33367

        # At 29.97 fps four boundaries out of every five fall between
        # samples. A seek to frame one used to skip one stereo sample.
        audible = Path(tmp) / "fractional.mov"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-f", "lavfi",
            "-i", "sine=frequency=731:sample_rate=48000:duration=2.002",
            "-c:v", "copy", "-c:a", "pcm_s16le", str(audible)
        ], check=True)
        with decoder(audible, "-ar", "48000", "-ac", "2", "-f", "s16le") as audio:
            pcm = audio.stdout.read()
            assert audio.wait() == 0
        targets = [1, 2, 3, 4, 5, 59]
        args = [player, audible, "--seek", "1", "--frames", "2", "--trace"]
        for f in targets[1:]:
            args += ["--jump", str(f)]
        log = subprocess.check_output(args, text=True, timeout=20)
        stats(log, 11)
        assert fields(log, "start_frame") == targets
        assert fields(log, "video_crc32") == reference(audible, targets, True)

        def offset(f):
            return 4 * (f * 48000 * 1001 // 30000)

        assert len(pcm) == offset(60)
        assert fields(log, "audio_crc32") == [
            zlib.crc32(pcm[offset(f):offset(f + 1)]) for f in targets
        ]
    print("silent and audible 30000/1001 fps seeks match linear decode", flush=True)


def sustained(player, path, frames):
    with subprocess.Popen([player, path], stdout=subprocess.PIPE, text=True) as child:
        readings = []
        try:
            while True:
                try:
                    log, _ = child.communicate(timeout=5)
                    break
                except subprocess.TimeoutExpired:
                    readings.append(sample(str(child.pid)))
                    if len(readings) > frames / 120 + 5:
                        raise TimeoutError("audio clock stalled")
        finally:
            if child.poll() is None:
                child.kill()
        assert child.returncode == 0
    print(log, end="")
    stats(log, frames)
    if readings:
        print("RSS samples in KiB, player, decoders, decoder count", readings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("player", type=Path)
    parser.add_argument("path", type=Path)
    parser.add_argument("--seconds", type=int, default=600)
    parser.add_argument("--full", action="store_true", help="also play the entire file in real time")
    args = parser.parse_args()
    assert args.seconds >= 5
    player, path = args.player.resolve(), args.path.resolve()
    frames = args.seconds * 24
    errors(player, path, frames)
    fractional(player)
    seek_test(player, path, frames)
    audit(path, frames)
    if args.full:
        sustained(player, path, frames)
