"""T1802 offline original 3306 row, catalog and existing 1707 code windows."""
from pathlib import Path
import json
import re

from research_ordinary_consumables import (
    CLIENT, HASHES, ROOT_IMAGE, SCT, SCT_HASH, TABLE, TABLE_HASHES,
    RawExt, crypt, digest, matching_rows, virtual_read,
)
from research_item_duration import WINDOWS
from pet_equipment_profiles import GLASSES_ROW_SHA256, profile


ROOT = Path(__file__).resolve().parents[1]
COMMON = ('type', 'require_level', 'require_type', 'require_value', 'equip_type',
          'equip_part0', 'equip_part1', 'equip_part2', 'block_part0', 'block_part1',
          'duration_type', 'restrict_type')
EFFECT_WINDOWS = {
    'LoadSItemData': (0x8081435, 0x80815db),
    'SetEchData': (0x80657e0, 0x8065aa0),
    'GetItemSTS': (0x8064c70, 0x8064cff),
    'Refresh': (0x8099239, 0x809934b),
    'LimitWord': (0x80904f0, 0x809050b),
}


def check_row():
    image = RawExt(ROOT_IMAGE)
    try:
        tables = {name: image.static_table(name) for name in TABLE_HASHES}
    finally:
        image.f.close()
    catalog = SCT.read_bytes()
    if (any(digest(data) != TABLE_HASHES[name] for name, data in tables.items())
            or digest(catalog) != SCT_HASH):
        raise ValueError('Unexpected offline table or catalog')
    fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_item.frm'])
    start = fields.index(b'idx')
    schema = [value.decode() for value in fields[start:start + 50]]
    (offset, values, raw), = matching_rows(tables['s_item.MYD'], 3306, 50)
    fingerprint = digest(bytes.fromhex(raw))
    if (offset, fingerprint) != (194487, GLASSES_ROW_SHA256):
        raise ValueError('Unexpected glasses record')
    row = dict(zip(schema, values, strict=True))
    name = row.pop('name')
    config = {field: int(value) for field, value in row.items()}
    if len(config) != 49 or profile(3306) != dict(config, configuration_profile='t1802-' + fingerprint):
        raise ValueError('Profile differs from original 3306 row')
    lines = crypt(catalog, 123, TABLE[500]).decode('gb18030').splitlines()
    client, = [line.split('\t') for line in lines if line.startswith('3306\t')]
    if (name != client[1] or name != '精确护镜(1阶)' or int(client[7]) != config['maxCnt']
            or list(map(int, client[9:21])) != [config[field] for field in COMMON]
            or client[22:24] != ['宠物道具', '装备时准确提升7'] or '只消耗在线时间' not in client[24]):
        raise ValueError('Glasses catalog disagreement')
    # LoadSItemData gets the active effect from a separate table, not the
    # lookalike ech_* fields in s_item. Verify both and keep their origins.
    effect_fields = re.findall(rb'[A-Za-z_][A-Za-z_0-9]*', tables['s_ItemEffectiveData.frm'])
    keys = [field.decode() for field in effect_fields[-6:]]
    if keys != ['item_idx', 'name', 'effective_type', 'effective_sub_type', 'effective_value', 'shuoming']:
        raise ValueError('Unexpected effect schema')
    (where, values, data), = matching_rows(tables['s_ItemEffectiveData.MYD'], 3306, 6)
    effect = dict(zip(keys, values, strict=True))
    effect = {k: int(v) for k, v in effect.items() if k not in ('name', 'shuoming')}
    if where != 59649 or list(effect.values()) != [3306, 1, 3, 7]:
        raise ValueError('Unexpected glasses effect')
    return dict(name=name, offset=offset, sha256=fingerprint, config=config,
                effect=dict(offset=where, sha256=digest(bytes.fromhex(data)), config=effect))


def check_windows():
    binaries = {'client': CLIENT.read_bytes(),
                'server': (ROOT / 'var/research-sources/ZoneServer').read_bytes()}
    if any(digest(data) != HASHES[name] for name, data in binaries.items()):
        raise ValueError('Unexpected 1707 binary')
    count = 0
    for folder, key, expected in (
            ('t1120-pocket-equipment-source', 'windows', 13),
            ('t1140-unequip-review', 'direct_added_windows', 5)):
        path = ROOT / 'docs/evidence' / folder / 'source-evidence.json'
        windows = json.loads(path.read_text())[key]
        if len(windows) != expected:
            raise ValueError('Missing equipment code windows')
        for window in windows:
            begin, end = int(window['start'], 16), int(window['end_exclusive'], 16)
            original = virtual_read(binaries[window['source']], begin, end - begin)
            if digest(original) != window['sha256']:
                raise ValueError(f'Equipment code changed at {begin:#x}')
            count += 1
    make, = [w for w in WINDOWS if w['label'] == 'make_new']
    original = virtual_read(binaries['server'], make['start'], make['end'] - make['start'])
    if digest(original) != make['sha256']:
        raise ValueError('MakeNew duration logic differs')
    effects = {name: digest(virtual_read(binaries['server'], start, end - start))
               for name, (start, end) in EFFECT_WINDOWS.items()}
    return dict(total=count + 1 + len(effects), effect_sha256=effects)


if __name__ == '__main__':
    print(json.dumps(dict(scope='offline_original_only', item=check_row(),
                          code_windows=check_windows()), ensure_ascii=False, indent=2))
