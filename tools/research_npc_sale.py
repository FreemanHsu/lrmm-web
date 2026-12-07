#!/usr/bin/env python3
"""T372 read-only archive/source verifier and synthetic schema checks.

No transport, SQL, request encoder or game action. All original paths are
explicit and optional as one set; default only reads repository evidence.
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
from research_basic_shop import lp_fields, static_member
from research_inventory import HASHES, virtual_read


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def sale_service(body):
    require(type(body) is bytes and len(body) == 5, 'Service size/type')
    require(body[0] == 0x9c and body[1] <= 63 and body[2] == 1,
            'Service opcode/NPC/mode')
    require(body[3] == 2, 'Not ordinary item sale')
    return {'npc': body[1], 'mode': 1, 'sell_type': 2, 'sell_ratio': body[4]}


def one_sale(body):
    """Parse a fabricated single-item vector, never construct/send an order."""
    require(type(body) is bytes and len(body) == 6, 'Order size/type')
    op, npc, lines, slot, quantity = struct.unpack('<BBBBH', body)
    require(op == 0x9e and npc <= 63 and lines == 1 and slot <= 79
            and quantity == 1, 'Not single ordinary item schema')
    return npc, slot, quantity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    names = (*HASHES, 'root_image')
    for name in names:
        parser.add_argument('--' + name.replace('_', '-'), type=Path)
    args = parser.parse_args()
    supplied = [getattr(args, name) is not None for name in names]
    require(not any(supplied) or all(supplied), 'Provide all five paths or none')
    report = (ROOT / 'docs/tasks/T372-npc-sale-semantics.md').read_text()
    archive = json.loads(report.split('<!-- T372-ARCHIVE -->\n```json\n', 1)[1]
                         .split('\n```', 1)[0])
    require(archive['source_sha256'] == HASHES, 'Source pins changed')
    anchors = {}
    for a in archive['anchors']:
        raw = bytes.fromhex(a['hex'])
        require(sha(raw) == a['sha256'], 'Anchor checksum')
        anchors[a['source'], a['address']] = raw
    require(anchors['server', '0812cf54'] == struct.pack('<I', 0x808899a),
            '9E dispatch')
    require(anchors['server', '08127bc0'] == struct.pack('<f', 100.0),
            'Ratio denominator')
    require(anchors['client', '004924ec'] == struct.pack('<I', 0x48cfc9),
            'Sale selection mode1 dispatch')
    require(anchors['client', '004925d4'] == struct.pack('<I', 0x48e658),
            'Sale quantity mode1 dispatch')
    fields = archive['fields']
    candidates = {}
    for row in archive['static_rows']:
        raw = bytes.fromhex(row['hex'])
        require(sha(raw) == row['sha256'], 'Static row checksum')
        if row['file'] == 's_item.MYD':
            item = dict(zip(fields, lp_fields(raw, 50, 'gb18030')))
            require(item['idx'] == str(row['item']), 'Item ID differs')
            candidates[row['item']] = item
        else:
            npc = lp_fields(raw, 10)
            require(npc[0] == '90' and npc[2:6] == ['2', '57', '100', '104']
                    and npc[7:9] == ['2', '50'], 'NPC90 static service differs')
    require(set(candidates) == {*range(5904, 5911), 8115, 8326, 8593}, 'Candidate scope')
    for key in range(5904, 5911):
        item = candidates[key]
        require(item['price'] == ('550' if key <= 5907 else '825'), 'Static price')
        require([item[k] for k in ('type', 'maxCnt', 'duration', 'duration_type',
                                  'restrict_type', 'make_synergy_type', 'make_synergy_level')]
                == ['1', '0', '0', '0', '2', '0', '0'], 'Plain candidate fields')
        require(int(item['restrict_type']) & 1 == 0, 'NPC sell restricted')
    require(candidates[8115]['price'] == candidates[8593]['price'] == '0', 'Zero price exclusions')
    require(candidates[8326]['duration_type'] == '1', 'Duration exclusion')
    require((550 * 50 // 100, 825 * 50 // 100, (825 * 50 // 100) * 2)
            == (275, 412, 824), 'Unit truncation examples')
    # Fabricated schema vectors, not actual packets or authorization.
    service = bytes.fromhex('9c03010232')
    order = bytes.fromhex('9e0301030100')
    require(sale_service(service) == {'npc': 3, 'mode': 1, 'sell_type': 2, 'sell_ratio': 50},
            'Service example')
    require(one_sale(order) == (3, 3, 1), 'Order example')
    bad = [(sale_service, x) for x in (service[:-1], service+b'\0',
           bytes.fromhex('9c40010232'), bytes.fromhex('9c03000232'),
           bytes.fromhex('9c03010132'), bytearray(service))]
    bad += [(one_sale, x) for x in (order[:-1], order+b'\0',
            bytes.fromhex('9e4001030100'), bytes.fromhex('9e0300030100'),
            bytes.fromhex('9e0301500100'), bytes.fromhex('9e0301030000'),
            bytes.fromhex('9e0301030200'), bytearray(order))]
    for decoder, body in bad:
        try:
            decoder(body)
        except ValueError:
            pass
        else:
            raise ValueError('Malformed vector accepted')
    if all(supplied):
        blobs = {name: getattr(args, name).read_bytes() for name in HASHES}
        require(all(sha(blobs[k]) == v for k, v in HASHES.items()), 'Original source SHA')
        for a in archive['anchors']:
            raw = bytes.fromhex(a['hex'])
            require(virtual_read(blobs[a['source']], int(a['address'], 16), len(raw)) == raw,
                    'Original machine anchor')
        from research_hp_item import RawExt
        fs = RawExt(args.root_image)
        try:
            tables = {k: static_member(fs, k) for k in archive['table_sha256']}
        finally:
            fs.f.close()
        require(all(sha(tables[k]) == v for k, v in archive['table_sha256'].items()),
                'Original static table SHA')
        for row in archive['static_rows']:
            raw = bytes.fromhex(row['hex'])
            require(tables[row['file']][row['offset']:row['offset']+len(raw)] == raw,
                    'Original static row')
        print('Full-source PASS: four pinned originals, 25 machine anchors, four static tables, 11 rows.')
    else:
        print('Archive-only PASS: original files NOT reauthenticated; 25 anchors and 11 rows consistent.')
    print('14 malformed vectors rejected. No live quote, game action or transaction verified.')


if __name__ == '__main__':
    main()
