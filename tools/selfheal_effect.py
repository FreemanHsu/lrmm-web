"""Independent narrow ef140 marked-RGB565 decoder for fixed skill6/lv5.

The builder authenticates the complete pinned specimen. This parser accepts
only bounded marked frames with nonoverflowing keep0..30 contributions.
keep30/color0 is a WRITE clearing destination bit5, never a skipped pixel.
No es017 parser/profile changes, monkeypatching, RGBA or tint approximation.
"""
import hashlib
import struct

from ina import FormatError

PROFILE = 'selfheal6-ef140-rgb565-v1'
MAX_AN_BYTES = 8 * 1024 * 1024
MAX_FRAMES = 21
MAX_PIXELS = 200_000


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _integer(value, low, high, name):
    if type(value) is not int or not low <= value <= high:
        raise FormatError(f'Unsupported {name}: expected integer {low}..{high}')


def _source_channels(source_rgb555, keep):
    _integer(source_rgb555, 0, 0x7fff, 'RGB555 contribution')
    _integer(keep, 0, 30, 'keep')
    channels = tuple((source_rgb555 >> shift) & 31 for shift in (10, 5, 0))
    if any(c + 31 * keep // 30 > 31 for c in channels):
        raise FormatError('Unsupported source/keep overflow; no saturation rule is verified')
    return channels


def blend_rgb565(source_rgb555, keep, destination565):
    """Exact verified integer formula; destination green low bit is discarded.

    Reject source/keep pairs that could overflow on *any* 5-bit destination,
    even when this specific destination would happen to fit.
    """
    src = _source_channels(source_rgb555, keep)
    _integer(destination565, 0, 0xffff, 'RGB565 destination')
    dst = tuple((destination565 >> shift) & 31 for shift in (11, 6, 0))
    r, g, b = (s + d * keep // 30 for s, d in zip(src, dst))
    return (r << 11) | (g << 6) | b


def decode_selfheal_an(data: bytes) -> dict:
    """Decode the verified marked-record subset, retaining every sparse write.

    record_stream includes source offsets, skip/run, and EOL row_width; records
    is its declared count. All offsets are absolute byte offsets in the AN.
    Per-frame decoded hash packs each pixel as little-endian <HHBH in order.
    """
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
    if not 1 <= count <= MAX_FRAMES:
        raise FormatError('Invalid AN frame count (1..21 required)')
    frames, total_pixels = [], 0
    for index in range(count):
        start = pos
        marker, = read('<H')
        if marker != 0x7531:
            raise FormatError(f'Unsupported AN marker at {start}: {marker:#06x}')
        x, y, width, height, size = read('<hhHHI')
        if x == 0x7530:
            raise FormatError('Unsupported marked empty frame')
        if not (1 <= width < 512 and 1 <= height < 512):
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
                if total_pixels + run > MAX_PIXELS:
                    raise FormatError('AN exceeds 200000 recorded pixels')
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
    return dict(profile=PROFILE, source_sha256=_sha(data), size=len(data),
                pixel_fields=['x', 'y', 'keep', 'rgb555'], frames=frames)
