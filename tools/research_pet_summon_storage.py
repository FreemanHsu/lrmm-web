#!/usr/bin/env python3
"""T103 offline evidence checker. No network, config, credentials, writes or game.

Default: archived anchors + synthetic wire boundaries only. Supply all four
explicit original-source paths for SHA, mapped machine bytes and dispatch checks.
This is not an implementation of the pet lifecycle or a live acceptance test.
"""
import argparse
import hashlib
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from research_inventory import HASHES, virtual_read

ROOT = Path(__file__).resolve().parents[1]
ANCHORS = {
    'client': [(0x46d043, '688d0000008d4c2404c78424'),
               (0x46d123, '688c0000008d4c2404c78424'),
               (0x48b5b4, '68830000008d8c24f0000000'),
               (0x48b5d0, '6a018d8c24f0000000e8e25f'),
               (0x403b1a, '3c0388042473220fb6c869c9'),
               (0x483b71, '33c9b8f46d89008038007412'),
               (0x48b172, '8d8374ffffff8bd069d2f801')],
    'server': [(0x80e019a, '80fa1377043c0276300fb7c7'),
               (0x80e0216, '3c0276290fb7c3c744240c07'),
               (0x80b3cc7, '807808008945d4751280beb8'),
               (0x80b3ea0, 'c74424048f000000c70424c0'),
               (0x80b3fc1, 'e8fa0703006945e854050000'),
               (0x80b400c, 'e82f260200893424e8c7ddff'),
               (0x80b404b, 'c744240490000000c70424c0'),
               (0x80abb41, '837d90140f841f0200000fb6'),
               (0x80abc21, 'c7442408ac0400008d1c168d'),
               (0x80a1da6, 'c744240453000000c70424c0'),
               (0x80abc86, 'c74424048e000000c70424c0'),
               (0x80abd53, 'e8688a03008b4d908b450889'),
               (0x80abd65, 'e83617ffff81c48c0000005b'),
               (0x80d0350, '0fb7431039f8740f8b550c89'),
               (0x8056829, '8b46048b56088943040fb746'),
               (0x80dc617, 'e824d3fcffeb87669055b901'),
               (0x80a9b96, 'e80539ffff8b853cfbffff8b'),
               (0x80a9bab, 'e8f038ffffe9bbfdffff8b4d')],
}


def require(value, message):
    if not value:
        raise ValueError(message)


def validate_request(body):
    """Synthetic vector validator only; never sends or imports a game client."""
    if not body:
        raise ValueError('empty')
    if body[0] == 0x8c:
        require(len(body) == 2 and body[1] < 3, 'recall shape/range')
    elif body[0] == 0x8d:
        require(len(body) == 3 and body[1] < 20 and body[2] < 3, 'summon shape/range')
    elif body[0] == 0x83:
        require(len(body) == 4 and body[1] == 1 and max(body[2:]) < 20, 'pocket shape/range')
    else:
        raise ValueError('out of scope')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in HASHES:
        p.add_argument('--' + name.replace('_', '-'), type=Path)
    args = p.parse_args()
    given = [getattr(args, name) is not None for name in HASHES]
    require(not any(given) or all(given), 'Supply all four source paths, or none')
    report = (ROOT / 'docs/research/pet-summon-storage.md').read_text()
    for group in ANCHORS.values():
        for address, code in group:
            require(f'{address:#010x}' in report and code in report, 'Missing archived anchor')
    print('25 archived anchor entries present (not independent authentication)')
    if all(given):
        data = {}
        for name, digest in HASHES.items():
            data[name] = getattr(args, name).read_bytes()
            require(hashlib.sha256(data[name]).hexdigest() == digest, name + ' SHA mismatch')
        for name, group in ANCHORS.items():
            for address, code in group:
                require(virtual_read(data[name], address, len(bytes.fromhex(code))).hex() == code,
                        f'{name} byte mismatch {address:#x}')
        for op, target in [(0x83, 0x808889d), (0x8c, 0x80888f9), (0x8d, 0x8088910)]:
            actual, = struct.unpack('<I', virtual_read(data['server'], 0x812cdd8 + 4*(op-0x3f), 4))
            require(actual == target, 'Server dispatch mismatch')
        for op, target in [(0x53, 0x403b10), (0x67, 0x402ef0), (0x8e, 0x414080),
                           (0x8f, 0x413fb0), (0x90, 0x403a40), (0x91, 0x403ae0)]:
            idx = virtual_read(data['client'], 0x415024 + op, 1)[0]
            branch, = struct.unpack('<I', virtual_read(data['client'], 0x414e3c + idx*4, 4))
            code = virtual_read(data['client'], branch, 10)
            require(code[0] == 0x68 and code[5] == 0xe8, 'Unexpected client branch')
            require(branch + 10 + struct.unpack('<i', code[6:])[0] == target, 'Client dispatch mismatch')
        print('Four original-source SHAs, 25 machine-byte anchors, 9 dispatches: PASS')
    else:
        print('ARCHIVE ONLY: original sources NOT reverified')
    valid = [bytes([0x8c, a]) for a in range(3)]
    valid += [bytes([0x8d, s, a]) for s in range(20) for a in range(3)]
    valid += [bytes([0x83, 1, s, t]) for s in range(20) for t in range(20)]
    for body in valid:
        validate_request(body)
        for bad in (body[:-1], body + b'\0'):
            try:
                validate_request(bad)
            except ValueError:
                pass
            else:
                raise ValueError('Accepted wrong length')
    for bad in [b'', bytes.fromhex('8c03'), bytes.fromhex('8d1400'), bytes.fromhex('8d0003'),
                bytes.fromhex('83001400'), bytes.fromhex('83010014'), bytes.fromhex('9300')]:
        try:
            validate_request(bad)
        except ValueError:
            pass
        else:
            raise ValueError('Accepted invalid range/type')
    require(struct.pack('<BBB3I', 0x8e, 2, 19, 0, 1, 0xffffffff).hex() ==
            '8e02130000000001000000ffffffff', 'Recall response endian mismatch')
    print('463 synthetic requests, 926 malformed lengths, 7 invalid requests, response endian: PASS')
    print('No game requests sent; no lifecycle, save or live acceptance claim')


if __name__ == '__main__':
    main()
