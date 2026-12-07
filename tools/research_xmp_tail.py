"""T317 bounded, read-only XMP tail research; no production parser changes.

The strict API accepts only a complete region table plus one 0/1 background
byte at EOF. Inspection preserves opaque suffixes rather than accepting them.
No config, native execution, assets decoding, network, or output-file writes.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/map-tail-1707/evidence.json'
FIXTURE_SHA256 = 'cbce9605f19955dcf4550b03f6cea28d689e6f68e64ed213f02eae51b07a7a8a'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect_tail(data, width=256, height=256, *, offset=0):
    """Read the source-backed subset and explicitly classify any opaque suffix.

    Stored words are retained as signed int16, matching native comparisons.
    Region IDs are labels, not unique indices or destination map IDs.
    Bounds here are a deliberate safe research subset, not native validation.
    """
    if not (0 < width <= 256 and 0 < height <= 256):
        raise ValueError('Unsupported dimensions')
    if not data:
        raise ValueError('Missing region count')
    count = data[0]
    end = 1 + count * 10
    if len(data) < end + 1:
        raise ValueError('Truncated region table or background byte')
    regions = []
    for i in range(count):
        at = 1 + i * 10
        label, xmin, xmax, ymin, ymax = struct.unpack_from('<5h', data, at)
        if not (0 <= label <= 255 and 0 <= xmin <= xmax < width
                and 0 <= ymin <= ymax < height):
            raise ValueError('Region outside bounded label/coordinate subset')
        regions.append(dict(index=i, offset=offset + at, label=label,
                            xmin=xmin, xmax=xmax, ymin=ymin, ymax=ymax))
    flag, opaque = data[end], data[end + 1:]
    status = ('opaque_suffix' if opaque else 'nonboolean_background_byte'
              if flag not in (0, 1) else 'exact_region_background_layout')
    return dict(status=status, offset=offset, bytes=len(data), sha256=sha(data),
                region_count=count, regions=regions,
                background_byte=dict(offset=offset + end, value=flag,
                    native_load_type22=(flag == 1)),
                opaque_suffix=dict(offset=offset + end + 1, bytes=len(opaque),
                    sha256=sha(opaque), hex=opaque.hex()),
                duplicate_labels=sorted(k for k, n in Counter(r['label'] for r in regions).items() if n > 1))


def parse_tail(data, width=256, height=256, *, offset=0):
    result = inspect_tail(data, width, height, offset=offset)
    if result['status'] != 'exact_region_background_layout':
        raise ValueError('Unsupported tail: ' + result['status'])
    return result


def envelope(data):
    """Bound all prefix skips without importing graphics or production tools."""
    if len(data) < 21:
        raise ValueError('Truncated header')
    header, z1, z2, width, height, tile, second = struct.unpack_from('<B4I2H', data)
    if header not in (0, 3) or not (0 < width <= 256 and 0 < height <= 256) or width % 2 or height % 2:
        raise ValueError('Unsupported header/dimensions')
    at = 21 + width * height * 5
    counts = []
    for label, stride in [('names', 16), ('objects', 34)]:
        if at + 4 > len(data):
            raise ValueError('Missing ' + label + ' count')
        count, = struct.unpack_from('<I', data, at)
        at += 4
        if count > (len(data) - at) // stride:
            raise ValueError('Truncated ' + label + ' table')
        counts.append(count)
        at += count * stride
    return dict(header_flag=header, reserved=[z1, z2], width=width, height=height,
                tile_set=tile, secondary_set=second, name_count=counts[0],
                object_count=counts[1], tail_offset=at)


def inspect_map(data):
    result = envelope(data)
    result.update(bytes=len(data), sha256=sha(data))
    result['tail'] = inspect_tail(data[result['tail_offset']:], result['width'], result['height'],
                                  offset=result['tail_offset'])
    return result


def native_contains(regions, label, x, y):
    """44ee10 reviewed byte arguments: any matching region, inclusive bounds."""
    if not all(type(n) is int and 0 <= n <= 255 for n in (label, x, y)):
        raise ValueError('Expected byte arguments')
    return any(r['label'] == label and r['xmin'] <= x <= r['xmax'] and
               r['ymin'] <= y <= r['ymax'] for r in regions)


def native_first_interior(regions, x, y):
    """44ee80 returns first label with strict interior, or -1; caller unknown."""
    if not all(type(n) is int and 0 <= n <= 255 for n in (x, y)):
        raise ValueError('Expected byte arguments')
    return next((r['label'] for r in regions if r['xmin'] < x < r['xmax']
                 and r['ymin'] < y < r['ymax']), -1)


def evidence(client=None, disassembly=None, map_root=None):
    raw = FIXTURE.read_bytes()
    if sha(raw) != FIXTURE_SHA256:
        raise ValueError('Unreviewed evidence fixture')
    fixture = json.loads(raw)
    for window in fixture['windows'] + fixture['constants']:
        data = bytes.fromhex(window['hex'])
        if len(data) != window['end'] - window['start'] or sha(data) != window['sha256']:
            raise ValueError('Invalid pinned window')
    if client is not None:
        from research_inventory import virtual_read
        data = Path(client).read_bytes()
        if sha(data) != fixture['sources']['client_sha256']:
            raise ValueError('Unreviewed EXE')
        for window in fixture['windows'] + fixture['constants']:
            if virtual_read(data, window['start'], window['end'] - window['start']).hex() != window['hex']:
                raise ValueError('Native window differs')
    if disassembly is not None:
        data = Path(disassembly).read_bytes()
        if sha(data) != fixture['sources']['disassembly_sha256']:
            raise ValueError('Unreviewed disassembly')
        lines = data.decode().splitlines()
        for w in fixture['windows']:
            selected = [line for line in lines if len(line) > 8 and line[8] == ' '
                        and all(c in '0123456789abcdef' for c in line[:8])
                        and w['start'] <= int(line[:8], 16) < w['end']]
            if selected != w['disassembly']:
                raise ValueError('Pinned disassembly differs')
    if map_root is not None:
        root = Path(map_root)
        if root.is_symlink() or not root.is_dir():
            raise ValueError('Expected direct map directory')
        for row in fixture['maps']:
            path = root / row['file']
            if path.is_symlink() or not path.is_file():
                raise ValueError('Expected regular map')
            data = path.read_bytes()
            if inspect_map(data) != row['inspection'] or data[row['inspection']['tail_offset']:].hex() != row['tail_hex']:
                raise ValueError('Pinned map differs')
    return dict(fixture_sha256=sha(raw), windows=len(fixture['windows']),
                constants=len(fixture['constants']), maps=len(fixture['maps']),
                checked_original_exe=client is not None,
                checked_original_disassembly=disassembly is not None,
                checked_original_maps=map_root is not None)


def audit_maps(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Expected direct map directory')
    rows = []
    for path in sorted(root.iterdir()):
        if path.suffix.lower() != '.xmp':
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError('Expected regular XMP file')
        rows.append(dict(file=path.name, **inspect_map(path.read_bytes())))
    if not rows:
        raise ValueError('No XMP files')
    return dict(scope='offline structure classification only; not render, runtime, collision or server acceptance',
                summary=dict(maps=len(rows), regions=sum(r['tail']['region_count'] for r in rows),
                    status=dict(Counter(r['tail']['status'] for r in rows)),
                    duplicate_label_maps=sum(bool(r['tail']['duplicate_labels']) for r in rows),
                    native_type22_load_maps=sum(r['tail']['background_byte']['native_load_type22'] for r in rows)),
                maps=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client', type=Path)
    parser.add_argument('--disassembly', type=Path)
    parser.add_argument('--map-root', type=Path)
    args = parser.parse_args()
    report = dict(evidence=evidence(args.client, args.disassembly, args.map_root))
    if args.map_root:
        report['audit'] = audit_maps(args.map_root)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
