#!/usr/bin/env python3
"""Pinned, read-only 3704 evidence. No networking, credentials, or game actions.

The raw ext image reader opens only rb and reads four whitelisted static tables.
MYD offsets are deliberately pinned excerpts, NOT a generic MyISAM parser.
"""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

from research_inventory import CLIENT, SERVER, CLIENT_ASM, SERVER_ASM, HASHES, virtual_read
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from protocol import crypt, TABLE

ROOT_IMAGE = Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw')
SCT = CLIENT.parent / 'data/script/item.sct'
TABLE_HASHES = {
    's_item.frm': '33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b',
    's_item.MYD': '73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348',
    's_ItemEffectiveData.frm': 'b589cb91ece3ed815371042e4896f8c9fd97691fbe13e007dc7b7046757310ed',
    's_ItemEffectiveData.MYD': '8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a',
}


class RawExt:
    """Only plain ext partition snapshots; direct + single-indirect blocks."""
    def __init__(self, path):
        self.f = path.open('rb')
        s = self.read(1024, 1024)
        if self.num(s, 56, '<H') != 0xef53:
            raise ValueError('Expected raw ext partition snapshot')
        self.bs = 1024 << self.num(s, 24)
        self.gdt = (1 + self.num(s, 20)) * self.bs
        self.ipg, self.ins = self.num(s, 40), self.num(s, 88, '<H')

    @staticmethod
    def num(b, at, fmt='<I'):
        return struct.unpack_from(fmt, b, at)[0]

    def read(self, at, size):
        self.f.seek(at)
        b = self.f.read(size)
        if len(b) != size:
            raise ValueError('Short image read')
        return b

    def block(self, n):
        return self.read(n * self.bs, self.bs) if n else bytes(self.bs)

    def content(self, n):
        group, pos = divmod(n - 1, self.ipg)
        d = self.read(self.gdt + group * 32, 32)
        inode = self.read(self.num(d, 8) * self.bs + pos * self.ins, self.ins)
        size = self.num(inode, 4)
        if size > 4 * 1024 * 1024:
            raise ValueError('Scoped static file too large')
        blocks = struct.unpack_from('<15I', inode, 40)
        result = bytearray()
        for i in range((size + self.bs - 1) // self.bs):
            if i < 12:
                block = blocks[i]
            elif i - 12 < self.bs // 4:
                block = self.num(self.block(blocks[12]), 4 * (i - 12))
            else:
                raise ValueError('Unsupported double-indirect file')
            result.extend(self.block(block))
        return bytes(result[:size])

    def static_table(self, name):
        if name not in TABLE_HASHES:
            raise ValueError('Not a whitelisted static table')
        parent = 2
        for part in ('var', 'lib', 'mysql', 'S_Data', name):
            b, at = self.content(parent), 0
            while at < len(b):
                child, length, count, _ = struct.unpack_from('<IHBB', b, at)
                if length < 8:
                    raise ValueError('Invalid directory entry')
                if child and b[at + 8:at + 8 + count] == part.encode():
                    parent = child
                    break
                at += length
            else:
                raise FileNotFoundError(part)
        return self.content(parent)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def import_at(b, address):
    pe = struct.unpack_from('<I', b, 0x3c)[0]
    base = struct.unpack_from('<I', b, pe + 24 + 28)[0]
    entry = base + struct.unpack_from('<I', b, pe + 24 + 104)[0]
    while True:
        oft, _, _, name, ft = struct.unpack('<5I', virtual_read(b, entry, 20))
        if not name:
            raise ValueError('Import not found')
        if address >= base + ft and (address - base - ft) % 4 == 0:
            index = (address - base - ft) // 4
            if index < 512:
                thunk, = struct.unpack('<I', virtual_read(b, base + (oft or ft) + index * 4, 4))
                if thunk and not thunk & 0x80000000:
                    dll = virtual_read(b, base + name, 80).split(b'\0')[0].decode()
                    symbol = virtual_read(b, base + thunk + 2, 80).split(b'\0')[0].decode()
                    return dll + '/' + symbol
        entry += 20


def pinned_row(b, at, count):
    start, values = at, []
    for _ in range(count):
        size = b[at]
        at += 1
        values.append(b[at:at + size].decode('gb18030'))
        at += size
    if values[0] != '3704':
        raise ValueError('Pinned row mismatch')
    return values, b[start:at].hex()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root-image', type=Path, default=ROOT_IMAGE)
    ap.add_argument('--excerpts', action='store_true')
    args = ap.parse_args()
    data = {n: p.read_bytes() for n, p in [('client', CLIENT), ('server', SERVER),
                                         ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]}
    for n, expected in HASHES.items():
        if digest(data[n]) != expected:
            raise ValueError(f'{n} baseline differs')
    ext = RawExt(args.root_image)
    tables = {n: ext.static_table(n) for n in TABLE_HASHES}
    ext.f.close()
    for n, b in tables.items():
        if digest(b) != TABLE_HASHES[n]:
            raise ValueError(f'{n} baseline differs; no offset parsing allowed')
    rows = crypt(SCT.read_bytes(), 123, TABLE[500]).decode('gb18030').splitlines()
    if digest(SCT.read_bytes()) != '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323':
        raise ValueError('item.sct baseline differs')
    row = next(l.split('\t') for l in rows if l.startswith('3704\t'))
    if (row[7], row[9], row[26]) != ('999', '2', '0'):
        raise ValueError('SCT behavior fields differ')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    begin = fields.index(b'idx')
    fields = [s.decode() for s in fields[begin:begin + 50]]
    item, item_hex = pinned_row(tables['s_item.MYD'], 202643, 50)
    effective, effective_hex = pinned_row(tables['s_ItemEffectiveData.MYD'], 62417, 6)
    if effective[2:5] != ['1', '10', '65535']:
        raise ValueError('Effective row differs')
    if tables['s_ItemEffectiveData.MYD'].count(b'\x043704') != 1:
        raise ValueError('Expected one pinned 3704 effect excerpt')
    tick_import = import_at(data['client'], 0x51b220)
    if tick_import != 'KERNEL32.dll/GetTickCount':
        raise ValueError('Unexpected clock import')
    server_ranges = [(0x80904f0, 0x809050b), (0x80bea47, 0x80bea9d),
                     (0x809c800, 0x809c829), (0x80bdbd0, 0x80bdbf5)]
    client_ranges = [(0x46cf48, 0x46cf7c), (0x4a2c38, 0x4a2c55)]
    machine = {}
    for kind, ranges in [('server', server_ranges), ('client', client_ranges)]:
        for lo, hi in ranges:
            b = virtual_read(data[kind], lo, hi - lo)
            machine[f'{kind}:{lo:08x}-{hi:08x}'] = {'sha256': digest(b), 'hex': b.hex()}
    result = {'baseline': '688a40cf16e91117f9b97265ca8b126da77191cf',
              'source_sha256': {**HASHES, **TABLE_HASHES, 'item.sct': digest(SCT.read_bytes())},
              'sct_3704': row, 's_item_3704': dict(zip(fields, item)),
              'effective_3704': dict(zip(['item_idx', 'name', 'effective_type',
                                        'effective_sub_type', 'effective_value', 'shuoming'], effective)),
              'row_hex': {'s_item@202643': item_hex, 's_ItemEffectiveData@62417': effective_hex},
              'machine': machine, 'synthetic_request_not_sent': bytes([0x84, 18, 3]).hex(),
              'client_clock_import_0051b220': tick_import,
              'offline_heal_vectors': [[hp, maximum, min(maximum, min(65535, hp + 65535))]
                                       for hp, maximum in [(1, 1000), (1000, 1000),
                                                           (65534, 65535), (65535, 65535)]]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.excerpts:
        ranges = server_ranges + [(0x8081283, 0x80812a9), (0x808155a, 0x80815cc), (0x80bdfe6, 0x80be048),
                                  (0x80bd5f1, 0x80bd630), (0x80bd682, 0x80bd721),
                                  (0x80bda78, 0x80bdaf0), (0x80a72ac, 0x80a7322),
                                  (0x80be619, 0x80be64b), (0x80be9eb, 0x80bea47),
                                  (0x80b2697, 0x80b26a7), (0x80b288c, 0x80b289a),
                                  (0x80b4199, 0x80b41da), (0x809de0e, 0x809de3b)]
        for kind, spans in [('server_asm', ranges), ('client_asm', client_ranges +
                            [(0x4a2bb0, 0x4a2c08), (0x426050, 0x426073)])]:
            for line in data[kind].decode().splitlines():
                m = re.match(r'\s*([0-9a-f]{7,8})[: ]', line)
                if m and any(a <= int(m[1], 16) < z for a, z in spans):
                    print(line)
    print('PASS: pinned static inputs and synthetic arithmetic; no live action or file output.')


if __name__ == '__main__':
    main()
