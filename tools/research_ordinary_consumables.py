#!/usr/bin/env python3
"""T683 read-only pinned ordinary HP/MP family evidence, no network or credentials.

MYD excerpts use T011 one-byte string fields, not an arbitrary MyISAM decoder.
The exhaustive scope is the 517 type-2 rows in this exact client catalog.
"""
import argparse
import json
import re
from pathlib import Path
from research_hp_item import (RawExt, ROOT_IMAGE, SCT, TABLE_HASHES, digest,
                              crypt, TABLE, CLIENT, SERVER, CLIENT_ASM,
                              SERVER_ASM, HASHES, virtual_read)

SCT_HASH = '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323'
PINNED = {
    3704: (202643, 62417, 10, 65535, 262),
    3705: (202779, 62453, 11, 65535, 262),
    8101: (418791, 182964, 10, 350, 262),
    8127: (422170, 183412, 10, 600, 1),
    8143: (424115, 183669, 10, 1000, 0),
    8144: (424243, 183705, 11, 1000, 0),
    8205: (431754, 188604, 10, 600, 1),
    8344: (450702, 200373, 10, 50000, 14),
    8345: (450835, 200409, 11, 50000, 14),
    9391: (596639, 260525, 10, 5000, 10),
}
CONFIG_FIELDS = ('idx', 'type', 'maxCnt', 'require_level', 'require_type',
                 'require_value', 'equip_type', 'duration_type', 'restrict_type')


def excerpt(blob, at, count):
    start, values = at, []
    for _ in range(count):
        length = blob[at]
        at += 1
        if at + length > len(blob):
            raise ValueError('Truncated pinned row')
        values.append(blob[at:at + length].decode('gb18030'))
        at += length
    return values, blob[start:at].hex()


def matching_rows(blob, item, count):
    key = str(item).encode()
    marker = bytes([len(key)]) + key
    found = []
    for match in re.finditer(re.escape(marker), blob):
        try:
            row, raw = excerpt(blob, match.start(), count)
        except (IndexError, UnicodeError, ValueError):
            continue
        if row[0] == str(item):
            found.append((match.start(), row, raw))
    return found


def investigate(root_image=ROOT_IMAGE):
    inputs = {name: path.read_bytes() for name, path in (
        ('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM),
        ('server_asm', SERVER_ASM))}
    for name, expected in HASHES.items():
        if digest(inputs[name]) != expected:
            raise ValueError(f'{name} baseline changed')
    ext = RawExt(root_image)
    try:
        tables = {name: ext.static_table(name) for name in TABLE_HASHES}
    finally:
        ext.f.close()
    if any(digest(tables[name]) != expected for name, expected in TABLE_HASHES.items()):
        raise ValueError('Static table baseline changed')
    sct = SCT.read_bytes()
    if digest(sct) != SCT_HASH:
        raise ValueError('Client item catalog baseline changed')
    catalog = [line.split('\t') for line in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines() if line]
    catalog = [row for row in catalog if len(row) > 26 and row[9] == '2']
    if len(catalog) != 517 or len({row[0] for row in catalog}) != 517:
        raise ValueError('Unexpected client type-2 catalog')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    fields = [field.decode() for field in fields[start:start + 50]]
    accepted, excluded = [], []
    for client in catalog:
        item = int(client[0])
        items = matching_rows(tables['s_item.MYD'], item, 50)
        effects = matching_rows(tables['s_ItemEffectiveData.MYD'], item, 6)
        reason = None
        if len(items) != 1 or len(effects) != 1:
            reason = 'not_exactly_one_item_and_one_effect_excerpt'
        else:
            offset, values, raw = items[0]
            effect_offset, effect, effect_raw = effects[0]
            row = dict(zip(fields, values))
            try:
                config = {key: int(row[key]) for key in CONFIG_FIELDS}
                effect_values = [int(value) for value in effect[2:5]]
            except (ValueError, KeyError):
                reason = 'non_numeric_configuration'
            else:
                if effect_values[0] != 1 or effect_values[1] not in (10, 11) or not 1 <= effect_values[2] <= 65535:
                    reason = 'not_single_positive_hp_or_mp_effect'
                elif any(config[key] != value for key, value in {
                    'type': 2, 'maxCnt': 999, 'require_level': 0, 'require_type': 0,
                    'require_value': 0, 'equip_type': 0, 'duration_type': 0}.items()):
                    reason = 'different_requirements_or_lifetime'
                elif config['restrict_type'] & ((1 << 4) | (1 << 7)):
                    reason = 'death_or_guild_restriction'
                elif client[26] != '0':
                    reason = 'nonzero_original_client_delay'
                else:
                    actual = (offset, effect_offset, *effect_values[1:], config['restrict_type'])
                    if PINNED.get(item) != actual:
                        raise ValueError(f'Family differs at {item}: {actual}')
                    accepted.append({
                        'item': item, 'client_name': client[1], 'server_name': row['name'],
                        'configuration': config, 'effect': effect_values, 'client_delay_ms': 0,
                        'item_offset': offset, 'effect_offset': effect_offset,
                        'item_row_hex': raw, 'effect_row_hex': effect_raw,
                        'current_server_verified_here': False,
                    })
        if reason:
            excluded.append({'item': item, 'reason': reason})
    if {row['item'] for row in accepted} != set(PINNED):
        raise ValueError('Incomplete pinned family')
    spans = [(0x80bd6a3, 0x80bd721), (0x80bd77f, 0x80bd79f),
             (0x80bdfe6, 0x80be055), (0x80be619, 0x80be64b),
             (0x80be8cc, 0x80be92f), (0x80be9eb, 0x80beaa0),
             (0x809c720, 0x809c829), (0x80904f0, 0x809050b),
             (0x80bda78, 0x80bdaf0), (0x80bdbd0, 0x80bdbf5)]
    machine = {}
    for lo, hi in spans:
        raw = virtual_read(inputs['server'], lo, hi - lo)
        machine[f'{lo:08x}-{hi:08x}'] = {'sha256': digest(raw), 'hex': raw.hex()}
    asm_lines = []
    for line in inputs['server_asm'].decode().splitlines():
        match = re.match(r'\s*([0-9a-f]{7,8}):', line)
        if match and any(lo <= int(match[1], 16) < hi for lo, hi in spans):
            asm_lines.append(line)
    return {'scope': 'hash-pinned client type2 catalog, zero-delay ordinary single HP/MP effect',
            'read_only': True, 'synthetic_only': True, 'live_operations': 0,
            'source_sha256': {**HASHES, **TABLE_HASHES, 'item.sct': SCT_HASH},
            'scanned_type2': len(catalog), 'accepted': accepted, 'excluded': excluded,
            'server_machine': machine, 'server_assembly': asm_lines,
            'synthetic_arithmetic': [dict(before=a, maximum=m, amount=n, after=min(m, 65535, a+n))
                                     for a, m, n in [(0, 100, 1000), (100, 100, 65535),
                                                     (1, 65535, 50000), (65000, 65535, 1000)]]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path, default=ROOT_IMAGE)
    args = parser.parse_args()
    print(json.dumps(investigate(args.root_image), ensure_ascii=False, indent=2))
