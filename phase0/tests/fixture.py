"""Create an offline, portable fixture in an empty working directory."""
import math
import struct
from pathlib import Path

Path('cache').mkdir(mode=0o700)
for name, color in [('first', (22, 40, 70)), ('second', (23, 95, 87))]:
    Path(name + '.rgba').write_bytes(bytes((*color, 255)) * 57600)
# Binary alpha. The top strip is present before the mask and invisible after it.
glyphs = {
    'R': '111101111110101', 'E': '111100110100111', 'D': '110101101101110',
    'B': '110101110101110', 'A': '010101111101101', 'N': '101111111111101',
}
title = bytearray(230400)
for y in range(180):
    for x in range(320):
        i, j = divmod((x - 79) // 6, 4)
        row = (y - 75) // 6
        if y < 10 or (0 <= i < 7 and j < 3 and 0 <= row < 5
                      and glyphs['REDBAND'[i]][row * 3 + j] == '1'):
            at = (y * 320 + x) * 4
            title[at:at + 4] = bytes((245, 240, 225, 255))
Path('title.rgba').write_bytes(title)
Path('mask.gray').write_bytes(bytes(320 * 12) + bytes([255]) * (320 * 168))
with open('tone.pcm', 'wb') as audio:
    for n in range(480000):
        hz = 440 if n < 240000 else 660
        audio.write(struct.pack('<h', round(640 * math.sin(math.tau * hz * n / 48000))))
