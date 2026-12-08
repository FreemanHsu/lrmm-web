"""Pinned fireball8 dual-effect marked RGB565 arithmetic and bounded decoder.

Unlike the older es017/ef140 profiles, original fireball pixels overflow channel
sums. Preserve the native shift/OR and final u16 truncation (T735 4561b0..456274).
Sparse writes, including keep30, are never alpha transparency. The builder pins
whole files; this parser validates the marked subset for independent tests.
"""
import hashlib
import struct

from ina import FormatError

PROFILE = 'fireball8-ef021-ef020-rgb565-v1'
MAX_AN_BYTES = 8 * 1024 * 1024
MAX_FRAMES = 8
MAX_PIXELS = 100_000


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise FormatError(f'Unsupported {name}: expected integer {low}..{high}')


def _source_channels(source_rgb555, keep):
    _integer(source_rgb555, 0, 0x7fff, 'RGB555 contribution')
    _integer(keep, 0, 30, 'keep')
    channels = tuple((source_rgb555 >> shift) & 31 for shift in (10, 5, 0))
    return channels


def _profile(profile):
    if profile != PROFILE:
        raise FormatError('Unsupported fireball profile')


def blend_rgb565(source_rgb555, keep, destination565, *, profile=PROFILE):
    """Native shift/OR, no per-channel saturation or masking, final word store."""
    _profile(profile)
    src = _source_channels(source_rgb555, keep)
    _integer(destination565, 0, 0xffff, 'RGB565 destination')
    dst = tuple((destination565 >> shift) & 31 for shift in (11, 6, 0))
    r, g, b = (s + d * keep // 30 for s, d in zip(src, dst))
    return ((((r << 5) | g) << 6) | b) & 0xffff


def decode_fireball_an(data: bytes, *, profile=PROFILE) -> dict:
    """Decode the verified marked-record subset, retaining every sparse write.

    record_stream includes source offsets, skip/run, and EOL row_width; records
    is its declared count. All offsets are absolute byte offsets in the AN.
    Per-frame decoded hash packs each pixel as little-endian <HHBH in order.
    """
    _profile(profile)
    decoded = decode_marked_an(data, max_frames=MAX_FRAMES, max_pixels=MAX_PIXELS)
    return dict(profile=PROFILE, **decoded)


def decode_marked_an(data: bytes, *, max_frames: int, max_pixels: int, max_dimension: int = 512) -> dict:
    """Pure bounded marked parser; profile wrappers retain their separate caps."""
    _integer(max_frames, 1, 26, "frame cap")
    _integer(max_pixels, 1, 1_000_000, "pixel cap")
    _integer(max_dimension, 1, 1024, "dimension cap")
    if not isinstance(data, bytes):
        raise TypeError('AN input must be bytes')
    if len(data) > MAX_AN_BYTES:
        raise FormatError('AN exceeds 8 MiB implementation limit')
    pos, limit = 0, len(data)

    def read(fmt):
        nonlocal pos
        size = struct.calcsize(fmt)
        if pos + size > limit:
            raise FormatError(f'Truncated AN at {pos}: need {size} bytes')
        value = struct.unpack_from(fmt, data, pos)
        pos += size
        return value

    count, = read('<I')
    if not 1 <= count <= max_frames:
        raise FormatError(f'Invalid AN frame count (1..{max_frames} required)')
    frames, total_pixels = [], 0
    for index in range(count):
        start = pos
        marker, = read('<H')
        if marker != 0x7531:
            raise FormatError(f'Unsupported AN marker at {start}: {marker:#06x}')
        x, y, width, height, size = read('<hhHHI')
        if x == 0x7530:
            raise FormatError('Unsupported marked empty frame')
        if not (1 <= width < max_dimension and 1 <= height < max_dimension):
            raise FormatError('Invalid signed AN dimensions')
        payload_start, end = pos, pos + size
        if size < 2 or end > len(data):
            raise FormatError('Invalid AN payload boundary')
        limit = end
        records, = read('<H')
        if not records or records * 6 > size - 2:
            raise FormatError('Invalid record count/payload size')
        px = py = 0
        pixels, stream = [], []
        digest = hashlib.sha256()
        for _ in range(records):
            offset = pos
            if py >= height:
                raise FormatError('Record after final row')
            high, skip, run = read('<HHH')
            if high:
                raise FormatError('Unsupported high skip word')
            px += skip
            if px > width:
                raise FormatError('Skip crosses row boundary')
            rec = dict(source_offset=offset, skip=skip, run=run)
            if run == 0xffff:
                row_width, = read('<H')
                if px != width or row_width != width:
                    raise FormatError('EOL width mismatch')
                rec['row_width'] = row_width
                py += 1
                px = 0
            else:
                if not run or px + run > width:
                    raise FormatError('Zero run or run crosses row boundary')
                if total_pixels + run > max_pixels:
                    raise FormatError(f'AN exceeds {max_pixels} recorded pixels')
                for _ in range(run):
                    keep, color = read('<BH')
                    _source_channels(color, keep)
                    pixels.append([px, py, keep, color])
                    digest.update(struct.pack('<HHBH', px, py, keep, color))
                    px += 1
                total_pixels += run
            rec['next_offset'] = pos
            stream.append(rec)
        if pos != end or py != height or px:
            raise FormatError('Incomplete frame rows or unconsumed payload')
        frames.append(dict(index=index, x=x, y=y, width=width, height=height,
                           records=records, record_stream=stream, pixels=pixels,
                           source_offset=start, next_offset=end, payload_bytes=size,
                           payload_sha256=_sha(data[payload_start:end]),
                           decoded_xy_keep_rgb555_sha256=digest.hexdigest()))
        limit = len(data)
    if pos != len(data):
        raise FormatError('Unexpected AN tail')
    return dict(source_sha256=_sha(data), size=len(data),
                pixel_fields=['x', 'y', 'keep', 'rgb555'], frames=frames)
