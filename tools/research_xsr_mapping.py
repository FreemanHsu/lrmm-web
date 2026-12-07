"""T283 bounded static XSR-name evidence and read-only XMP name audit.

No configuration, resource decoding, network, native execution or cache writes.
Run with --check-sources to compare the fixed windows with original binaries.
An optional --map-root inventories actual names, not server map availability.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct

from build_world import parse_map, xsr_resource
from research_inventory import CLIENT, CLIENT_ASM, SERVER, SERVER_ASM, HASHES, virtual_read

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/t283-xsr-mapping/native-windows.json'
FIXTURE_SHA256 = 'd446abdbb13c729ac9f3ea8eee98c7ed5fa023bee2999a6bc330884ef944885e'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def native_decimal_suffix(name):
    """Model 431210/4f9ca0/4f8efb only for NUL-fitting ASCII digit suffixes.

    Prefix and extension are not inspected by native code. This research model
    is deliberately broader than the production mo/ob .xsr spelling allowlist.
    Malformed native input may read outside its buffer; it is not emulated.
    """
    raw = name.encode('ascii')
    if not raw or len(raw) >= 16 or b'\0' in raw:
        raise ValueError('Outside bounded native-name model')
    end = raw.rfind(b'.')
    start = end
    while start > 0 and 48 <= raw[start - 1] <= 57:
        start -= 1
    if end < 0 or start == end or start == 0 or end - start > 9:
        raise ValueError('Outside bounded native decimal suffix')
    number = 0
    for digit in raw[start:end]:
        number = number * 10 + digit - 48
    return number


def evidence(check_sources=False):
    fixture_bytes = FIXTURE.read_bytes()
    if sha(fixture_bytes) != FIXTURE_SHA256:
        raise ValueError('Unreviewed evidence fixture')
    fixture = json.loads(fixture_bytes)
    if fixture['sources'] != HASHES:
        raise ValueError('Unreviewed source identities')
    sources = {}
    if check_sources:
        for label, path in [('client', CLIENT), ('client_asm', CLIENT_ASM),
                            ('server', SERVER), ('server_asm', SERVER_ASM)]:
            data = path.read_bytes()
            if sha(data) != HASHES[label]:
                raise ValueError(f'Unreviewed {label} source')
            sources[label] = data
    for window in fixture['windows'] + fixture['constants']:
        raw = bytes.fromhex(window['hex'])
        if sha(raw) != window['sha256']:
            raise ValueError('Window digest differs')
        if 'end' in window and window['end'] - window['start'] != len(raw):
            raise ValueError('Window size differs')
        if check_sources:
            source = window.get('source', 'client')
            if virtual_read(sources[source], window['start'], len(raw)) != raw:
                raise ValueError('Native bytes differ')
            if 'disassembly' in window:
                lines = []
                for line in sources[source + '_asm'].decode().splitlines():
                    match = re.match(r'\s*([0-9a-f]{7,8})(?: |:)', line)
                    if match and window['start'] <= int(match[1], 16) < window['end']:
                        lines.append(line)
                if '\n'.join(lines) + '\n' != window['disassembly']:
                    raise ValueError('Pinned disassembly differs')
    return dict(fixture_sha256=sha(fixture_bytes), source_sha256=HASHES,
                code_windows=len(fixture['windows']), constant_windows=len(fixture['constants']),
                original_sources_checked=check_sources)


def audit_names(root):
    """Only read map files; don't inspect assets, MAPS, cache or server state."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Expected a direct map directory')
    rows, spellings = [], Counter()
    for path in sorted(root.iterdir()):
        if path.suffix.lower() != '.xmp':
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError('Expected regular XMP file')
        data = path.read_bytes()
        parsed = parse_map(data)
        at = 21 + parsed['width'] * parsed['height'] * 5
        count, = struct.unpack_from('<I', data, at)
        end = at + 4 + count * 16
        if end + 4 > len(data):
            raise ValueError('Truncated name table')
        fields = [data[p:p + 16] for p in range(at + 4, end, 16)]
        if any(b'\0' not in field for field in fields):
            raise ValueError('Unterminated name field outside reviewed subset')
        names = [field.split(b'\0')[0].decode('ascii') for field in fields]
        resources = [xsr_resource(name) for name in names]
        expected = [f'ob{native_decimal_suffix(name):03d}' for name in names]
        if resources != expected:
            raise ValueError('Native-model name mismatch')
        spellings.update(names)
        old_supported = True
        for obj in parsed['objects']:
            ref, = struct.unpack_from('<I', data, obj['offset'] + 5)
            if obj['resource'] != expected[ref]:
                raise ValueError('Object index mapping mismatch')
            match = re.fullmatch(r'mo([0-9]+)\.xsr', names[ref], re.IGNORECASE)
            if match is None:
                old_supported = False
            elif obj['resource'] != 'ob' + match[1].zfill(3):
                raise ValueError('Previously supported corpus mapping changed')
        rows.append(dict(file=path.name, sha256=sha(data), names=len(names),
                         objects=len(parsed['objects']), previously_supported=old_supported))
    return dict(maps=len(rows), objects=sum(row['objects'] for row in rows),
                previously_supported=sum(row['previously_supported'] for row in rows),
                newly_supported=sum(not row['previously_supported'] for row in rows),
                all_names_match_bounded_native_model=True,
                previous_corpus_object_resources_unchanged=True,
                names=[dict(name=name, resource=xsr_resource(name), declarations=count)
                       for name, count in sorted(spellings.items())], files=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-sources', action='store_true')
    parser.add_argument('--map-root', type=Path)
    args = parser.parse_args()
    report = dict(scope='offline names only; no asset validity or server availability claim',
                  evidence=evidence(args.check_sources))
    if args.map_root:
        report['corpus'] = audit_names(args.map_root)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
