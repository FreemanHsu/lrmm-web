"""Replay the pinned 1707 static spawn and original display-resource mapping.

No session, service, packet, SQL or network access. The builders only need the
small checked-in registry. They do not require a copy of the server image.
"""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / 'frontier-art.json'
ROUTE_REGISTRY = HERE / 'return-route-art.json'
RETURN_MAPS = ('003', '006', '023', '057', '059', '063')
TRAVEL_EFFECTS = {'mh291':'ef343', 'mh302':'ef354', 'mh312':'ef364', 'mh315':'ef367', 'mh341':'ef393'}
QUEST_NPCS = (205, 206, 248, 268, 271, 311, 320)


def digest(raw):
    return sha256(raw).hexdigest()


def formatted(data):
    # One line per physical source record to keep changes reviewable.
    text = json.dumps(data, sort_keys=True, indent=2)
    return re.sub(r'\[[^\[\]{}]+\]', lambda m: json.dumps(json.loads(m[0])), text)


def map_keys(routes, travel=False):
    if travel:
        if routes:
            raise ValueError('Select only one map group')
        return sorted(json.loads((HERE/'map-travel.json').read_text())['maps'])
    return list(RETURN_MAPS) if routes else sorted(json.loads((HERE/'map-frontier.json').read_text())['maps'])


def registry(*, routes=False, travel=False):
    path = HERE/'travel-art.json' if travel else ROUTE_REGISTRY if routes else REGISTRY
    data = json.loads(path.read_text())
    if sorted(data['maps']) != map_keys(routes, travel):
        raise ValueError('Review the changed map selection before exporting art')
    return data


def records(blob, count, name):
    """Only the complete, non-fragmented MyISAM blocks in the two pinned files."""
    pos = 0
    bitmap = {61: bytes(7)+b'\xe0', 10: b'\0\xfc'}[count]
    while pos < len(blob):
        kind = blob[pos]
        if kind not in (1, 3) or pos + 4 > len(blob):
            raise ValueError('Unexpected static block header')
        payload = pos + (4 if kind == 3 else 3)
        end = payload + int.from_bytes(blob[pos+1:pos+3], 'big')
        following = end + (blob[pos + 3] if kind == 3 else 0)
        if following > len(blob) or blob[payload:payload+len(bitmap)] != bitmap:
            raise ValueError('Unexpected static block size or null mask')
        start = cursor = payload + len(bitmap)
        fields = []
        for i in range(count):
            if cursor >= end:
                raise ValueError('Truncated static row')
            length = blob[cursor]
            cursor += 1
            raw = blob[cursor:cursor+length]
            cursor += length
            if cursor > end or (i != name and not raw.isdigit()):
                raise ValueError('Invalid static field')
            fields.append(None if i == name else int(raw))
        if cursor != end:
            raise ValueError('Unexpected static row tail')
        yield start, fields
        pos = following


def review(root, image, *, routes=False, travel=False):
    from research_core_save import Ext3Snapshot
    from research_quest_entry import PINS
    from protocol import crypt, TABLE
    from ina import parse_ina_bytes
    source = Path(root)/'data'
    selected = map_keys(routes, travel)
    maps = {k: {'mobs': [], 'npcs': []} for k in selected}
    fs = Ext3Snapshot(image)
    try:
        tables = {}
        for name in ('s_mob.frm', 's_npc.frm', 's_mob.MYD', 's_npc.MYD'):
            raw = fs.file('/var/lib/mysql/S_Data/' + name)
            if digest(raw) != PINS[name]:
                raise ValueError('Original static table changed: ' + name)
            tables[name] = raw
    finally:
        fs.handle.close()
    monsters, npcs, extra = set(), set(), {}
    quest_mobs, recipe_mobs = [], []
    mob_rows = list(records(tables['s_mob.MYD'], 61, 15))
    npc_rows = list(records(tables['s_npc.MYD'], 10, 1))
    if (len(mob_rows), len(npc_rows)) != (889, 1052):
        raise ValueError('Unexpected static source row count')
    for offset, row in mob_rows:
        for i, zone in enumerate(row[1:7]):
            key = f'{zone:03d}'
            if not routes and not travel and (zone, row[14]) == (23, 61):
                quest_mobs.append([key, row[14], row[0], offset, i, row[7+i], row[19+i]])
                monsters.add(row[14])
            if routes and (zone, row[14]) == (17, 245):
                recipe_mobs.append([key, row[14], row[0], offset, i, row[7+i], row[19+i]])
                monsters.add(row[14])
            if key in maps:
                maps[key]['mobs'].append([row[14], row[0], offset, i, row[7+i], row[19+i]])
                monsters.add(row[14])
    for offset, row in npc_rows:
        key = f'{row[3]:03d}'
        if key in maps:
            maps[key]['npcs'].append([row[0], offset])
            npcs.add(row[0])
        elif not routes and not travel and row[0] in QUEST_NPCS:
            extra[str(row[0])] = [key, offset]
            npcs.add(row[0])
    if not routes and not travel and not set(QUEST_NPCS) <= npcs:
        raise ValueError('Missing quest NPC record')
    monster_raw = (source/'script/monster.sct').read_bytes()
    monster_sct = crypt(monster_raw, 123, TABLE[500]).decode('gb18030')
    actors = {}
    for line in monster_sct.splitlines():
        cols = line.split('\t')
        if cols[0].isdigit() and int(cols[0]) in monsters:
            if cols[0] in actors:
                raise ValueError('Duplicate monster entry')
            actors[cols[0]] = int(cols[2])
    if set(map(int, actors)) != monsters:
        raise ValueError('Missing monster SCT entry')
    headers, rejected = {}, {}
    for r in sorted(npcs):
        path = source/f'script/N{r:04d}.sct'
        if routes and r == 1128 and not path.exists():
            rejected[str(r)] = ['missing N1128.sct']
            continue
        raw = path.read_bytes()
        head, *body = crypt(raw, 123, TABLE[500]).decode('gb18030').splitlines()
        identity, name, bank, loop, field, menu, count = head.split('\t')
        if int(identity) != r:
            rejected[str(r)] = [int(identity), digest(raw)]
            continue
        if routes and r in (1348, 1420):
            # The marked pipeline owns these SCTs; never export ordinary PNGs.
            rejected[str(r)] = ['marked', digest(raw)]
            continue
        if routes and r in (9, 10, 32, 33, 84, 90):
            # Existing per-NPC parsers check these irregular text layouts.
            # The ordinary builder verifies the complete profiles match.
            headers[str(r)] = [int(bank), int(menu), digest(raw)]
            continue
        if not name or any(not line.split('\t')[0] or line.split('\t')[1:] != ['']*6 for line in body):
            raise ValueError(f'Unexpected physical NPC rows: {r}')
        if len(body) != int(count) + (int(menu) not in (1, 51)) and (r, int(menu), int(count), len(body)) != (901, 1, 5, 6):
            raise ValueError(f'Unexpected NPC text count: {r}')
        headers[str(r)] = [int(bank), int(menu), digest(raw)]
    rejected_ids = {k: v[0] for k, v in rejected.items()}
    expected = {'1128': 'missing N1128.sct', '1348': 'marked', '1420': 'marked'} if routes else {'1147': 1800}
    if travel:
        expected = {}
    if rejected_ids != expected:
        raise ValueError('Review NPC identity differences')
    banks, images = {}, {}
    names = {f'mh{v:03d}' for v in actors.values()} | {f'np{v[0]:03d}' for v in headers.values()}
    for name in sorted(names):
        raw = (source/f'sprite/{name}.ina').read_bytes()
        ina = parse_ina_bytes(raw)
        layers = [v for i, v in enumerate(ina['names']) if ina['enabled'][i]]
        expected = [name, 'mh264'] if name == 'mh120' else [name]
        if travel and name in TRAVEL_EFFECTS:
            expected = [name, TRAVEL_EFFECTS[name]]
        if layers != expected:
            raise ValueError(f'Unexpected layer mapping for {name}')
        banks[name] = digest(raw)
        for layer in layers:
            images[layer] = digest((source/f'sprite/{layer}.an').read_bytes())
    result = dict(maps=maps, quest_mobs=quest_mobs, extra=extra, rejected=rejected, monster_sct=digest(monster_raw),
                  monsters=actors, npcs=headers, ina=banks, an=images,
                  static={k: digest(v) for k, v in tables.items()})
    if routes:
        if recipe_mobs != [['017', 245, 41, 17260, 0, 4, 15]]:
            raise ValueError('Unexpected recipe material 245 source')
        result['recipe_mobs'] = recipe_mobs
    return result


def npc_sources(data):
    result = {}
    for key, (bank, menu, script_hash) in data['npcs'].items():
        name = f'np{bank:03d}'
        result[int(key)] = dict(sprite=bank, menu_type=menu, files={
            f'data/script/N{int(key):04d}.sct': script_hash,
            f'data/sprite/{name}.ina': data['ina'][name],
            f'data/sprite/{name}.an': data['an'][name]})
    return result


def actor_sources(data):
    return {int(k): (v, data['ina'][f'mh{v:03d}'], data['an'][f'mh{v:03d}'])
            for k, v in data['monsters'].items()}


if __name__ == '__main__':
    import argparse
    from research_quest_entry import DATA, IMAGE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, default=DATA.parent)
    parser.add_argument('--root-image', type=Path, default=IMAGE)
    parser.add_argument('--print-records', action='store_true')
    parser.add_argument('--routes', action='store_true', help='audit the six older areas on the return routes')
    parser.add_argument('--travel', action='store_true', help='audit the three NPC transfer maps')
    args = parser.parse_args()
    result = review(args.client_root, args.root_image, routes=args.routes, travel=args.travel)
    if args.print_records:
        print(formatted(result))
    elif result != registry(routes=args.routes, travel=args.travel):
        parser.error('Reviewed records differ from the pinned files')
    else:
        print(json.dumps({k: len(result[k]) for k in ('maps', 'monsters', 'npcs', 'rejected', 'ina', 'an')}))
