"""Static interface and sprite frames shared by the map and character exporters."""
import hashlib
import io
import struct
from struct import unpack_from as unpack
from PIL import Image

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'fingerprint mismatch: ' + path.name)
    return data

def rgba(frame, size):
    require(frame and (frame['w'], frame['h']) == size, 'AN extent mismatch')
    result = Image.new('RGBA', size)
    for x, y, word in pixels(frame):
        result.putpixel((x, y), tuple((word >> bit & 31) * 255 // 31 for bit in (10, 5, 0)) + (255,))
    require(result.getbbox(), 'Empty sprite')
    return result

def png(image):
    data = io.BytesIO()
    image.save(data, format='PNG', compress_level=9)
    return data.getvalue()

def an_frames(data):
    count, = struct.unpack_from('<I', data)
    require(count < 10000, 'Unbounded AN frame count')
    pos, frames = 4, []
    for _ in range(count):
        start = pos
        if data[pos:pos + 2] == b'\x30\x75':
            frames.append(None)
            pos += 2
            continue
        x, y, w, h, size = struct.unpack_from('<hhHHI', data, pos)
        require(w > 0 and h > 0 and w * h <= 1000000, 'Invalid frame extent')
        pos += 12
        require(pos + size <= len(data), 'Truncated AN payload')
        frames.append({'offset': start, 'header_hex': data[start:pos].hex(),
                       'x': x, 'y': y, 'w': w, 'h': h,
                       'payload': data[pos:pos + size]})
        pos += size
    require(pos == len(data), 'Unexpected AN tail')
    return frames

def pixels(frame):
    """Finite ordinary RGB555 AN decoder, independent of config-writing decode.py."""
    data, w, h = frame['payload'], frame['w'], frame['h']
    pos, x, y, result = 2, 0, 0, []
    while pos < len(data):
        op, = struct.unpack_from('<H', data, pos)
        pos += 2
        if op == 0:
            skip, = struct.unpack_from('<H', data, pos)
            pos += 2
            x += skip
        elif op == 65535:
            width, = struct.unpack_from('<H', data, pos)
            pos += 2
            require(x == width == w, 'AN scanline width mismatch')
            x, y = 0, y + 1
        else:
            require(y < h and x + op <= w, 'AN pixel outside extent')
            for value in struct.unpack_from('<' + 'H' * op, data, pos):
                result.append((x, y, value))
                x += 1
            pos += 2 * op
    require(pos == len(data) and y == h, 'AN scanline count mismatch')
    return result

def decode_words(frame):
    """Strict ordinary AN scanlines, retaining opaque zero and all 16 bits."""
    data, w, h = frame['payload'], frame['w'], frame['h']
    pos, x, y = 2, 0, 0
    require(len(data) >= 2, 'Missing AN pixel header')
    words = [None] * (w * h)

    def take():
        nonlocal pos
        require(pos + 2 <= len(data), 'Truncated AN pixel command')
        value = struct.unpack_from('<H', data, pos)[0]
        pos += 2
        return value

    while pos < len(data):
        require(y < h, 'AN command beyond final scanline')
        op = take()
        if op == 0:
            x += take()
            require(x <= w, 'AN transparent run outside extent')
        elif op == 65535:
            require(take() == x == w, 'AN scanline width mismatch')
            x, y = 0, y + 1
        else:
            require(x + op <= w, 'AN opaque run outside extent')
            for _ in range(op):
                words[y * w + x] = take()
                x += 1
    require(y == h and x == 0, 'AN scanline count mismatch')
    return words

def records(raw):
    offset = 4
    for panel in range(unpack("<I", raw)[0]):
        count = unpack("<I", raw, offset + 706)[0]
        for child in range(count + 1):
            uid = raw[offset:offset + 200].split(b"\0")[0].decode("ascii")
            name = raw[offset + 459:offset + 560].split(b"\0")[0]
            # Skip the empty and non-ASCII rectangle sentinel. Never export embedded paths.
            if not name.isascii():
                assert name == b"\xbf\xb5\xbf\xaa", name
                name = b""
            geom = unpack("<6i", raw, offset + 560)
            yield panel, child, offset, uid, name.decode("ascii"), geom
            offset += 706 + 4 * (child == 0)
    assert offset == len(raw)
