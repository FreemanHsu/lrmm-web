#!/usr/bin/env python3
"""T066 offline archive verifier. No transport, Lua execution, SQL or writes.

Default uses only the checked-in report and historical fixtures. Full sources
are optional and must all be provided; no temporary-directory defaults.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import HASHES, virtual_read


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def catalog(body):
    """Research-only decoder of ordinary mode-0 9C; never grants permission."""
    require(len(body) >= 5 and body[0] == 0x9c, 'Invalid catalog header')
    require(body[1] < 64 and body[2] == 0, 'Not ordinary NPC mode zero')
    require(body[4] <= 100 and len(body) == 5 + 9 * body[4], 'Invalid catalog size')
    rows = []
    for i in range(body[4]):
        kind, item, price = struct.unpack_from('<BII', body, 5 + i * 9)
        rows.append({'slot': i, 'kind': kind, 'item': item, 'base_price': price})
    return {'npc': body[1], 'tax_ratio': body[3], 'rows': rows}


def gold(body):
    require(len(body) == 5 and body[0] == 0xbe, 'Invalid BE')
    return int.from_bytes(body[1:], 'little')


def lp_fields(raw, count, encoding='utf-8'):
    at, out = 0, []
    for _ in range(count):
        require(at < len(raw), 'Truncated row')
        size = raw[at]
        at += 1
        require(at + size <= len(raw), 'Truncated field')
        out.append(raw[at:at + size].decode(encoding))
        at += size
    require(at == len(raw), 'Unexpected row tail')
    return out


def static_member(fs, name):
    require(name in {'s_npc.frm', 's_npc.MYD', 's_npc_sale.frm',
                     's_npc_sale.MYD', 's_item.frm', 's_item.MYD'}, 'Non-static file')
    parent = 2
    for part in ('var', 'lib', 'mysql', 'S_Data', name):
        data, at = fs.content(parent), 0
        while at < len(data):
            child, length, count, _ = struct.unpack_from('<IHBB', data, at)
            require(length >= 8 and at + length <= len(data), 'Bad directory')
            if child and data[at + 8:at + 8 + count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    return fs.content(parent)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in (*HASHES, 'root_image', 'npc_sct'):
        ap.add_argument('--' + name.replace('_', '-'), type=Path)
    args = ap.parse_args()
    supplied = [getattr(args, name) is not None for name in (*HASHES, 'root_image', 'npc_sct')]
    require(not any(supplied) or all(supplied), 'Provide all six source paths, or none')
    report = (ROOT / 'docs/research/basic-shop.md').read_text()
    archive = json.loads(report.split('<!-- T066-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    require(archive['source_sha256'] == HASHES, 'Source pins changed')
    for anchor in archive['anchors']:
        require(sha(bytes.fromhex(anchor['hex'])) == anchor['sha256'], 'Anchor checksum differs')
    anchors = {(a['source'], a['address']): bytes.fromhex(a['hex']) for a in archive['anchors']}
    for source, address, expected in [('server', '0812cf48', 0x808896c),
                                      ('server', '0812cf50', 0x8088983),
                                      ('server', '0812e0d8', 0x80cabe2),
                                      ('client', '00414f74', 0x414bbe),
                                      ('client', '00414fc4', 0x414ce0)]:
        require(struct.unpack('<I', anchors[source, address])[0] == expected, 'Dispatch differs')
    for row in archive['static_rows']:
        require(sha(bytes.fromhex(row['hex'])) == row['sha256'], 'Row checksum differs')
    npc, sale, item = [bytes.fromhex(r['hex']) for r in archive['static_rows']]
    require(lp_fields(npc, 10)[0::2] == ['90', '2', '100', '0', '50'], 'NPC row differs')
    require(lp_fields(npc, 10)[3:6] == ['57', '100', '104'], 'NPC position differs')
    require(struct.unpack('<BHB I H', sale) == (255, 90, 2, 3704, 50), 'Sale row differs')
    fields = lp_fields(item, 50, 'gb18030')
    require((fields[0], fields[2], fields[5], fields[6]) == ('3704', '10000', '2', '999'), 'Item differs')
    for fixture in archive['fixtures']:
        data = (ROOT / fixture['path']).read_bytes()
        require(sha(data) == fixture['sha256'], 'Historical fixture changed')
        packets = json.loads(data)
        bodies = [bytes.fromhex(r['data']) for r in packets]
        require(not any(b[0] in (0x9c, 0x9d, 0xbe) for b in bodies), 'New shop/gold evidence needs review')
        if 'historical_gold' in fixture:
            initial = next(b for b in bodies if b[0] == 0x66)
            require(int.from_bytes(initial[27:31], 'little') == fixture['historical_gold'], '66 gold differs')
    # These vectors are fabricated schema checks, not historical/live packets.
    example = bytes.fromhex('9c0300640102780e000088130000')
    require(catalog(example) == {'npc': 3, 'tax_ratio': 100, 'rows': [
        {'slot': 0, 'kind': 2, 'item': 3704, 'base_price': 5000}]}, 'Catalog vector differs')
    require(gold(bytes.fromhex('beffffffff')) == 0xffffffff, 'Unsigned gold differs')
    # Inspect a literal, never produce a sendable API or call a GameClient.
    require(struct.unpack('<BBBBBH', bytes.fromhex('9d036401000100')) ==
            (0x9d, 3, 100, 1, 0, 1), 'One-item quantity layout differs')
    failures = 0
    for decoder, body in [(catalog, example[:-1]), (catalog, example + b'\0'),
                          (catalog, b'\x9c\x40\0\x64\0'), (catalog, b'\x9c\0\1\x64\0'),
                          (catalog, b'\x9c\0\0\x64\x65'), (gold, b'\xbe\0'),
                          (gold, b'\xbe\0\0\0\0\0')]:
        try:
            decoder(body)
        except ValueError:
            failures += 1
        else:
            raise ValueError('Malformed vector accepted')
    require(failures == 7, 'Boundary checks incomplete')
    if all(supplied):
        blobs = {name: getattr(args, name).read_bytes() for name in HASHES}
        for name, expected in HASHES.items():
            require(sha(blobs[name]) == expected, name + ' SHA differs')
        for anchor in archive['anchors']:
            raw = bytes.fromhex(anchor['hex'])
            require(virtual_read(blobs[anchor['source']], int(anchor['address'], 16), len(raw)) == raw,
                    'Source machine anchor differs')
        from research_hp_item import RawExt
        fs = RawExt(args.root_image)
        try:
            tables = {name: static_member(fs, name) for name in archive['table_sha256']}
        finally:
            fs.f.close()
        for name, expected in archive['table_sha256'].items():
            require(sha(tables[name]) == expected, name + ' SHA differs')
        for row in archive['static_rows']:
            raw = bytes.fromhex(row['hex'])
            require(tables[row['file']][row['offset']:row['offset'] + len(raw)] == raw, 'Pinned table row differs')
        data = tables['s_npc_sale.MYD']
        require(len(data) % 10 == 0, 'Pinned fixed-row MYD size differs')
        matches = [(at, *struct.unpack_from('<HB I H', data, at + 1))
                   for at in range(0, len(data), 10) if data[at] == 255 and
                   struct.unpack_from('<I', data, at + 4)[0] == 3704]
        require(matches == [(13820, 90, 2, 3704, 50)], '3704 sale references differ')
        sct = args.npc_sct.read_bytes()
        require(sha(sct) == archive['npc_sct_sha256'], 'NPC SCT differs')
        from research_hp_item import crypt, TABLE
        require(crypt(sct, 123, TABLE[500]).decode('gb18030') == archive['npc_sct_plain'], 'SCT text differs')
        print('Full-source PASS: pinned binaries/assembly, machine anchors, six static tables, 3704 sale row and NPC SCT.')
    else:
        print('Archive-only PASS: byte checksums, archived static rows, historical 66 gold and 7 malformed vectors; originals NOT reauthenticated.')
    print('No shop request sent. No current deployment/availability/transaction claim.')


if __name__ == '__main__':
    main()
