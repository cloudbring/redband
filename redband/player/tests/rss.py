"""Sample a known player and its FFmpeg children. KiB, RSS, shared pages included."""
import subprocess
import sys
import time


def sample(pid):
    rows = subprocess.check_output(
        ["ps", "-axo", "pid=,ppid=,rss=,comm="], text=True
    ).splitlines()
    player = 0
    children = []
    for row in rows:
        fields = row.split(None, 3)
        if len(fields) != 4:
            continue
        child, parent, rss, name = fields
        if child == pid and name.endswith("rb-player"):
            player = int(rss)
        if parent == pid and name.endswith("ffmpeg"):
            children.append(int(rss))
    return player, sum(children), len(children)


if __name__ == "__main__":
    start = time.monotonic()
    print("time_s player_kib decoders_kib decoder_count", flush=True)
    while True:
        metrics = sample(sys.argv[1])
        if not metrics[0]:
            break
        print(round(time.monotonic() - start), *metrics, flush=True)
        time.sleep(5)
