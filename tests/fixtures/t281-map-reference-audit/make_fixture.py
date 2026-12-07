"""Synthetic format builders; no original client bytes or external dependencies."""
import struct
from pathlib import Path


def xmp(name=b'mo001.xsr', *, action=0, step=0, ref=0, secondary=0, tail=b'', flag=0):
    raw = bytearray(34)
    struct.pack_into('<I', raw, 5, ref)
    struct.pack_into('<HHH', raw, 19, action, step, 2)
    raw[28] = 1
    return (struct.pack('<B4I2H', flag, 0, 0, 2, 2, 1, secondary)
            + struct.pack('<BHH', 0, 0, 0) * 4
            + struct.pack('<I', 1) + name.ljust(16, b'\0')
            + struct.pack('<I', 1) + raw + tail)


def ina(*, frame=0, second_frame=None, layers=1, names=None, directions=1, banks=0):
    names = names or ['ob001'] * layers
    data = struct.pack('<I', 0x10000001) + bytes([1] * layers + [0] * (8-layers))
    data += b''.join((names[i].encode() if i < layers else b'').ljust(50, b'\0') for i in range(8))
    data += struct.pack('<8I', *([1] * 8)) + struct.pack('<II', 1, directions) + struct.pack('<8I', *([banks] * 8))
    frames = [frame] if second_frame is None else [frame, second_frame]
    data += struct.pack('<II', 0, len(frames)) + struct.pack('<' + 'i' * directions, *([0] * directions))
    for value in frames:
        data += struct.pack('<5h', -1, -1, -1, -1, -1)
        for _ in range(8):
            data += bytes(directions) + struct.pack('<hbbbbB', value, 0, 0, 0, 0, 0)
    return data


def an():
    # One 1x1 RLE frame (header, one pixel, row end); container audit does not decode it.
    payload = struct.pack('<5H', 0, 1, 0x7fff, 0xffff, 1)
    return struct.pack('<IhhHHI', 1, 0, 0, 1, 1, len(payload)) + payload


def tile():
    payload = struct.pack('<5H', 0, 1, 0x7fff, 0xffff, 1)
    return struct.pack('<II', 1, len(payload)) + payload


def write(root):
    root = Path(root)
    for directory in ('map', 'objects', 'tile'):
        (root / directory).mkdir(parents=True, exist_ok=True)
    for path, raw in {'map/001.xmp': xmp(), 'objects/ob001.ina': ina(),
                      'objects/ob001.an': an(), 'tile/1.tile': tile()}.items():
        (root / path).write_bytes(raw)
