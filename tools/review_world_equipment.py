"""Check finite world-equipment rules against the offline 1707 static files only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from research_core_save import Ext3Snapshot
from research_hp_item import TABLE_HASHES, ROOT_IMAGE, SCT, TABLE, crypt
from research_basic_shop import lp_fields
from research_ordinary_consumables import matching_rows
from equipment_profiles import (WORLD_EVIDENCE_SHA256, WORLD_PROFILE, TIGER_EVIDENCE_SHA256,
                                TIGER_PROFILE, ITEMS, profile, hero_mask)

PINS = {
    's_item.frm': TABLE_HASHES['s_item.frm'],
    's_item.MYD': TABLE_HASHES['s_item.MYD'],
    's_hero.frm': '2c81810fd640807de1083cef12ac4911796b9c85fbe1bbded162fd83e83f8322',
    's_hero.MYD': '4d5c3bfa50a69b4f65369b0f3f29c41fd9ff88dcea405d45083cf6edab7b076b',
    'item.sct': '57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323',
}
COMMON = ('type', 'require_level', 'require_type', 'require_value', 'equip_type',
          'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1',
          'duration_type')
SERVER = ('idx', 'maxCnt', *COMMON, 'duration', 'restrict_type',
          'ech_type6', 'ech_typenum6', 'ech_x6')
# Fixed sets checked independently of which items the gateway exposes.
GROUPS = {0: [base + i for base in (189, 199, 209, 219) for i in range(4)],
          2: list(range(5911, 5948)), 14: list(range(8346, 8368))}
TIGER_IDS = range(6101, 6112)


def fingerprint(rows, masks):
    data = json.dumps([rows, masks], sort_keys=True, separators=(',', ':'))
    return sha256(data.encode()).hexdigest()


def review(tables):
    for name, expected in PINS.items():
        if sha256(tables[name]).hexdigest() != expected:
            raise ValueError(f'Original digest changed: {name}')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    schema = [k.decode() for k in fields[start:start + 50]]
    if len(set(schema)) != 50 or not set(SERVER) <= set(schema):
        raise ValueError('Item schema mismatch')
    hero = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_hero.frm'])[-30:]
    if (hero[0], hero[29]) != (b'type', b'equip_able'):
        raise ValueError('Hero schema mismatch')
    masks = []
    for kind, (offset, size) in enumerate(((8, 87), (104, 84), (196, 87), (292, 87))):
        record = lp_fields(tables['s_hero.MYD'][offset:offset + size], 30)
        if int(record[0]) != kind or int(record[29]) != hero_mask(kind):
            raise ValueError(f'Hero mask mismatch: {kind}')
        masks.append(int(record[29]))
    scope = {i: restrict for restrict, ids in GROUPS.items() for i in ids}
    if set(scope) != {i for i in ITEMS if profile(i)['configuration_profile'] == WORLD_PROFILE}:
        raise ValueError('Reviewed IDs differ from gateway')
    if set(TIGER_IDS) != {i for i in ITEMS if profile(i)['configuration_profile'] == TIGER_PROFILE}:
        raise ValueError('Reviewed tiger IDs differ from gateway')
    scope.update(dict.fromkeys(TIGER_IDS, 2))
    items = {}
    for line in crypt(tables['item.sct'], 123, TABLE[500]).decode('gb18030').splitlines():
        row = line.split('\t')
        if not row[0].isdigit() or int(row[0]) not in scope:
            continue
        item = int(row[0])
        if item in items or len(row) < 21:
            raise ValueError(f'Duplicate or incomplete SCT record: {item}')
        entries = matching_rows(tables['s_item.MYD'], item, 50)
        source, = [dict(zip(schema, fields)) for _, fields, _ in entries if fields[1] == row[1]]
        values = {k: int(source[k]) for k in SERVER}
        if (values['maxCnt'] != int(row[7]) or [values[k] for k in COMMON] != list(map(int, row[9:20]))
                or values['restrict_type'] != scope[item] or int(row[20]) != 2
                or (values['restrict_type'] | int(row[20])) & (1 << 5)):
            raise ValueError(f'Wear fields mismatch: {item}')
        tiger = item in TIGER_IDS
        if tiger and list(map(int, row[5:7])) != [0, 3 if item >= 6108 else 0]:
            raise ValueError(f'Tiger appearance mapping mismatch: {item}')
        if profile(item) != values | {'configuration_profile': TIGER_PROFILE if tiger else WORLD_PROFILE}:
            raise ValueError(f'Gateway profile mismatch: {item}')
        items[item] = values
    if items.keys() != scope.keys():
        raise ValueError('Incomplete client item set')
    digest = fingerprint([items[i] for i in sorted(items) if i not in TIGER_IDS], masks)
    tiger_digest = fingerprint([items[i] for i in TIGER_IDS], masks)
    if digest != WORLD_EVIDENCE_SHA256 or tiger_digest != TIGER_EVIDENCE_SHA256:
        raise ValueError(f'Incorrect profile digest: {digest} / {tiger_digest}')
    return {'static_items': len(items), 'masks': masks, 'sha256': fingerprint([items[i] for i in sorted(items)], masks),
            'world_sha256': digest, 'tiger_sha256': tiger_digest,
            'server_restrict_counts': {k: list(scope.values()).count(k) for k in GROUPS},
            'client_restrict': 2, 'live_verified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-image', type=Path, default=ROOT_IMAGE)
    parser.add_argument('--item-sct', type=Path, default=SCT)
    args = parser.parse_args()
    fs = Ext3Snapshot(args.root_image)
    try:
        tables = {k: fs.file('/var/lib/mysql/S_Data/' + k) for k in PINS if k.startswith('s_')}
    finally:
        fs.handle.close()
    tables['item.sct'] = args.item_sct.read_bytes()
    print(json.dumps(review(tables), indent=2))


if __name__ == '__main__':
    main()
