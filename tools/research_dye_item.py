#!/usr/bin/env python3
"""T783: read-only, hash-pinned 806/807/808 dye mechanism evidence.

No network, SQL execution, credentials, cache mutation or game operations.
Only four whitelisted static tables are read from the old raw image.
Prints JSON to stdout; the caller may archive it under var/t783-research.
"""
import json
import re
import struct
from pathlib import Path

from research_hp_item import (RawExt, ROOT_IMAGE, TABLE_HASHES, digest,
                              SCT, crypt, TABLE, CLIENT, CLIENT_ASM,
                              HASHES, virtual_read)
from research_ordinary_consumables import matching_rows, SCT_HASH

ROOT = Path(__file__).resolve().parents[1]
PINNED = {806: (102555, 32793, 8569),
          807: (102690, 32829, 23017),
          808: (102823, 32865, 22176)}
WINDOWS = {
    'client': [
        (0x425e16, 0x425e5c), (0x426050, 0x426073),
        (0x48400f, 0x48402a), (0x4840ed, 0x4841ab),
        (0x476e1c, 0x476eda), (0x46ce80, 0x46cfc8),
        (0x414d67, 0x414d73), (0x403d40, 0x403d6b),
        (0x4514a0, 0x4514b4), (0x461649, 0x46166c),
    ],
    'server': [
        (0x80e0410, 0x80e04c0), (0x80bd5d0, 0x80bd721),
        (0x80bd77f, 0x80bd7ad), (0x80bd8b6, 0x80bd913),
        (0x80bdfe6, 0x80be055), (0x80be606, 0x80be64b),
        (0x80be8b1, 0x80beaaf), (0x80be691, 0x80be6ac),
        (0x809c350, 0x809c3e4), (0x80bda78, 0x80bdaf0),
        (0x80bdbc8, 0x80bdbf5), (0x80a7240, 0x80a7331),
        (0x809f940, 0x809fa80),
        (0x80b4163, 0x80b416e), (0x805653b, 0x8056546),
        (0x8056c90, 0x8056c9b), (0x8063741, 0x806376e),
        (0x806a1f0, 0x806a330),
    ],
}


def investigate():
    paths = {'client': CLIENT, 'client_asm': CLIENT_ASM,
             'server': ROOT / 'var/research-sources/ZoneServer',
             'server_asm': ROOT / 'var/research-sources/ZoneServer.asm'}
    sources = {name: path.read_bytes() for name, path in paths.items()}
    for name, expected in HASHES.items():
        if digest(sources[name]) != expected:
            raise ValueError(f'{name} source hash differs')
    ext = RawExt(ROOT_IMAGE)
    try:
        tables = {name: ext.static_table(name) for name in TABLE_HASHES}
    finally:
        ext.f.close()
    if any(digest(tables[name]) != expected for name, expected in TABLE_HASHES.items()):
        raise ValueError('Static table hash differs')
    sct = SCT.read_bytes()
    if digest(sct) != SCT_HASH:
        raise ValueError('Client SCT hash differs')
    catalog = [row.split('\t') for row in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines()]
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    fields = [field.decode() for field in fields[start:start + 50]]
    rows = []
    for item, (item_offset, effect_offset, color) in PINNED.items():
        items = matching_rows(tables['s_item.MYD'], item, 50)
        effects = matching_rows(tables['s_ItemEffectiveData.MYD'], item, 6)
        if len(items) != 1 or len(effects) != 1:
            raise ValueError('Expected exactly one pinned item and effect')
        at, values, raw = items[0]
        eat, effect, eraw = effects[0]
        row = dict(zip(fields, values))
        client = [value for value in catalog if value and value[0] == str(item)]
        if len(client) != 1 or (at, eat, effect[2:5]) != (item_offset, effect_offset, ['5', '200', str(color)]):
            raise ValueError('Pinned dye effect differs')
        expected = {'type': '2', 'maxCnt': '0', 'require_level': '0',
                    'require_type': '0', 'require_value': '0', 'equip_type': '0',
                    'duration_type': '0', 'restrict_type': '0',
                    'make_synergy_type': '0', 'make_synergy_level': '0'}
        if any(row[key] != value for key, value in expected.items()):
            raise ValueError('Ordinary dye configuration differs')
        if tuple(client[0][index] for index in (7, 8, 9, 26)) != ('0', '0', '2', '0'):
            raise ValueError('Original client target/type/delay differs')
        rows.append({'item': item, 'sct': client[0], 'item_offset': at,
                     'item_row': row, 'item_hex': raw, 'effect_offset': eat,
                     'effect_row': effect, 'effect_hex': eraw,
                     'synthetic_not_observed_response': (b'\xfc\x00' + struct.pack('<H', color)).hex()})
    index = virtual_read(sources['client'], 0x415024 + 0xfc, 1)[0]
    target, = struct.unpack('<I', virtual_read(sources['client'], 0x414e3c + 4 * index, 4))
    if (index, target) != (0x77, 0x414d67):
        raise ValueError('FC dispatch differs')
    windows = []
    for name, spans in WINDOWS.items():
        lines = sources[name + '_asm'].decode().splitlines()
        for lo, hi in spans:
            raw = virtual_read(sources[name], lo, hi - lo)
            excerpt = []
            for line in lines:
                match = re.match(r'\s*([0-9a-f]{7,8})[: ]', line)
                if match and lo <= int(match[1], 16) < hi:
                    excerpt.append(line)
            if not excerpt:
                raise ValueError('Empty original assembly excerpt')
            windows.append({'source': name, 'lo': hex(lo), 'hi_exclusive': hex(hi),
                            'sha256': digest(raw), 'hex': raw.hex(), 'assembly': excerpt})
    query = virtual_read(sources['server'], 0x812a830, 1000).split(b'\0')[0].decode()
    if 'avatar_head=%d, avatar_body=%d,avatar_foot=%d' not in query:
        raise ValueError('Static save template differs')
    return {'task': 'T783', 'baseline': 'd6692d8', 'offline_only': True,
            'live_operations': 0, 'current_configuration_verified_here': False,
            'source_paths': {k: str(v) for k, v in paths.items()},
            'source_sha256': {**HASHES, **TABLE_HASHES, 'item.sct': SCT_HASH},
            'rows': rows, 'fc_dispatch': {'index': index, 'target': hex(target)},
            'windows': windows, 'static_save_template_va': '0x812a830',
            'static_save_template': query}


if __name__ == '__main__':
    print(json.dumps(investigate(), ensure_ascii=False, indent=2))
