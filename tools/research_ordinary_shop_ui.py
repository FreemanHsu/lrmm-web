#!/usr/bin/env python3
"""T075 read-only archive/full-source verifier; no network, game, SQL or writes.

Default validates checked-in excerpts and explicit dispatch/call relations.
It does not emulate the GUI or independently prove every control-flow claim.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    'client': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'client_asm': 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e',
    'npc_sct': 'd7c22ff9e23de84093b99ac4404d26f987338f82de272eceede160294a208925',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pe_read(data, address, size):
    require(data[:2] == b'MZ', 'Expected PE')
    pe = struct.unpack_from('<I', data, 0x3c)[0]
    require(data[pe:pe + 4] == b'PE\0\0', 'Expected PE signature')
    count = struct.unpack_from('<H', data, pe + 6)[0]
    optional = struct.unpack_from('<H', data, pe + 20)[0]
    require(struct.unpack_from('<H', data, pe + 24)[0] == 0x10b, 'Expected PE32')
    base = struct.unpack_from('<I', data, pe + 52)[0]
    for i in range(count):
        at = pe + 24 + optional + 40 * i
        _, rva, length, raw = struct.unpack_from('<4I', data, at + 8)
        va = base + rva
        if va <= address and address + size <= va + length:
            return data[raw + address - va:raw + address - va + size]
    raise ValueError(f'Unmapped PE address {address:08x}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in PINS:
        parser.add_argument('--' + name.replace('_', '-'), type=Path)
    args = parser.parse_args()
    provided = [getattr(args, name) is not None for name in PINS]
    require(not any(provided) or all(provided), 'Provide all three original paths, or none')
    report = (ROOT / 'docs/research/ordinary-shop-ui.md').read_text()
    archive = json.loads(report.split('<!-- T075-ARCHIVE -->\n```json\n', 1)[1].split('\n```', 1)[0])
    require(archive['source_sha256'] == PINS, 'Source pins differ')
    segments = []
    for part in archive['anchors']:
        raw = bytes.fromhex(part['hex'])
        require(raw and sha(raw) == part['sha256'], 'Machine excerpt SHA differs')
        require(sha(part['assembly'].encode()) == part['assembly_sha256'], 'Assembly excerpt SHA differs')
        segments.append((int(part['address'], 16), raw))

    def archived(address, size):
        for start, raw in segments:
            if start <= address and address + size <= start + len(raw):
                return raw[address - start:address - start + size]
        raise ValueError(f'Missing archive bytes {address:08x}')

    def word(address):
        return struct.unpack('<I', archived(address, 4))[0]

    for edge in archive['relative_edges']:
        at, target = int(edge['address'], 16), int(edge['target'], 16)
        raw = archived(at, 5)
        require(raw[0] in (0xe8, 0xe9), 'Expected direct call/jump')
        require(at + 5 + struct.unpack('<i', raw[1:])[0] == target, 'Direct edge differs')
    require(word(0x486898 + 4 * archived(0x4868cc, 1)[0]) == 0x4862cb, 'Type2 menu route differs')
    require(word(0x40fe70) == 0x40f6a0, 'Type2 9C route differs')
    for control, target in [(0x1bb, 0x48d19d), (0x1c7, 0x48d19d),
                            (0x1bd, 0x48ce2f), (0x1c6, 0x48d29c),
                            (0x1f3, 0x48dcf1), (0x1f4, 0x48dc46)]:
        selector = archived(0x492054 + control - 8, 1)[0]
        require(word(0x491c74 + 4 * selector) == target, 'Control route differs')
    require(word(0x49256c + 4 * archived(0x4925b3, 1)[0]) == 0x48e578, 'Quantity route differs')
    require(word(0x4925d0) == 0x48e58e, 'Mode0 local cart route differs')
    require(word(0x4924fc) == 0x48d2b2, 'Mode0 purchase route differs')
    require(word(0x482054) == 0x481f7e, 'Mode0 opcode route differs')
    for op, target in [(0x52, 0x4148ee), (0x6d, 0x4149cf), (0x9c, 0x414bbe)]:
        case = archived(0x415024 + op, 1)[0]
        require(word(0x414e3c + case * 4) == target, 'Packet route differs')
    require(archive['npc_sct_plain'].splitlines()[0].split('\t')[5] == '2', 'SCT menu type differs')
    require(archive['npc_sct_plain'].splitlines()[3].split('\t')[0] == '买@卖', 'SCT menu text differs')
    if all(provided):
        blobs = {name: getattr(args, name).read_bytes() for name in PINS}
        for name, expected in PINS.items():
            require(sha(blobs[name]) == expected, name + ' SHA differs')
        asm = blobs['client_asm'].decode()
        for part in archive['anchors']:
            raw = bytes.fromhex(part['hex'])
            require(pe_read(blobs['client'], int(part['address'], 16), len(raw)) == raw,
                    'Original machine excerpt differs')
            require(not part['assembly'] or part['assembly'] in asm, 'Original assembly excerpt differs')
        # Existing research-only decryptor; imported only for explicit full-source.
        import sys
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(ROOT / 'tools'))
        from research_hp_item import crypt, TABLE
        require(crypt(blobs['npc_sct'], 123, TABLE[500]).decode('gb18030') == archive['npc_sct_plain'],
                'Original SCT plaintext differs')
        print('Full-source PASS: pinned EXE/assembly/SCT, all archived bytes, assembly excerpts and SCT text.')
    else:
        print('Archive-only PASS: excerpt integrity, direct edges, packet/menu/control/quantity dispatch and SCT text.')
        print('Original sources NOT reauthenticated; this is not GUI execution or a live transaction test.')
    print(f'{len(segments)} machine anchors; {len(archive["relative_edges"])} direct edges. No request sent.')


if __name__ == '__main__':
    main()
