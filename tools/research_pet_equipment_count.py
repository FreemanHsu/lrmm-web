#!/usr/bin/env python3
"""T273 bounded offline archive verification; --sources reads four fixed files.

No gateway import, original-program execution, network, credentials or writes.
The length arithmetic below is a synthetic contract check, not a live packet.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ARCHIVE = Path(__file__).resolve().parents[1] / 'tests/fixtures/t273-pet-equipment-count/evidence.json'
ARCHIVE_SHA = 'b1a5459f383097425fe8ac084791f326d585cd139163e01e48c2b92aee7f219a'
SOURCES = {
    'client': Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'),
    'client_asm': Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'),
    'server': Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer'),
    'server_asm': Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm'),
}
ANCHORS = (
    ('server', 0x8094bda, 'c6862804000000'),
    ('server', 0x809a075, 'c6872804000000'),
    ('server', 0x809567a, '0fb68628040000884365'),
    ('server', 0x80b3ee1, '80bc3040060000000f84bd000000'),
    ('server', 0x80b3f1d, '0fb6421039f80f8e83000000'),
    ('client', 0x451700, '33d2668b91e41500000fb7c28b44080683c204668991e4150000c3'),
    ('client', 0x414634, 'b979050000bfb05d5300f3a58d4c240c66a5'),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def virtual_read(data, address, size):
    if data[:4] == b'\x7fELF':
        require(data[4:6] == b'\x01\x01', 'ELF format')
        offset = struct.unpack_from('<I', data, 28)[0]
        stride, count = struct.unpack_from('<HH', data, 42)
        for i in range(count):
            kind, raw, va, _, length, *_ = struct.unpack_from('<8I', data, offset + i * stride)
            if kind == 1 and va <= address and address + size <= va + length:
                return data[raw + address - va:raw + address - va + size]
    elif data[:2] == b'MZ':
        pe = struct.unpack_from('<I', data, 0x3c)[0]
        require(data[pe:pe + 4] == b'PE\0\0', 'PE format')
        count = struct.unpack_from('<H', data, pe + 6)[0]
        optional_size = struct.unpack_from('<H', data, pe + 20)[0]
        base = struct.unpack_from('<I', data, pe + 52)[0]
        for i in range(count):
            section = pe + 24 + optional_size + 40 * i
            _, rva, length, raw = struct.unpack_from('<4I', data, section + 8)
            va = base + rva
            if va <= address and address + size <= va + length:
                return data[raw + address - va:raw + address - va + size]
    raise ValueError('Unmapped address')


def verify_archive(raw):
    require(len(raw) == 12780 and hashlib.sha256(raw).hexdigest() == ARCHIVE_SHA,
            'Archive checksum/size mismatch')
    evidence = json.loads(raw)
    require(evidence['format'] == 't273-v1' and len(evidence['windows']) == 26,
            'Archive manifest mismatch')
    for w in evidence['windows']:
        require(len(bytes.fromhex(w['hex'])) == w['size'], 'Window length mismatch')
    for source, address, expected in ANCHORS:
        matches = [w for w in evidence['windows'] if w['source'] == source
                   and w['va'] <= address and address + len(expected) // 2 <= w['va'] + w['size']]
        require(len(matches) == 1, 'Anchor containment mismatch')
        w = matches[0]
        off = address - w['va']
        require(bytes.fromhex(w['hex'])[off:off + len(expected) // 2].hex() == expected,
                'Semantic anchor mismatch')
    return evidence


def verify_sources(evidence, data):
    for name, expected in evidence['sources'].items():
        require(hashlib.sha256(data[name]).hexdigest() == expected, 'Source SHA mismatch: ' + name)
    for w in evidence['windows']:
        require(virtual_read(data[w['source']], w['va'], w['size']).hex() == w['hex'],
                'Source window mismatch: ' + w['name'])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--sources', action='store_true')
    args = parser.parse_args()
    raw = ARCHIVE.read_bytes()
    evidence = verify_archive(raw)
    negative_checks = 0
    for bad in (raw[:-1], raw + b'\0', bytes([raw[0] ^ 1]) + raw[1:]):
        try:
            verify_archive(bad)
        except ValueError:
            negative_checks += 1
        else:
            raise ValueError('Corrupt archive accepted')
    # Each body includes opcode, pocket/active (or active/pocket), then u32s.
    for n, expected in enumerate((3, 7, 11, 15)):
        summon = bytes((0x8f, 19, 2)) + b''.join(struct.pack('<I', i + 1) for i in range(n))
        require(len(summon) == expected, 'Synthetic 8F length')
        recall = bytes((0x8e, 2, 19)) + struct.pack('<III', 0, 0xffffffff, 7)
        require(len(recall) == 15, 'Synthetic 8E length')
    if args.sources:
        data = {name: path.read_bytes() for name, path in SOURCES.items()}
        verify_sources(evidence, data)
        corrupt = dict(data, server=data['server'] + b'\0')
        try:
            verify_sources(evidence, corrupt)
        except ValueError:
            negative_checks += 1
        else:
            raise ValueError('Corrupt source accepted')
    print(json.dumps({'archive_windows_verified': 26, 'semantic_anchors_verified': len(ANCHORS),
                      'original_sources_reauthenticated': 4 if args.sources else 0,
                      'negative_checks_passed': negative_checks,
                      'synthetic_8f_lengths': [3, 7, 11, 15], 'synthetic_8e_length': 15,
                      'live_deployment_or_persistence_verified': False}, sort_keys=True))


if __name__ == '__main__':
    main()
