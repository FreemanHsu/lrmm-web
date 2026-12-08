#!/usr/bin/env python3
"""T798: pinned finite original ordinary-buy generation for exactly 201 and 875.

Read-only local ELF/assembly, two static item tables, two NPC SCTs and archived acquisition
evidence. No network, SQL, credentials, game, cache or provider writes. JSON stdout.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from research_hp_item import RawExt, ROOT_IMAGE, TABLE_HASHES, virtual_read, CLIENT, crypt, TABLE
from build_npc_assets import parse_npc, VERIFIED

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    'server': '5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb',
    'server_asm': 'dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea',
    'acquisition': 'ba11d4fc2f8a2308488d2e37bbf35ca946bc8517995fb1b760ebd9da3e571b15',
}
WINDOWS = (
    ('make_new', 0x8064dd0, 0x8064eb5),
    ('buy_initialize_and_capacity', 0x80c8510, 0x80c8649),
    ('buy_debit_and_stack_count', 0x80c86e4, 0x80c871e),
    ('ordinary_directory_call_and_gold', 0x80c9afe, 0x80c9bef),
    ('pocket_nonstack_and_stack', 0x80a3ff0, 0x80a41c1),
    ('network_record_no_serial', 0x809f6a0, 0x809f799),
)
CONFIG_FIELDS = (
    'idx', 'type', 'price', 'maxCnt', 'require_level', 'require_type',
    'require_value', 'equip_type', 'equip_part0', 'equip_part1', 'equip_part2',
    'block_part0', 'block_part1', 'duration', 'duration_type', 'restrict_type',
    'make_synergy_type', 'make_synergy_level', 'roll_spell_idx',
    'roll_spell_level', 'rarity', 'barter_price',
)
NPC_PINS = {
    33: 'fef794927b62c92f6ea4874f9343d04d2ea5a4257bf3c37c370f582feade10cb',
    57: '3338b07fa7aa7aea9b23f3220feb45b038029c1b82db740150a9db9e1d1529b5',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def investigate():
    paths = {'server': ROOT / 'var/research-sources/ZoneServer',
             'server_asm': ROOT / 'var/research-sources/ZoneServer.asm',
             'acquisition': ROOT / 'docs/evidence/t790-enchant-acquisition.json'}
    sources = {key: path.read_bytes() for key, path in paths.items()}
    for key, value in sources.items():
        require(sha(value) == PINS[key], key + ' hash changed')
    acquisition = json.loads(sources['acquisition'])
    fs = RawExt(ROOT_IMAGE)
    try:
        tables = {name: fs.static_table(name) for name in ('s_item.frm', 's_item.MYD')}
    finally:
        fs.f.close()
    for name, value in tables.items():
        require(sha(value) == TABLE_HASHES[name], name + ' hash changed')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    fields = [value.decode() for value in fields[start:start + 50]]
    selected = []
    proposals = {}
    for item, offset, kind, max_count in ((201, 26262, 1, 0), (875, 111731, 4, 999)):
        rows = [row for row in acquisition['item_rows'] if row['fields']['idx'] == str(item)]
        require(len(rows) == 1, 'Selected archive row missing/duplicated')
        row = rows[0]
        raw = bytes.fromhex(row['hex'])
        require(row['offset'] == offset and tables['s_item.MYD'][offset:offset + len(raw)] == raw,
                'Selected original bytes changed')
        values, cursor = [], 0
        for _ in range(50):
            length = raw[cursor]
            cursor += 1
            values.append(raw[cursor:cursor + length].decode('gb18030'))
            cursor += length
        require(cursor == len(raw) and dict(zip(fields, values)) == row['fields'],
                'Selected original fields changed')
        config = {field: int(row['fields'][field]) for field in CONFIG_FIELDS}
        require((config['type'], config['maxCnt']) == (kind, max_count), 'Type/stack differs')
        require(all(config[key] == 0 for key in ('duration', 'duration_type',
                    'make_synergy_type', 'make_synergy_level', 'roll_spell_idx',
                    'roll_spell_level', 'rarity', 'barter_price')), 'Generation differs')
        selected.append({**row, 'row_sha256': sha(raw)})
        proposals[str(item)] = {
            'profile_id': f'ordinary-{item}-v1', 'item': item, 'type': kind,
            'raw_max_count': max_count, 'max_count': max(1, max_count),
            'generation': 'ordinary-zero-v1',
            'expected_new_fields': dict.fromkeys(('option', 'option_level', 'duration',
                                                  'synergy', 'synergy_level'), 0),
            **{field: config[field] for field in ('duration', 'duration_type', 'restrict_type',
                                                  'make_synergy_type', 'make_synergy_level')},
            'configuration': config, 'source_version': PINS['server'],
            'source_table_sha256': TABLE_HASHES['s_item.MYD'], 'source_item_offset': offset,
            'evidence_sha': PINS['acquisition'],
            'evidence': ['docs/evidence/t790-enchant-acquisition.json',
                         'docs/evidence/t798-enchant-shop-generation.json',
                         'docs/research/t798-enchant-shop-generation.md'],
            'review_status': 'static_generation_reviewed', 'current_server_verified_here': False,
        }
    lines = sources['server_asm'].decode().splitlines()
    windows = []
    for label, lo, hi in WINDOWS:
        excerpt = []
        for line in lines:
            match = re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )', line)
            if match and lo <= int(match[1], 16) < hi:
                excerpt.append(line)
        require(excerpt, 'Empty instruction window')
        raw = virtual_read(sources['server'], lo, hi - lo)
        windows.append(dict(label=label, start=hex(lo), end_exclusive=hex(hi),
                            bytes_sha256=sha(raw), raw_hex=raw.hex(), assembly=excerpt))
    sales = [row for row in acquisition['sale_rows'] if row['item'] in (201, 875)]
    require([(row['npc'], row['item'], row['buy_ratio']) for row in sales] ==
            [(11, 201, 50), (11, 201, 50), (33, 201, 50), (57, 875, 50), (77, 875, 50)],
            'Archived static sale scope changed')
    menus = []
    for npc, pin in NPC_PINS.items():
        relative = f'data/script/N{npc:04d}.sct'
        blob = (CLIENT.parent / relative).read_bytes()
        require(sha(blob) == pin == VERIFIED[npc]['files'][relative], 'NPC SCT changed')
        metadata = parse_npc(blob, npc)
        plain = crypt(blob, 123, TABLE[500]).decode('gb18030')
        menu = plain.splitlines()[-1].split('\t')[0]
        require(metadata['menu_type'] == VERIFIED[npc]['menu_type'] == 2 and menu == '买@卖',
                'Selected NPC menu differs')
        menus.append(dict(path=relative, sha256=pin, metadata=metadata,
                          menu_text=menu, plaintext=plain))
    return {
        'task': 'T798', 'kind': 'static_original_generation_not_live_purchase',
        'source_sha256': PINS,
        'static_table_sha256': {name: sha(value) for name, value in tables.items()},
        'item_rows': selected, 'windows': windows, 'proposed_profiles': proposals,
        'reused_static_sales': sales, 'reused_static_npcs': acquisition['npc_rows'],
        'original_npc_menus': menus,
        'reused_current_configuration': {
            'path': 'docs/evidence/t792-config-root-verification.json',
            'sha256': '70448c7ddb928e975c0aaba66fc5839cce4afa698b6693f476e43de49de31b64',
            'status': 'Parent independently matched 54 numeric fields; no new query by T798'},
        'serial': {'201': 'Original MakeNew calls CSerial::getSerial; absent from record12',
                   '875': 'Original MakeNew zeros both serial dwords; absent from record12'},
        'limits': ['Exactly 201 and 875; 5910 excluded without original static sale evidence',
                   'Fresh 9C alone establishes current row/slot/availability/price/tax',
                   'No live purchase, deployment query, serial persistence or Windows validation',
                   'Purchase does not equip, enchant or bypass the original character mask',
                   'Provider and shared purchase implementation left to root'],
    }


if __name__ == '__main__':
    print(json.dumps(investigate(), ensure_ascii=False, indent=2))
