#!/usr/bin/env python3
"""Read-only inventory protocol evidence; stdlib only, no game/network/config IO."""
import argparse
import hashlib
import re
import struct
from pathlib import Path

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe')
SERVER = Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer')
CLIENT_ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
SERVER_ASM = Path('/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm')
HASHES = {
    'client': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
    'server': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    'client_asm': 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e',
    'server_asm': 'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea',
}


def virtual_read(data, address, size):
    if data[:4] == b'\x7fELF':
        if data[4:6] != b'\x01\x01':
            raise ValueError('Expected ELF32 little endian')
        offset = struct.unpack_from('<I', data, 28)[0]
        stride, count = struct.unpack_from('<HH', data, 42)
        for i in range(count):
            kind, raw, va, _, length, *_ = struct.unpack_from('<8I', data, offset + i * stride)
            if kind == 1 and va <= address and address + size <= va + length:
                return data[raw + address - va:raw + address - va + size]
    elif data[:2] == b'MZ':
        pe = struct.unpack_from('<I', data, 0x3c)[0]
        if data[pe:pe + 4] != b'PE\0\0':
            raise ValueError('Expected PE signature')
        count = struct.unpack_from('<H', data, pe + 6)[0]
        optional_size = struct.unpack_from('<H', data, pe + 20)[0]
        base = struct.unpack_from('<I', data, pe + 24 + 28)[0]
        for i in range(count):
            section = pe + 24 + optional_size + 40 * i
            _, rva, length, raw = struct.unpack_from('<4I', data, section + 8)
            va = base + rva
            if va <= address and address + size <= va + length:
                return data[raw + address - va:raw + address - va + size]
    raise ValueError(f'Unmapped address {address:#x}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, path in [('client', CLIENT), ('server', SERVER), ('client-asm', CLIENT_ASM), ('server-asm', SERVER_ASM)]:
        parser.add_argument('--' + name, type=Path, default=path)
    parser.add_argument('--excerpts', action='store_true', help='Print selected static evidence only')
    args = parser.parse_args()
    data = {}
    for name, expected in HASHES.items():
        path = getattr(args, name)
        data[name] = path.read_bytes()
        digest = hashlib.sha256(data[name]).hexdigest()
        print(f'{name}: {digest} {path}')
        if digest != expected:
            raise ValueError(f'{name} differs from researched baseline; review before use')
    for opcode, target in [(0x83, 0x0808889d), (0x84, 0x080888b4)]:
        address = 0x0812cdd8 + 4 * (opcode - 0x3f)
        actual, = struct.unpack('<I', virtual_read(data['server'], address, 4))
        if actual != target:
            raise ValueError('Server opcode dispatch differs')
        print(f'Server dispatch {opcode:#04x} -> {actual:#010x}')
    for address, expected in [(0x0048bb9b, '6883000000'), (0x0046cf48, '6884000000')]:
        if virtual_read(data['client'], address, 5).hex() != expected:
            raise ValueError('Client opcode instruction differs')
        print(f'Client instruction {address:#010x}: {expected}')
    body = struct.pack('<BBBBH', 0x83, 0, 5, 79, 1)
    if body.hex() != '8300054f0100':
        raise ValueError('Synthetic vector mismatch')
    print(f'Synthetic full-stack move body: {body.hex()} (not sent)')
    if args.excerpts:
        client_ranges = [(0x48b9a1, 0x48b9d8), (0x48bb8f, 0x48bc03),
                         (0x4910d4, 0x4910ee), (0x4515c0, 0x4515f2),
                         (0x403500, 0x40360f), (0x46cf3f, 0x46cf9d)]
        for line in data['client_asm'].decode().splitlines():
            if re.match(r'^[0-9a-f]{8} ', line):
                address = int(line[:8], 16)
                if any(lo <= address < hi for lo, hi in client_ranges):
                    print(line)
        wanted = ('ZC_Request_Move_Pocket_Object(', 'XHERO::MoveMyPocketItem(',
                  'XHERO::SendRefreshPocketItem(', 'HZC_Request_Use_Pocket_Item(')
        for section in re.split(r'(?m)(?=^[0-9a-f]+ <)', data['server_asm'].decode()):
            if any(name in section.split('\n', 1)[0] for name in wanted):
                print(section)
    print('Static evidence checks passed; no live game operation performed.')


if __name__ == '__main__':
    main()
