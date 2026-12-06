#!/usr/bin/env python3
"""T116 fixed-anchor static checker. No discovery, writes, network or game IO.

Default verifies archived anchor presence only. --sources reads exactly the
four T103 whitelist sources and verifies SHA, mapped bytes and BC dispatch.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from research_inventory import HASHES, virtual_read

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    'client': Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe'),
    'server': Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer'),
    'client_asm': Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt'),
    'server_asm': Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm'),
}
ANCHORS = {
    'client': [
        (0x413ff5, '8b4424148bcd894604e8fdd6'),
        (0x414018, '0fb674241069f6f801000057'),
        (0x4140c5, '8b4424148bcd894604e82dd6'),
        (0x4140ed, '69c9f80100005681c1c07389'),
        (0x413e17, '8d86600100002bceba0e0000'),
        (0x413ee1, '8a8f9e010000888e9e010000'),
        (0x413f11, '8d97a80100008b0a8d86a801'),
        (0x41d447, '8a44247489955c0100008885'),
        (0x41d45b, '8dbd60010000b9070000008d'),
        (0x41d4cb, '888525010000898da0010000'),
        (0x41d5b3, '8a4424753c038885f0010000'),
        (0x41d5e0, '8b57026a00c6460400c60600'),
        (0x4031ab, '6a1c8d8e6001000051eb553c'),
        (0x40320b, '8bcfe84ee504008bcfe8a7e4'),
    ],
    'server': [
        (0x80952c0, '0fb6464c8d565e88433d8b46'),
        (0x80952f4, '0fb786aa0000006689434c0f'),
        (0x809530a, '0fb686a800000088435a0fb6'),
        (0x809566a, '89536089435c0fb686300300'),
        (0x8095670, '0fb686300300008843640fb6'),
        (0x809568d, '8d862c0400008b50048b4020'),
        (0x80956a9, '8d86540400008b50048b4020'),
        (0x80956c5, '8d867c0400008b50048b4020'),
        (0x8092be7, '0fb786ae000000668945ea0f'),
        (0x8092c49, '0fb68634030000c7042480e9'),
        (0x80b3f29, '80bb300400000074ce8b8350'),
        (0x80abccd, '8b8360160000c70424c00925'),
    ],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_sources(data):
    for name, expected in HASHES.items():
        require(hashlib.sha256(data[name]).hexdigest() == expected, name + ' SHA mismatch')
    for name, anchors in ANCHORS.items():
        for address, code in anchors:
            require(virtual_read(data[name], address, 12).hex() == code,
                    f'{name} machine bytes mismatch at {address:#x}')
    client = data['client']
    index = virtual_read(client, 0x415024 + 0xbc, 1)[0]
    branch, = struct.unpack('<I', virtual_read(client, 0x414e3c + 4 * index, 4))
    code = virtual_read(client, branch, 10)
    require(code[0] == 0x68 and code[5] == 0xe8, 'BC dispatch shape mismatch')
    target = branch + 10 + struct.unpack('<i', code[6:])[0]
    require(target == 0x403180, 'BC dispatch target mismatch')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources', action='store_true', help='Read exactly four fixed whitelist paths')
    args = parser.parse_args()
    report = (ROOT / 'docs/research/pet-conversion-fields.md').read_text()
    for anchors in ANCHORS.values():
        for address, code in anchors:
            require(f'{address:#010x}' in report and code in report, 'Missing archived anchor')
    print('26 archived anchors present; not independent source authentication')
    if args.sources:
        data = {name: path.read_bytes() for name, path in SOURCES.items()}
        verify_sources(data)
        print('Four source SHAs, 26 mapped machine-byte anchors and BC dispatch: PASS')
        corrupted = dict(data)
        corrupted['client'] = data['client'] + b'\0'
        try:
            verify_sources(corrupted)
        except ValueError as exc:
            require(str(exc) == 'client SHA mismatch', 'Unexpected negative-check failure')
        else:
            raise ValueError('Corrupted source accepted')
        print('In-memory source corruption rejected: PASS (no file modified)')
    else:
        print('ARCHIVE ONLY: original sources NOT reverified')
    print('No lifecycle implementation, synthetic record or live acceptance claim')


if __name__ == '__main__':
    main()
