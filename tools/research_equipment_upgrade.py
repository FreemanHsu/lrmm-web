#!/usr/bin/env python3
"""T790 bounded, hash-pinned static evidence for 875 -> pocket 5910 enchant.

Reads original executable/catalog and four whitelisted static image tables only.
No network, SQL, credentials, live game, configuration or cache writes. JSON stdout.
Run with python3 -B; archive stdout under var/t790-research if desired.
"""
import json
import re
import struct
from pathlib import Path

from research_hp_item import (RawExt, ROOT_IMAGE, TABLE_HASHES, digest, SCT,
                              crypt, TABLE, CLIENT, CLIENT_ASM, HASHES, virtual_read)
from research_ordinary_consumables import matching_rows, SCT_HASH

ROOT = Path(__file__).resolve().parents[1]
ROWS = {875: 111731, 5910: 337383, 201: 26262, 311: 40323, 319: 41315, 3746: 208227}
WINDOWS = {
    'client': [(0x48400f, 0x4840ed), (0x487533, 0x4876ae),
               (0x414d7f, 0x414d8b), (0x403d70, 0x403f34)],
    'server': [(0x80885b6, 0x80885d2), (0x8088aec, 0x8088b03),
               (0x80dd300, 0x80dd3ac), (0x80bc6c0, 0x80bc832),
               (0x80a8680, 0x80a8755), (0x80a8850, 0x80a8910),
               (0x80a8950, 0x80a8ab8), (0x80a8b88, 0x80a8cb2),
               (0x8064330, 0x8064347), (0x80648d0, 0x8064970),
               (0x809f6a0, 0x809f6f1), (0x809f940, 0x809fa80),
               (0x80a7240, 0x80a7331)],
}


def investigate():
    paths = {'client': CLIENT, 'client_asm': CLIENT_ASM,
             'server': ROOT / 'var/research-sources/ZoneServer',
             'server_asm': ROOT / 'var/research-sources/ZoneServer.asm'}
    sources = {name: path.read_bytes() for name, path in paths.items()}
    for name, expected in HASHES.items():
        if digest(sources[name]) != expected:
            raise ValueError(f'{name} source hash changed')
    ext = RawExt(ROOT_IMAGE)
    try:
        tables = {name: ext.static_table(name) for name in TABLE_HASHES}
    finally:
        ext.f.close()
    for name, expected in TABLE_HASHES.items():
        if digest(tables[name]) != expected:
            raise ValueError(f'{name} static table hash changed')
    sct = SCT.read_bytes()
    if digest(sct) != SCT_HASH:
        raise ValueError('Client catalog hash changed')
    catalog = [row.split('\t') for row in crypt(sct, 123, TABLE[500]).decode('gb18030').splitlines()]
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    fields = [field.decode() for field in fields[start:start + 50]]
    rows = []
    for item, expected_at in ROWS.items():
        found = matching_rows(tables['s_item.MYD'], item, 50)
        client = [row for row in catalog if row and row[0] == str(item)]
        if len(found) != 1 or found[0][0] != expected_at or len(client) != 1:
            raise ValueError(f'Pinned row {item} changed')
        at, values, raw = found[0]
        rows.append(dict(item=item, item_offset=at, item_row=dict(zip(fields, values)),
                         item_hex=raw, client_sct=client[0]))
    effects = matching_rows(tables['s_ItemEffectiveData.MYD'], 875, 6)
    if len(effects) != 1 or effects[0][:2] != (36276, ['875', '物品名字', '3', '1', '0', '暂无']):
        raise ValueError('875 effect row changed')
    stone, target = rows[0]['item_row'], rows[1]['item_row']
    if not (stone['type'] == '4' and stone['equip_type'] == '1'
            and int(stone['restrict_type']) & (1 << 6)
            and target['type'] == '1' and target['equip_part0'] == '6'
            and target['duration'] == target['duration_type'] == '0'):
        raise ValueError('Selected mechanism differs')
    server, client = sources['server'], sources['client']
    request_target, = struct.unpack('<I', virtual_read(server, 0x812cdd8 + (0xc3 - 0x3f) * 4, 4))
    material_dispatch, = struct.unpack('<I', virtual_read(server, 0x812dedc + 4, 4))
    reply_index = virtual_read(client, 0x415024 + 0xc4, 1)[0]
    reply_target, = struct.unpack('<I', virtual_read(client, 0x414e3c + reply_index * 4, 4))
    if (request_target, material_dispatch, reply_index, reply_target) != (0x8088aec, 0x80bc817, 100, 0x414d7f):
        raise ValueError('C3/C4 dispatch changed')
    windows = []
    for name, spans in WINDOWS.items():
        lines = sources[name + '_asm'].decode().splitlines()
        for lo, hi in spans:
            excerpt = []
            for line in lines:
                match = re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )', line)
                if match and lo <= int(match.group(1), 16) < hi:
                    excerpt.append(line)
            if not excerpt:
                raise ValueError('Empty bounded excerpt')
            windows.append(dict(source=name, start=hex(lo), end_exclusive=hex(hi),
                                bytes_sha256=digest(virtual_read(sources[name], lo, hi - lo)),
                                assembly=excerpt))
    return dict(task='T790', kind='static_research_not_live_evidence',
                source_sha256={name: digest(data) for name, data in sources.items()},
                static_table_sha256=TABLE_HASHES, client_catalog_sha256=SCT_HASH,
                table_rows=rows, material_effect=dict(offset=effects[0][0],
                    row=effects[0][1], raw_hex=effects[0][2]),
                dispatch=dict(c3=hex(request_target), equip_type_1=hex(material_dispatch),
                              c4_index=reply_index, c4=hex(reply_target)),
                selected=dict(material=875, target=5910, request='c3 00 target_u8 material_u8',
                              result='c4 01 00 target_u8', material_count_delta=-1,
                              target_option=1, target_option_level=1, gold_delta=0,
                              random='restrict bit 6 skips random for this material'),
                windows=windows,
                limits=['Deployment and ownership not checked', 'No actual send or asset mutation',
                        'Normal/refusal/cancel/interruption/relogin/save/Windows evidence pending',
                        '311/319 random enchant and manufacturing excluded from implementation scope'])


if __name__ == '__main__':
    print(json.dumps(investigate(), ensure_ascii=False, indent=2))
