#!/usr/bin/env python3
"""T035: archive-only by default; optional full static source verification.

Stdlib/local read-only. No socket, subprocess, config, game operation or writes.
Historical packets and synthetic vectors are distinctly labeled. Not a live test.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from research_inventory import virtual_read, HASHES
from gameplay import inventory_entry


def require(ok, message):
    if not ok:
        raise ValueError(message)


def equipment_event(body):
    """Research-only strict schema. No production state mutation."""
    if body and body[0] == 0x8a and len(body) == 18:
        actor, slot = struct.unpack_from('<HB', body, 1)
        require(slot < 15, 'Invalid equip slot')
        return ('equip', actor, slot, body[4:16], int.from_bytes(body[16:18], 'little'))
    if body and body[0] == 0x8b and len(body) == 7:
        actor, appearance, slot, reason = struct.unpack_from('<HHBB', body, 1)
        require(slot < 15, 'Invalid unequip slot')
        # Preserve unknown reason; do not invent success/rejection semantics.
        return ('unequip', actor, slot, reason, appearance)
    raise ValueError('Invalid equipment event length/opcode')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (*HASHES, 'sct', 'root_image'):
        parser.add_argument('--' + name.replace('_', '-'), type=Path)
    args = parser.parse_args()
    names = (*HASHES, 'sct', 'root_image')
    supplied = [getattr(args, n) is not None for n in names]
    require(not any(supplied) or all(supplied), 'Provide all six paths, or none for archive-only')
    report = (ROOT / 'docs/research/equipment-basic.md').read_text()
    archive = json.loads(report.split('<!-- T035-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    require(archive['source_sha256'] == HASHES, 'Archive source pins changed')
    for source, address, raw in archive['anchors']:
        require(source in ('client', 'server') and int(address, 16) > 0 and bytes.fromhex(raw), 'Bad anchor')
    # Independently compare archived historical body to the pinned repo fixture.
    data = (ROOT / 'tests/fixtures/gameplay-fixture.json').read_bytes()
    require(hashlib.sha256(data).hexdigest() == archive['fixture_sha256'], 'Historical fixture changed')
    packets = [bytes.fromhex(r['data']) for r in json.loads(data)]
    body = bytes.fromhex(archive['historical_68_hex'])
    require(body in packets and body[0] == 0x68, 'Archived 68 not in fixture')
    inv = inventory_entry(body)
    require({k: v['item'] for k, v in inv['equipment'].items()} == archive['historical_equipment'], 'Equipment differs')
    require(not any(b and b[0] in (0x8a, 0x8b) for b in packets), 'New live delta evidence requires separate review')
    print('Archive: anchors structurally valid; pinned historical 68 contains 11 equipment records, no 8A/8B operation sample.')
    if all(supplied):
        blobs = {}
        for name, expected in HASHES.items():
            blobs[name] = getattr(args, name).read_bytes()
            require(hashlib.sha256(blobs[name]).hexdigest() == expected, name + ' SHA differs')
        for name, address, raw in archive['anchors']:
            require(virtual_read(blobs[name], int(address, 16), len(bytes.fromhex(raw))).hex() == raw, 'Byte anchor mismatch')
        for opcode, target in ((0x84, 0x80888b4), (0x88, 0x80888cb), (0x89, 0x80888e2)):
            require(struct.unpack('<I', virtual_read(blobs['server'], 0x812cdd8 + 4*(opcode-0x3f), 4))[0] == target, 'Server dispatch differs')
        for opcode, target in ((0x8a, 0x414ace), (0x8b, 0x414add)):
            index = virtual_read(blobs['client'], 0x415024 + opcode, 1)[0]
            require(struct.unpack('<I', virtual_read(blobs['client'], 0x414e3c + 4*index, 4))[0] == target, 'Client dispatch differs')
        from protocol import crypt, TABLE
        from research_hp_item import RawExt, TABLE_HASHES
        sct = args.sct.read_bytes()
        require(hashlib.sha256(sct).hexdigest() == archive['sct_sha256'], 'SCT differs')
        rows = [r.split('\t') for r in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines()]
        catalog = {r[0]: r for r in rows if r[0].isdigit()}
        fs = RawExt(args.root_image)
        try:
            frm, myd = fs.static_table('s_item.frm'), fs.static_table('s_item.MYD')
        finally:
            fs.f.close()
        require(hashlib.sha256(frm).hexdigest() == TABLE_HASHES['s_item.frm'], 's_item.frm differs')
        require(hashlib.sha256(myd).hexdigest() == TABLE_HASHES['s_item.MYD'], 's_item.MYD differs')
        fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', frm)
        start = fields.index(b'idx')
        fields = [s.decode() for s in fields[start:start+50]]
        for row in archive['server_item_rows']:
            at, values = row['offset'], []
            for _ in range(50):
                size = myd[at]; at += 1
                values.append(myd[at:at+size].decode('gb18030')); at += size
            require(at-row['offset'] == row['length'], 'Pinned row length differs')
            require(hashlib.sha256(myd[row['offset']:at]).hexdigest() == row['sha256'], 'Pinned row differs')
            record = dict(zip(fields, values))
            require({k: record[k] for k in row['fields']} == row['fields'], 'Server fields differ')
            require(catalog[record['idx']][14:17] == [record['equip_part'+str(i)] for i in range(3)], 'Client/server allowed slots differ')
        print('Full-source: four source SHA pins, PE/ELF anchors, dispatch, SCT and four static s_item rows PASS.')
    else:
        print('Archive-only: originals, disassemblies, SCT and server tables NOT reauthenticated; archive presence is not source proof.')
    rec = struct.pack('<HHBBIBB', 100, 1, 0, 0, 0, 0, 0)
    equip = struct.pack('<BHB', 0x8a, 22, 1) + rec + struct.pack('<H', 0)
    unequip = struct.pack('<BHHBB', 0x8b, 22, 0, 1, 0)
    require(equipment_event(equip) == ('equip', 22, 1, rec, 0), 'Equip schema failed')
    require(equipment_event(unequip) == ('unequip', 22, 1, 0, 0), 'Unequip schema failed')
    for bad in (equip[:-1], equip+b'\0', unequip[:-1], unequip+b'\0', equip[:3]+b'\x0f'+equip[4:], unequip[:5]+b'\x0f'+unequip[6:]):
        try:
            equipment_event(bad)
        except ValueError:
            pass
        else:
            raise ValueError('Accepted malformed event')
    # Valid wire slot14 vs invalid15; slot0 accepted structurally, not a usable UI target.
    require(equipment_event(equip[:3]+b'\x0e'+equip[4:])[2] == 14, 'Slot14 rejected')
    require(bytes([0x88,5,1]).hex() == '880501' and bytes([0x89,1]).hex() == '8901', 'Request vector failed')
    print('Synthetic only, NOT SENT: requests 880501 / 8901; strict 18-byte 8A and 7-byte 8B lengths/bounds PASS.')
    print('PASS static research only; live equip/unequip/refusal/reconnect/persistence/appearance NOT tested.')


if __name__ == '__main__':
    main()
