"""T284 pinned four-map-AN research; stdlib, read-only sources, JSON stdout only.

Only reads the four named data/objects/*.an and (with --verify-exe) MixMaster.exe.
No configuration, credentials, network, caches, renderer, or decode imports.
Source SHA changes are reported and are not accepted as the pinned specimen.
Run with python3 -B; redirect stdout only to a new var/t284-* report if desired.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

from an_container import ANContainerError, parse_an_container

PINS = {
    'ob881.an': '241c8a381ac553ffe5a71339ccaff360c7e8b3d545afddff83729dcb2be0147e',
    'ob900.an': '5bac405b97d775da59a06dda786135d421df197e12e0068efd02eb9849e9a38a',
    'ob901.an': '99cbf2739053dcc1ced519526c160d4047c26ee3219a17fb25302b96720b9429',
    'ob902.an': '947a7112851b618fac7932906e920d48b8e18e3bd4ad258d97b3fad929653ceb',
}
EXE_SHA = '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
MAX_SOURCE_BYTES = 16 * 1024 * 1024
WINDOWS = [(0x45aacc, 0x45aaea), (0x45ab5d, 0x45ac19),
           (0x45ac19, 0x45ac80), (0x454d56, 0x454d77),
           (0x45ba46, 0x45ba85), (0x4560ec, 0x456132)]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_source(path):
    """Reject symlinks in every path component, read at most the fixed cap."""
    path = Path(path).absolute()
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ValueError('source symlink is not allowed')
    if not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError('source is not a regular file within 16 MiB')
    with path.open('rb') as source:
        data = source.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise ValueError('source grew beyond 16 MiB')
    return data


def marked_records(data, frame):
    """Validate a bounded RGB565 marked stream; summarize, never make pixels.

    The zero-extent case preserves the actual source tuple, not an invented
    empty marker or fallback image. Positive frames follow effect.py's subset.
    """
    if frame['kind'] != 'marked':
        raise ANContainerError('marked stream required')
    start = frame['payload_offset']
    payload = data[start:start + frame['payload_bytes']]
    width, height = frame['dimensions']
    if len(payload) < 2:
        raise ANContainerError('missing record count')
    count, = struct.unpack_from('<H', payload)
    if width == height == count == 0 and payload == b'\0\0':
        return dict(classification='zero_extent_zero_records', records=0, pixels=0,
                    payload_sha256=sha(payload), semantic='source zero-sized marked frame; no invented image')
    if not (0 < width < 32768 and 0 < height < 32768):
        raise ANContainerError('unsupported dimensions')
    if not count or count * 6 > len(payload) - 2:
        raise ANContainerError('invalid record count')
    pos, x, y, pixels, runs = 2, 0, 0, 0, 0
    retention = Counter()
    digest = hashlib.sha256()
    first_records = []
    max_channel = 0

    def read(fmt):
        nonlocal pos
        size = struct.calcsize(fmt)
        if pos + size > len(payload):
            raise ANContainerError(f'truncated record at payload offset {pos}')
        value = struct.unpack_from(fmt, payload, pos)
        pos += size
        return value

    for record in range(count):
        offset = pos
        if y >= height:
            raise ANContainerError('record after final row')
        high, skip, run = read('<HHH')
        if high:
            raise ANContainerError('high skip word outside verified subset')
        x += skip
        if x > width:
            raise ANContainerError('skip crosses row')
        if run == 0xffff:
            row_width, = read('<H')
            if x != width or row_width != width:
                raise ANContainerError('row width mismatch')
            x = 0
            y += 1
        else:
            if not run or x + run > width:
                raise ANContainerError('zero run or run crosses row')
            runs += 1
            for _ in range(run):
                keep, color = read('<BH')
                if keep > 29 or color >= 0x8000:
                    raise ANContainerError('keep/color outside verified subset')
                peak = max(((color >> shift) & 31) + 31 * keep // 30 for shift in (10, 5, 0))
                if peak > 31:
                    raise ANContainerError('unverified channel overflow')
                max_channel = max(max_channel, peak)
                digest.update(struct.pack('<HHBH', x, y, keep, color))
                retention[keep] += 1
                pixels += 1
                x += 1
        if record < 3:
            first_records.append(dict(offset=start+offset, skip=skip, run=run, bytes=pos-offset))
    if pos != len(payload) or y != height or x:
        raise ANContainerError('unconsumed payload or incomplete rows')
    return dict(classification='marked_rgb565_record_subset', records=count, rows=y,
                runs=runs, pixels=pixels, retention_histogram=dict(sorted(retention.items())),
                max_blended_channel5=max_channel, first_records=first_records,
                payload_sha256=sha(payload), decoded_xy_keep_rgb555_sha256=digest.hexdigest())


def inspect_bytes(name, data):
    digest = sha(data)
    result = dict(name=name, bytes=len(data), sha256=digest, prefix_hex=data[:64].hex(),
                  pinned_source=digest == PINS.get(name))
    if not result['pinned_source']:
        result['classification'] = 'unrecognized_source_identity'
        return result
    # Show exactly what the old ordinary-header interpretation reads.
    if len(data) >= 16:
        x, y, w, h, size = struct.unpack_from('<hhHHI', data, 4)
        result['legacy_first_frame'] = dict(anchor=[x, y], dimensions=[w, h],
                                           payload_offset=16, payload_bytes=size,
                                           exceeds_file=16+size > len(data))
    try:
        parsed = parse_an_container(data)
        for frame in parsed['frames']:
            frame['record_validation'] = marked_records(data, frame)
        result.update(classification='native_marked_format', container=parsed)
    except ANContainerError as error:
        result.update(classification='unresolved_structure_or_records', error=str(error))
    return result


def exe_windows(data):
    """Pin the executable before translating finite VA windows via PE sections."""
    if sha(data) != EXE_SHA:
        raise ValueError('unrecognized executable SHA-256')
    pe, = struct.unpack_from('<I', data, 60)
    count, = struct.unpack_from('<H', data, pe + 6)
    optional, = struct.unpack_from('<H', data, pe + 20)
    base, = struct.unpack_from('<I', data, pe + 52)
    sections = [struct.unpack_from('<IIII', data, pe+24+optional+i*40+8) for i in range(count)]
    result = []
    for va, end in WINDOWS:
        size = end - va
        for _, rva, length, raw in sections:
            delta = va - base - rva
            if 0 <= delta and delta + size <= length:
                offset = raw + delta
                chunk = data[offset:offset+size]
                if len(chunk) != size:
                    raise ValueError('truncated PE window')
                result.append(dict(va=hex(va), end_va_exclusive=hex(end), file_offset=offset,
                                   size=size, sha256=sha(chunk), hex=chunk.hex()))
                break
        else:
            raise ValueError('VA outside raw sections')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', required=True, type=Path)
    parser.add_argument('--verify-exe', action='store_true')
    args = parser.parse_args()
    result = dict(scope='T284 four pinned AN; static structure/records only; no runtime validation',
                  files=[inspect_bytes(name, read_source(args.client_root/'data'/'objects'/name)) for name in PINS])
    if args.verify_exe:
        result['exe_sha256'] = EXE_SHA
        result['exe_windows'] = exe_windows(read_source(args.client_root/'MixMaster.exe'))
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if all(f['classification'] == 'native_marked_format' for f in result['files']) else 1


if __name__ == '__main__':
    raise SystemExit(main())
