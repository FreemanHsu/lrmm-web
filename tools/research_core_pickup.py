#!/usr/bin/env python3
"""T020 static verification only: local files, hashes, byte anchors and fixtures.

No sockets, credentials, gateway, subprocesses, game requests or writes. Default
checks archived evidence and repository fixtures; supplying all four source paths
also verifies the original PE/ELF and disassemblies. All printed vectors are NOT SENT.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'gateway'))
from entry import pet_entry
from gameplay import ground_entry
sys.path.insert(0, str(ROOT / 'tools'))
from research_inventory import virtual_read, HASHES

ANCHORS = {
    'client': [(0x41bb36, '6881000000'),
               (0x41bb4f, '8b8424fc150000508d4c2404e8805a0300')],
    'server': [(0x80e0576, 'e805cefeff663dff0089c1'),
               (0x80e05d8, 'e80309fbff6683f80177c9'),
               (0x80bbbda, '83fe1474a380b8141200000075e0'),
               (0x80bbc28, 'c6431001884b11'),
               (0x80bbe49, 'c744240486000000'),
               (0x80958bf, 'c744240467000000'),
               (0x80958d3, 'c744240878000000'),
               (0x80d567a, '80cc20'),
               (0x80accfc, 'c683d7ae010001')],
}
FIXTURES = {
    'entry-packets.json': 'b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a',
    'gameplay-fixture.json': '94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f',
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        parser.add_argument('--' + name.replace('_', '-'), type=Path)
    args = parser.parse_args()
    given = [getattr(args, name) is not None for name in HASHES]
    require(not any(given) or all(given), 'Provide all four source paths, or none for archive-only verification')
    report = (ROOT / 'docs/research/core-pickup.md').read_text()
    for kind, anchors in ANCHORS.items():
        for address, expected in anchors:
            require(f'{address:#010x}' in report and expected in report, 'Missing archived byte anchor')
    print('Archived byte anchors: 11 present (presence check, not independent source authentication)')
    if all(given):
        data = {}
        for name, expected in HASHES.items():
            data[name] = getattr(args, name).read_bytes()
            digest = hashlib.sha256(data[name]).hexdigest()
            require(digest == expected, f'{name}: unreviewed source SHA {digest}')
            print(f'{name} SHA-256: {digest}')
        dispatch, = struct.unpack('<I', virtual_read(data['server'], 0x812cdd8 + 4 * (0x81 - 0x3f), 4))
        require(dispatch == 0x808886f, 'Server 81 dispatch changed')
        for name, anchors in ANCHORS.items():
            for address, expected in anchors:
                require(virtual_read(data[name], address, len(bytes.fromhex(expected))).hex() == expected,
                        f'{name}: byte anchor mismatch at {address:#010x}')
        print('PE/ELF 11 byte anchors and server 81 dispatch: PASS')
    else:
        print('Archive-only mode: original binaries/disassemblies NOT reverified; use explicit paths for full verification')
    pets, wire = [], []
    for name, expected in FIXTURES.items():
        data = (ROOT / 'tests/fixtures' / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == expected, f'{name}: fixture baseline changed')
        # Select only non-authentication packet types; never print arbitrary fixture bodies.
        for row in json.loads(data):
            body = bytes.fromhex(row['data'])
            if body and body[0] == 0x67:
                p = pet_entry(body)
                pets.append((p['storage'], p['slot'], p['resource']))
            elif body and body[0] in (0x70, 0x86, 0x87):
                wire.append(body)
    require(pets == [(0, 0, 1318), (0, 1, 2035), (0, 2, 2034),
                     (1, 0, 543), (1, 1, 543), (1, 2, 543)], 'Historical six-pet fixture differs')
    require(not any(b[0] == 0x70 and ground_entry(b)['kind'] == 1 for b in wire),
            'Fixture scope changed: inspect new core sample separately')
    require(bytes.fromhex('8716600000') in wire, 'Historical ordinary pickup packet missing')
    print('Historical fixtures: six existing pet records; ordinary pickup only, no core pickup proof')
    # Synthetic examples deliberately include core variant 0: the count-shaped field
    # is NOT a stack quantity. A packed 0x2004 is NOT a valid request ID.
    for variant in (0, 1):
        body = struct.pack('<BHIHBB', 0x70, 0x2004, 419, variant, 45, 166)
        parsed = ground_entry(body)
        require((parsed['id'], parsed['kind'], parsed['resource'], parsed['variant']) ==
                (4, 1, 419, variant), 'Ground parser changed')
        require('count' not in parsed and 'item' not in parsed, 'Core confused with ordinary item')
    require(struct.pack('<BH', 0x81, 4).hex() == '810400', 'Request vector mismatch')
    for bad in (b'\x67', b'\x67' + bytes(119), b'\x67' + bytes(121)):
        try:
            pet_entry(bad)
        except ValueError:
            pass
        else:
            raise ValueError('Pet parser accepted wrong length')
    print('Synthetic: ground kind1/id4/resource419; request 810400; actor22 pickup 8716600400 (NOT SENT)')
    print('PASS: static scope only. No new random drop, live pickup, refusal or persistence validated.')


if __name__ == '__main__':
    main()
