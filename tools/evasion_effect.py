"""Pinned ef413 marked AN and original RGB565 OR/word-store arithmetic.

Ef413 has source/keep combinations outside selfheal's nonoverflowing subset.
Preserve channel spill, bitwise OR and u16 store; never clamp or use alpha art.
"""
import hashlib
import struct
from ina import FormatError

PROFILE = 'evasion1-ef413-rgb565-or-v1'


def require(ok, message):
    if not ok:
        raise FormatError(message)


def blend_rgb565(source, keep, destination):
    require(type(source) is int and 0 <= source <= 0x7fff, 'Invalid RGB555 source')
    require(type(keep) is int and 0 <= keep <= 30, 'Invalid keep')
    require(type(destination) is int and 0 <= destination <= 0xffff, 'Invalid destination')
    r, g, b = (((source >> s) & 31) + ((destination >> d) & 31) * keep // 30
               for s, d in ((10, 11), (5, 6), (0, 0)))
    return ((r << 11) | (g << 6) | b) & 0xffff


def decode_evasion_an(data):
    require(type(data) is bytes and 4 <= len(data) <= 1024 * 1024, 'Invalid AN input')
    require(struct.unpack_from('<I', data)[0] == 21, 'Expected 21 ef413 frames')
    pos, frames, total = 4, [], 0
    for index in range(21):
        start = pos
        require(pos + 14 <= len(data), 'Truncated frame header')
        marker, x, y, width, height, size = struct.unpack_from('<HhhHHI', data, pos)
        pos += 14
        end = pos + size
        require(marker == 0x7531 and 2 <= size and end <= len(data), 'Invalid marked frame')
        count, = struct.unpack_from('<H', data, pos)
        pos += 2
        pixels, digest, px, py = [], hashlib.sha256(), 0, 0
        if index == 0:
            require((x, y, width, height, size, count) == (-400, -300, 0, 0, 2, 0),
                    'Expected exact original empty first frame')
        else:
            require(0 < width < 512 and 0 < height < 512 and 0 < count <= (size - 2) // 6,
                    'Invalid frame dimensions or records')
            for _ in range(count):
                require(pos + 6 <= end and py < height, 'Invalid record boundary')
                high, skip, run = struct.unpack_from('<HHH', data, pos)
                pos += 6
                px += skip
                require(high == 0 and px <= width, 'Invalid row skip')
                if run == 0xffff:
                    require(pos + 2 <= end, 'Truncated EOL')
                    row_width, = struct.unpack_from('<H', data, pos)
                    pos += 2
                    require(row_width == px == width, 'Invalid EOL width')
                    px, py = 0, py + 1
                else:
                    require(0 < run <= width - px and pos + 3 * run <= end, 'Invalid run')
                    for _ in range(run):
                        keep, color = struct.unpack_from('<BH', data, pos)
                        pos += 3
                        require(keep <= 30 and color <= 0x7fff, 'Invalid source pixel')
                        pixels.append([px, py, keep, color])
                        digest.update(struct.pack('<HHBH', px, py, keep, color))
                        px += 1
                    total += run
                    require(total <= 200000, 'Too many recorded pixels')
        require(pos == end and py == height and px == 0, 'Incomplete frame or unexpected data')
        frames.append(dict(index=index, x=x, y=y, width=width, height=height,
                           pixels=pixels, source_offset=start, next_offset=end,
                           decoded_xy_keep_rgb555_sha256=digest.hexdigest()))
    require(pos == len(data), 'Unexpected AN tail')
    return dict(profile=PROFILE, frames=frames, source_sha256=hashlib.sha256(data).hexdigest())
