"""T288 finite 1707 marked-map dispatch evidence and read-only map inventory.

No native execution, network, configuration, image generation or cache writes.
Only the four T284 AN/INA pairs and direct map/*.xmp are source assets.
JSON goes to stdout; source identities and finite EXE windows are pinned.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

from build_world import parse_map
from ina import parse_ina_bytes, resolve
from research_inventory import virtual_read
from research_map_an_variants import EXE_SHA, PINS, inspect_bytes, read_source

FIXTURE = Path(__file__).resolve().parents[1] / 'tests/fixtures/t288-marked-map-draw/native-windows.json'
FIXTURE_SHA = '4993b05050ba42d8c6404cee0987416fc02080537e6e6f5e19e4c452e5eb67f1'
INA_PINS = {
    'ob881': '32211f137b7c47da35f002ecba04c5e512ce8af99246cb46789d8cbf786ea953',
    'ob900': 'f66d9c0108726c47ed3b979158095d572c1ba20bfb414bcbe19176472a80d3be',
    'ob901': 'b760e60e54105b6692ca8cca35a804ae31259b8c8cbd2cc74b53d7c004d7af49',
    'ob902': 'c86f804d3ebaba271e7247207fd721258817f26af6f9a6bd4353a8497dd54970',
}
WINDOWS = [
    (0x41b370, 0x41b446), (0x41b4c0, 0x41b54e),
    (0x45b972, 0x45bac5), (0x45bc37, 0x45bd67),
    (0x456050, 0x4562b8), (0x456443, 0x45644f),
    (0x456460, 0x4566c4), (0x45683f, 0x45684b),
    (0x454d40, 0x454e05), (0x45ab5d, 0x45ac80),
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def evidence(exe=None):
    raw = read_source(FIXTURE)
    if sha(raw) != FIXTURE_SHA:
        raise ValueError('unreviewed evidence fixture')
    fixture = json.loads(raw)
    if fixture['exe_sha256'] != EXE_SHA:
        raise ValueError('unreviewed executable identity')
    if [(w['start'], w['end']) for w in fixture['windows']] != WINDOWS:
        raise ValueError('unreviewed window bounds')
    source = read_source(exe) if exe else None
    if source is not None and sha(source) != EXE_SHA:
        raise ValueError('unrecognized executable SHA-256')
    for w in fixture['windows']:
        chunk = bytes.fromhex(w['hex'])
        if len(chunk) != w['end'] - w['start'] or sha(chunk) != w['sha256']:
            raise ValueError('window integrity differs')
        if source is not None and virtual_read(source, w['start'], len(chunk)) != chunk:
            raise ValueError('original window differs')
    return dict(fixture_sha256=sha(raw), exe_sha256=EXE_SHA,
                windows=len(WINDOWS), bytes=sum(b-a for a, b in WINDOWS),
                original_exe_checked=source is not None)


def summarize_maps(map_rows, inas):
    """Pure inventory helper; preserves every selected object identity."""
    combinations, objects, groups, all_objects = Counter(), [], set(), 0
    maps = []
    for name, raw in map_rows:
        parsed = parse_map(raw)
        all_objects += len(parsed['objects'])
        maps.append(dict(name=name, bytes=len(raw), sha256=sha(raw)))
        for obj in parsed['objects']:
            resource = obj['resource']
            if resource not in inas:
                continue
            ina = inas[resource]
            if ina['enabled'] != [1, 0, 0, 0, 0, 0, 0, 0]:
                raise ValueError('outside single-layer inventory subset')
            action = next(a for a in ina['actions'] if a['id'] == obj['action'])
            frame, mirror = resolve(ina, action, action['steps'][obj['step']], 0, obj['direction'])
            if frame != 0:
                raise ValueError('outside pinned single-frame sources')
            combinations[(resource, obj['fade_enabled'], mirror)] += 1
            groups.add((name, resource, obj['action'], obj['step'], obj['direction']))
            objects.append(dict(map=name, id=obj['id'], resource=resource,
                                action=obj['action'], step=obj['step'], direction=obj['direction'],
                                frame=frame, mirror=mirror, fade_enabled=obj['fade_enabled'],
                                category=obj['category']))
    return dict(maps=maps, map_count=len(maps), all_object_count=all_objects,
                marked_object_count=len(objects), marked_map_count=len({o['map'] for o in objects}),
                initial_group_count=len(groups), objects=objects,
                combinations=[dict(resource=k[0], fade_enabled=k[1], mirror=k[2], objects=v)
                              for k, v in sorted(combinations.items())])


def audit(client_root):
    root = Path(client_root)
    inas, sources = {}, []
    for name, expected in INA_PINS.items():
        data = read_source(root / 'data/objects' / (name + '.ina'))
        if sha(data) != expected:
            raise ValueError('unrecognized INA identity: ' + name)
        ina = parse_ina_bytes(data)
        inas[name] = ina
        an = inspect_bytes(name + '.an', read_source(root / 'data/objects' / (name + '.an')))
        if an['classification'] != 'native_marked_format':
            raise ValueError('unrecognized or unresolved AN: ' + name)
        sources.append(dict(resource=name, ina_sha256=expected, an_sha256=PINS[name + '.an'],
                            directions=ina['directions'], banks=ina['banks'],
                            action_steps=[[a['id'], len(a['steps'])] for a in ina['actions']],
                            frame=an['container']['frames'][0]))
    folder = root / 'data/map'
    if any(p.is_symlink() for p in (folder, *folder.parents)) or not folder.is_dir():
        raise ValueError('expected direct map directory')
    paths = sorted(p for p in folder.iterdir() if p.suffix.lower() == '.xmp')
    if not 1 <= len(paths) <= 512:
        raise ValueError('outside bounded map count')
    result = summarize_maps(((p.name, read_source(p)) for p in paths), inas)
    result['sources'] = sources
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path)
    parser.add_argument('--verify-exe', action='store_true')
    args = parser.parse_args()
    if args.verify_exe and args.client_root is None:
        parser.error('--verify-exe needs --client-root')
    result = dict(scope='finite static evidence; no Windows visual/runtime validation',
                  native=evidence(args.client_root / 'MixMaster.exe' if args.verify_exe else None))
    if args.client_root:
        result['inventory'] = audit(args.client_root)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
