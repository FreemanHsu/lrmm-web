"""Read-only checks on published web map, actor and atlas files. No original files."""
import argparse
import base64
import hashlib
from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / 'web'
TRAVEL = ('115', '183', '184')
EFFECTS = {1005: 'ef343', 1016: 'ef354', 1026: 'ef364', 1029: 'ef367', 1054: 'ef393'}
# Coordinates from the separate source review. The checked-in S0-H table
# contains the aggregate count, not a server-side flags grid.
DIFF_038 = ((109, 68), (109, 69), (110, 68), (110, 69), (112, 68), (112, 69),
            (113, 67), (113, 68), (113, 69), (114, 67), (114, 68))
# Incoming layer, intermediate NPC, outbound NPC or (next map, exit attribute).
# These are offline connectivity probes, never navigation commands.
PROBES = {
    '031': [(102, 266, ('067', 101)), (101, 266, ('033', 102))],
    '038': [(101, 306, ('060', 103)), (103, 306, ('036', 101))],
    '115': [(254, None, 254)],
    '183': [(254, 368, 356), (254, 1206, 356)],
    '184': [(254, 369, 357), (254, 1207, 357)],
}


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def table(name):
    with (ROOT / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t' if name.endswith('tsv') else ','))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def script(name, symbol):
    text = (WEB / name).read_text(encoding='utf-8').strip()
    prefix = f'window.{symbol}='
    check(text.startswith(prefix) and text.endswith(';'), f'Unexpected assignment {name}')
    return json.loads(text[len(prefix):-1])


def png_size(raw):
    """Check chunk boundaries and CRCs, not decoded pixels or animation timing."""
    check(raw[:8] == b'\x89PNG\r\n\x1a\n' and raw[8:16] == b'\x00\x00\x00\rIHDR', 'PNG header')
    pos, data = 8, False
    while pos + 12 <= len(raw):
        size = int.from_bytes(raw[pos:pos+4], 'big')
        tag = raw[pos+4:pos+8]
        end = pos + 8 + size
        check(end+4 <= len(raw) and zlib.crc32(raw[pos+4:end]) == int.from_bytes(raw[end:end+4], 'big'),
              'PNG chunk')
        pos = end + 4
        if tag == b'IDAT' and size:
            data = True
        if tag == b'IEND':
            check(data and not size and pos == len(raw), 'PNG end')
            return struct.unpack_from('>II', raw, 16)
    raise ValueError('Truncated PNG')


def atlas(pack, dimensions, monster):
    width, height = dimensions
    textures, clips = pack['textures'], pack['clips']
    check(textures and clips, 'Empty actor')
    for t in textures:
        check(0 <= t['sx'] < t['sx']+t['w'] <= width and 0 <= t['sy'] < t['sy']+t['h'] <= height,
              'Atlas frame bounds')
    if monster:
        check(set(clips) == {f'{a}:{d}' for a in range(6) for d in range(8)}, 'Monster actions')
    else:
        check('0:0' in clips, 'NPC idle')
    for clip in clips.values():
        check(clip['steps'] and all(type(s['texture']) is int and 0 <= s['texture'] < len(textures)
              and type(s['ms']) is int and s['ms'] > 0 for s in clip['steps']), 'Clip references')


def actor_art(zone, places, species, registry, index, sizes):
    catalog, actors, npcs, headers, pins = index
    scope = registry['maps'][zone]
    registered = {row[0] for row in scope['npcs']}
    if zone in PROBES:
        check(set(places) == registered and species == {r[0] for r in scope['mobs'] if r[5] > 0},
              f'{zone} spawn mismatch')
    else:
        check(set(places) <= registered and not species, f'{zone} source NPC')
    missing, rejected, effects = [], [], []
    for monster, ids in [(False, places), (True, species)]:
        for resource in sorted(ids):
            rid = str(resource)
            key = rid if monster else 'npc:' + rid
            packs = actors if monster else npcs
            if monster:
                sprite = registry['monsters'][rid]
                check(catalog[rid]['sprite'] == sprite, f'{key} catalog')
                source = f'mh{sprite:03}'
            else:
                header = headers[f'N{resource:04}']
                if header['header_id'] != rid:
                    check(resource == 1147 and header['header_id'] == '1800' and key not in packs
                          and registry['rejected'][rid][0] == 1800, f'{key} identity mismatch')
                    rejected.append(key)
                    continue
                sprite, _, digest = registry['npcs'][rid]
                check(int(header['sprite']) == sprite, f'{key} sprite')
                source = f'np{sprite:03}'
            if key not in packs:
                missing.append(key)
                continue
            pack = packs[key]
            check(pack['source'] == source, f'{key} wrong bank')
            if monster:
                hashes = pins['sprite_source_sha256']
                check(pins['source_sha256']['monster'] == registry['monster_sct'], 'Monster catalog SHA')
                base = 'sprite/'
                if resource in EFFECTS:
                    effect = EFFECTS[resource]
                    check(hashes[base + effect + '.an'] == registry['an'][effect]
                          and pins['actor_coverage'][rid]['layer'] == 0, f'{key} effect layer')
                    path = f'ranch-effects/{rid}.js'
                    raw = (WEB / path).read_bytes()
                    digest = hashlib.sha256(raw)
                    integrity = 'sha256-' + base64.b64encode(digest.digest()).decode()
                    check(read(ROOT / 'assets-manifest.json')['files'][path] ==
                          dict(bytes=len(raw), sha256=digest.hexdigest()) and
                          f"[{rid},['{source}','{integrity}']]" in (WEB / 'ranch-effects.js').read_text(),
                          f'{key} separate effect script')
                    effects.append(resource)
            else:
                check(pack['key'] == key and pack['resource'] == resource and
                      pack['name'] == header['name'], f'{key} NPC identity')
                hashes = pack['source_sha256']
                check(hashes[f'data/script/N{resource:04}.sct'] == digest, f'{key} SCT')
                base = 'data/sprite/'
            for suffix in ('an', 'ina'):
                check(hashes[base + source + '.' + suffix] == registry[suffix][source], f'{key} {suffix}')
            path = pack['atlas']
            folder = 'gameplay' if monster else 'npc'
            match = re.fullmatch(folder + r'/([0-9]+)\.png', path)
            check(match, f'Invalid atlas path {key}')
            owner = packs[match[1] if monster else 'npc:' + match[1]]
            check(all(owner[k] == pack[k] for k in ('atlas', 'source', 'textures', 'clips')),
                  f'{key} inconsistent shared bank')
            if path not in sizes:
                sizes[path] = png_size((WEB / path).read_bytes())
            atlas(pack, sizes[path], monster)
    return dict(npcs=len(places), monsters=len(species), missing=missing, rejected=rejected,
                separate_effects=effects)


def walkable(flags, attributes, places, excluded=()):
    """Use x-major storage. Exclude every gate and all NPC 3x3 centres."""
    check(len(flags) == len(attributes) == 65536, 'Invalid dimensions')
    free = {i for i, flag in enumerate(flags) if not flag & 1 and attributes[i] < 100}
    for x, y in places:
        for u in range(max(x-1, 0), min(x+2, 256)):
            for v in range(max(y-1, 0), min(y+2, 256)):
                free.discard(256*u + v)
    for x, y in excluded:
        free.discard(256*x + y)
    return free


def distances(free, starts):
    queue = sorted(starts)
    result = dict.fromkeys(queue, 0)
    for i in queue:
        for j in (i-256, i+256, i-1, i+1):
            if j in free and j not in result and abs(i % 256 - j % 256) <= 1:
                queue.append(j)
                result[j] = result[i] + 1
    return result


def near(free, point):
    x, y = point
    return {a*256+b for a in range(max(0, x-4), min(256, x+5))
            for b in range(max(0, y-4), min(256, y+5)) if a*256+b in free}


def route_probe(zone, world, places, server, version, exits, excluded=()):
    meta = world['region_metadata']
    check((world['width'], world['height'], world['map'], meta['map']) == (256, 256, zone, zone)
          and meta['source_sha256'][f'map/{zone}.xmp'] == version['client_sha256'], f'{zone} XMP')
    check((server['sha256'] != version['client_sha256']) == (zone in ('031', '038')),
          f'{zone} unexpected version difference')
    flags = base64.b64decode(world['flags_b64'], validate=True)
    attrs = struct.unpack('<65536H', base64.b64decode(world['metadata_b64'], validate=True))
    delta = DIFF_038 if zone == '038' else ()
    check(len(set(delta)) == int(version['flag_bit0'] or 0) and int(version['attr'] or 0) == 0
          and all(flags[x*256+y] & 1 for x, y in delta), f'{zone} collision differences')
    free = walkable(flags, attrs, places.values(), excluded)
    records = []
    for layer, via, end in PROBES[zone]:
        boxes = [[r[k] for k in ('xmin', 'xmax', 'ymin', 'ymax')]
                 for r in meta['ordered_regions'] if r['label'] == layer]
        check(boxes == json.loads(server['layers'])[str(layer)], f'{zone} arrival layer')
        landing = {x*256+y for a, b, c, d in boxes for x in range(a, b+1) for y in range(c, d+1)}
        starts = free & landing
        check(starts, f'{zone} no available sample')
        if type(end) is tuple:
            to, attr = end
            code, _, _, _, pin = exits[zone, to]
            idx = 256*pin[0]+pin[1]
            check(code == attr == attrs[idx] and not flags[idx] & 1 and tuple(pin) not in excluded
                  and all(max(abs(pin[0]-x), abs(pin[1]-y)) > 1 for x, y in places.values()),
                  f'{zone} invalid exit')
            targets = {idx}  # only the final step may enter this exact gate
        else:
            targets = near(free, places[end])
        dist = distances(free, targets)
        if via:
            candidates = near(free, places[via]) & dist.keys()
            check(candidates, f'{zone} cannot reach waypoint')
            waypoint = min(candidates, key=lambda i: (dist[i], i))
            tail = dist[waypoint]
            dist = {i: n+tail for i, n in distances(free, [waypoint]).items()}
        check(starts <= dist.keys(), f'{zone} unreachable from arrival')
        steps = [dist[i] for i in starts]
        records.append(dict(layer=layer, via=via, end=end, samples=len(starts),
                            sample_stop=divmod(waypoint, 256) if via else None,
                            excluded=[divmod(i, 256) for i in sorted(landing - starts)],
                            steps=[min(steps), max(steps)]))
    return records


def audit():
    catalog = script('game-catalog.js', 'GAME_CATALOG')
    npcs = script('npc-assets.js', 'NPC_ASSETS')
    check(catalog == read(WEB / 'game-catalog.json') and npcs == read(WEB / 'npc-assets.json'),
          'Catalog JS/JSON mismatch')
    headers = {n['file']: n for n in table('docs/original-client/resources/world-npcs.tsv')}
    index = (catalog['monsters'], script('gameplay-assets.js', 'GAMEPLAY_ASSETS'), npcs, headers,
             read(WEB / 'gameplay-assets-validation.json'))
    places, species = defaultdict(dict), defaultdict(set)
    for row in table('research/s0/c/npc.csv'):
        places[row['birth_zone_idx'].zfill(3)][int(row['idx'])] = (int(row['birth_zone_x']), int(row['birth_zone_y']))
    for row in table('research/s0/c/mob.csv'):
        for _, z, _, rate, *_ in json.loads(row['spawns']):
            if rate > 0:
                species[f'{z:03}'].add(int(row['monster_type']))
    server = {r['id']: r for r in table('research/s0/c/maps.csv')}
    versions = {r['id']: r for r in table('research/s0/h/client-maps.tsv')}
    route_js = (WEB / 'daily-route.js').read_text(encoding='utf-8')
    exits = {(a, b): json.loads(raw) for a, b, raw in re.findall(r"'(\d{3}):(\d{3})':(\[.*\])", route_js)}
    travel = read(ROOT / 'tools/travel-art.json')
    frontier = read(ROOT / 'tools/frontier-art.json')
    origin = read(ROOT / 'tools/return-route-art.json')
    results, sizes = {}, {}
    for zone, resource in [('057', 355), ('059', 218)]:
        results[zone] = actor_art(zone, {resource: places[zone][resource]}, set(), origin, index, sizes)
    for zone in PROBES:
        current = travel if zone in TRAVEL else frontier
        report = actor_art(zone, places[zone], species[zone], current, index, sizes)
        world = read(WEB / 'maps' / zone / 'world.json')
        report['flag_bit0'] = int(versions[zone]['flag_bit0'] or 0)
        report['probes'] = route_probe(zone, world, places[zone], server[zone], versions[zone], exits)
        results[zone] = report
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strict', action='store_true', help='require all supported actor exports')
    args = parser.parse_args()
    results = audit()
    for key, report in results.items():
        print(key, json.dumps(report, ensure_ascii=False))
    if args.strict and any(r['missing'] for r in results.values()):
        raise SystemExit('Missing travel art')
