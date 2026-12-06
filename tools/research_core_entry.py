#!/usr/bin/env python3
"""T021 local static checks. Default ARCHIVE-ONLY, not binary/live validation.

Explicitly provide all four source paths to authenticate PE/ELF and disassembly.
No networking, account settings, subprocesses or writes; synthetic data NOT SENT.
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
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import pet_entry
from gameplay import inventory_entry
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import virtual_read, HASHES

FIXTURE_SHA = 'b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a'
# Selected original executable bytes archived below; virtual addresses, not offsets.
ANCHORS = {'server': [(134956252, '31ff'),
            (134956272, '83c70181c6ac04000081c3ac04000083ff14743580bb141200000074e3'),
            (134956315, 'e87013feff'),
            (134956338, 'e889020300ebb7'),
            (134956365, 'e84eb2feff'),
            (134870975, 'c744240468000000'),
            (134871332, 'e8974e0400'),
            (134830271, 'c744240467000000'),
            (134830291, 'c744240878000000'),
            (134570929,
             'c74424080e100000897c2404891c24e80367ffffc78310100000000000008b460483460801899810100000895e04'),
            (134570823, '8b8710100000836e08018906'),
            (135153674, 'c70424cc051009e86a1bf7ff'),
            (135161590, '85c00f8516010000'),
            (135162015, '0fb745ee66897df08d0480c1e0020305a47b250883c008890424e8c2faf6ff'),
            (135155928, '0fb745ee668975f08d0480c1e0020305a47b250883c008890424e849b2faff'),
            (135172498, 'e899bfffffe824bdffff8d742600e87bd3ffff'),
            (134769538, 'c6470102'),
            (134769652, 'e887f7fcff'),
            (134771986, '3c667511895d0883c4045b5de9fdfdffff'),
            (134771916, 'e81fdb0200'),
            (134966330, 'e8e15effff8b5508891424e8c6d7ffff'),
            (135086519, 'e844cffbff84c07466'),
            (135086567, 'c744241406000000'),
            (134769445, 'c7442404b1000000')],
 'client': [(4206346, '6a788d44240c50e84ae80400'),
            (4206382, 'e82da40100'),
            (4244346, 'e861170100'),
            (4316082, '8dbe68560000bd03000000'),
            (4316112, '8dbe505c0000bd14000000'),
            (4720665, '6a69')]}


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--' + name.replace('_', '-'), type=Path)
    args = parser.parse_args()
    given = [getattr(args, name) is not None for name in HASHES]
    require(not any(given) or all(given), 'Supply all four sources, or none for archive-only mode')
    report = (ROOT / 'docs/research/core-entry-barrier.md').read_text()
    count = sum(map(len, ANCHORS.values()))
    for anchors in ANCHORS.values():
        for address, expected in anchors:
            require(f'{address:#010x}' in report and expected in report, 'Archived anchor absent')
    print(f'Archived machine-code anchors: {count} present (presence only, not source authentication)')
    if all(given):
        sources = {}
        for name, expected in HASHES.items():
            sources[name] = getattr(args, name).read_bytes()
            digest = hashlib.sha256(sources[name]).hexdigest()
            require(digest == expected, f'{name}: source SHA changed: {digest}')
            print(f'{name} SHA-256: {digest}')
        for name, anchors in ANCHORS.items():
            for address, expected in anchors:
                require(virtual_read(sources[name], address, len(bytes.fromhex(expected))).hex() == expected,
                        f'{name}: anchor mismatch {address:#010x}')
        for op, target in [(0x66, 0x414975), (0x67, 0x414984), (0x68, 0x414993)]:
            index = virtual_read(sources['client'], 0x415024 + op, 1)[0]
            actual, = struct.unpack('<I', virtual_read(sources['client'], 0x414e3c + 4 * index, 4))
            require(actual == target, 'Client dispatch differs')
        asm = sources['server_asm'].decode()
        for target, expected in [(0x809d370, []), (0x80b4410, [0x80b6c45]),
                                 (0x80b4ff0, [0x80874cc]), (0x80b4240, [0x80b4443])]:
            refs = [int(m.group(1), 16) for m in re.finditer(
                rf'(?m)^\s*([0-9a-f]+):\s+(?:call|jmp)\s+0x{target:x}\s', asm)]
            require(refs == expected, f'Direct reference set differs for {target:#x}')
        print(f'PE/ELF {count} anchors; 66/67/68 dispatch; direct references: PASS')
    else:
        print('ARCHIVE-ONLY: original binaries/disassemblies NOT reverified; explicit paths required for that check')
    data = (ROOT / 'tests/fixtures/entry-packets.json').read_bytes()
    require(hashlib.sha256(data).hexdigest() == FIXTURE_SHA, 'Fixture baseline changed')
    bodies = [bytes.fromhex(row['data']) for row in json.loads(data)]
    ops = [b[0] for b in bodies]
    require(ops == [0x66] + [0x67] * 6 + [0x68, 0x4a, 0x46, 0x44, 0xce] + [0x6a] * 5,
            'Historical selected-op sequence differs')
    pets = [pet_entry(b) for b in bodies if b[0] == 0x67]
    require([(p['storage'], p['slot'], p['resource']) for p in pets] ==
            [(0, 0, 1318), (0, 1, 2035), (0, 2, 2034), (1, 0, 543), (1, 1, 543), (1, 2, 543)],
            'Historical pet layout differs')
    inventory_entry(bodies[7])
    require(len({hashlib.sha256(b[1:]).hexdigest() for b in bodies if b[0] == 0x67}) == 6,
            'Historical complete-record fingerprints differ')
    print('Historical fixture: six records precede valid68; six distinct record120 hashes; not empty/full live coverage')
    # Annotated loop-contract model, NOT the server binary and NOT production state.
    # Exercise all battle masks and all pocket counts with rotating holes/last slot.
    vectors = 0
    for battle_mask in range(8):
        for pocket_count in range(21):
            for rotation in range(20):
                occupied = {(rotation + i) % 20 for i in range(pocket_count)}
                expected = [(0, i) for i in range(3) if battle_mask & (1 << i)]
                expected += [(1, i) for i in range(20) if i in occupied]
                packets = []
                for storage, slot in expected:
                    record = bytearray(120)
                    record[:4] = struct.pack('<BBH', storage, slot, 543)
                    packets.append(b'\x67' + record)
                require(all(b[0] != 0x68 for b in packets), 'Prefix falsely contains barrier')
                packets.append(bytes.fromhex('680000'))
                decoded = [pet_entry(b) for b in packets[:-1]]
                require([(p['storage'], p['slot']) for p in decoded] == expected, 'Synthetic parser layout differs')
                require(len(set(range(20)) - {p['slot'] for p in decoded if p['storage'] == 1}) == 20 - pocket_count,
                        'Synthetic empty-slot model differs')
                inventory_entry(packets[-1])
                vectors += 1
    for bad in (b'\x67', b'\x67' + bytes(119), b'\x67' + bytes(121)):
        try:
            pet_entry(bad)
        except ValueError:
            pass
        else:
            raise ValueError('Invalid record length accepted')
    print(f'Synthetic parser/loop-contract vectors: {vectors} PASS (NOT SENT; not binary execution or gateway lifecycle tests)')
    print('PASS: finite static scope. No live entry/core pickup/persistence coverage claimed.')


if __name__ == '__main__':
    main()
