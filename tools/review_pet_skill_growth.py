"""Recheck 1707 pet growth against local, pinned originals. No SQL execution or sockets."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/evidence/t894-pet-skill-source'
ART = ROOT / 'docs/evidence/t920-pet15-21-presentation/source.json'
WEAKEN = ROOT / 'docs/evidence/t904-pet20-presentation/source.json'
# Each selected skill has exactly one reviewed species for this extension.
SCOPE = {15: (327, 7, 38, 636, 44), 20: (208, 1, 16, 856, 44), 21: (341, 6, 38, 900, 48)}
SQL = """SELECT d.skill_index,d.level,d.consumedMp,d.maxTargetDistance,d.targetRange,d.requireSP,d.continuityTime,d.coolTime,
p.skillIndex,HEX(p.name),p.targetClass,p.pkTargetClass,p.targetRangeClass,p.positiveEffect,p.effectIndex,p.effectingStat,
p.maxLevel,p.upgradeType,p.rquireUpdateType,p.learningGold,p.learningSP,m.type,m.race
FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index
JOIN S_Data.s_monster m ON m.type=CASE d.skill_index WHEN 15 THEN 327 WHEN 20 THEN 208 WHEN 21 THEN 341 END
WHERE (d.skill_index IN (15,21) AND d.level IN (3,4)) OR (d.skill_index=20 AND d.level IN (2,3,4))
ORDER BY d.skill_index,d.level LIMIT 8;"""


def require(valid, label):
    if not valid:
        raise ValueError(f'Pet skill source mismatch: {label}')


def pinned(raw, digest, name):
    require(sha256(raw).hexdigest() == digest, name)
    return raw


def original_rows():
    # Reuse T894's finite MyISAM decoder and exact static image readers.
    prior = runpy.run_path(str(SOURCE / 'probe.py'))
    from pet_target_skill import profile, caster_variant
    ref = json.loads(pinned((SOURCE / 'source.json').read_bytes(),
        'c80cc38ed69d8b62031d7cda5e46c896db74452a06b008c0da3b69a4b19a9f3f', 'T894'))
    art = json.loads(pinned(ART.read_bytes(),
        'c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b', 'T920'))
    weaken = json.loads(pinned(WEAKEN.read_bytes(),
        '9756fcf5133471ae1931da9bd3bb22da44902daf1bafb2a08081c6eee065f48f', 'T904'))
    for name in ('server', 'client'):
        pinned(prior[name.upper()].read_bytes(), ref['sources'][name]['sha256'], name)
    for pack in (art, weaken):
        for name, digest in pack['source_sha256'].items():
            pinned((prior['CLIENT'].parent / name).read_bytes(), digest, name)
    tables = prior['static_files'](prior['ROOT_IMAGE'])
    image = prior['RawExt'](prior['ROOT_IMAGE'])
    try:
        tables['s_monster.MYD'] = prior['static_member'](image, 's_monster.MYD')
    finally:
        image.f.close()
    for name, raw in tables.items():
        pinned(raw, ref['table_sha256'][name], name)

    def script(name, digest):
        raw = (prior['CLIENT'].parent / 'data/script' / (name + '.sct')).read_bytes()
        return prior['crypt'](pinned(raw, digest, name), 123, prior['TABLE'][500]).decode('gb18030').splitlines()

    def fields(name, key):
        lines = script(name, ref['scripts'][name]['sha256'])
        row, = [s.split('\t') for s in lines if s.startswith(f'{key}\t')]
        return row

    for base, grown, digest in (
        ('spl012', 'spl013', '65220b50cbba2adbc42c301e9b1ec08d737c2d1bd29cf659f28a85cf13977bc8'),
        ('spl072', 'spl073', '15c4b5450c2daa49e1efb20dabf7b6f04c232b0ae29c953a5c5a6bf212dfb1b5'),
    ):
        slots = [list(map(int, row.split())) for row in script(grown, digest)[1:13]]
        require(slots == list(map(list, zip(*art['scripts'][base]['slots']))), grown)
    # The rank 2 weaken pack is not interchangeable with ranks 3 and 4.
    for name, digest in (
        ('spl062', '69953f5ca814d14c5f5db10017299ec516cb4292c7617226d6a34ebe66735936'),
        ('spl063', 'd3f877bc66309abdb24977a06adabb14936e50f21fabd484c0b472198f97d2f1'),
    ):
        first_slot = [int(row.split()[0]) for row in script(name, digest)[1:13]]
        require(first_slot == [1, 1, 2, 0, 1, 0, 2, 0, 1, 0, 94, 100], name)
    prefixes = {row['resource']: row for row in ref['monster_prefixes']}
    data = list(struct.iter_unpack('<6BHII', tables['s_SkillData.MYD']))
    result = []
    for skill, (resource, race, first, offset, size) in SCOPE.items():
        prefix = prefixes[resource]
        raw = bytes.fromhex(prefix['hex'])
        require(tables['s_monster.MYD'][prefix['offset']:][:len(raw)] == raw
                and int(prefix['values'][2]) == race == int(fields('monster', resource)[4]), resource)
        require((19, 20, 14, 17, 16, 18, 21, 15)[race] == skill, skill)
        prop = prior['property_row'](tables['s_SkillProperty.MYD'][offset:offset + size])
        info = fields('skillinfo', skill)
        require(prop['skillIndex'] == skill and prop['name'] == info[1]
                and prop['maxLevel'] == int(info[2]) == 7 and prop['targetClass'] == 't0000001'
                and prop['pkTargetClass'] == 't0001111' and not prop['positiveEffect']
                and not prop['targetRangeClass'], skill)
        start = {15: 10, 20: 60, 21: 70}[skill]
        require(list(map(int, info[3:10])) == list(range(start, start + 7)), skill)
        for rank in range(first // 15 + 1, 5):
            row, = [r for r in data if r[1:3] == (skill, rank)]
            require(row[0] == 255 and row[4:6] == (8, 0), (skill, rank))
            values = [prop[k] for k, _ in prior['FIELDS']]
            values[1] = values[1].encode().hex().upper()
            result.append([*row[1:], *values, resource, race])
        for level in range(1, 201):
            caster = dict(slot=0, generation=1, resource=resource, level=level)
            actual = profile(caster)
            if not first <= level <= 59:
                require(actual is None, (resource, level))
                continue
            rank = min(((level * 0x8889) >> 19) + 1, prop['maxLevel'])
            row, = [r for r in data if r[1:3] == (skill, rank)]
            require(actual and caster_variant(caster) == 0 and actual['target'] == 'monster'
                    and actual['pet_level'] == level
                    and tuple(actual[k] for k in ('skill', 'level', 'mp_cost', 'max_distance', 'cooldown_ms'))
                    == (*row[1:5], row[8]), (resource, level))
    return result


def check_tsv(tsv, rows):
    expected = [[str(v) for v in row] for row in rows]
    require([s.split('\t') for s in tsv.splitlines()] == expected, 'ordered deployment rows')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--sql', action='store_true', help='Print a read-only comparison query, never execute it')
    mode.add_argument('--check-tsv', type=Path, help='Compare an existing tab-separated result without headers')
    args = parser.parse_args()
    if args.sql:
        print(' '.join(SQL.splitlines()))
    else:
        rows = original_rows()
        if args.check_tsv:
            check_tsv(args.check_tsv.read_text(), rows)
        print(json.dumps(dict(expected=rows, tsv_matched=bool(args.check_tsv), live_verified=False)))
