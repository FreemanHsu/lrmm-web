"""T306 finite, read-only XMP action-clamp evidence. No production projection.

Default mode uses seven finite fixtures only. --client-root additionally checks
five maps, four INA/AN pairs, 24 predecessor INAs and MixMaster.exe. JSON is stdout only.
No configuration, native execution, networking, cache or output-directory API.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct

from an_container import parse_an_container
from build_world import parse_map
from ina import parse_ina_bytes, resolve
from research_inventory import virtual_read
from research_map_an_variants import EXE_SHA, read_source

FIXTURES = Path(__file__).resolve().parents[1] / 'tests/fixtures/t306-missing-map-actions'
PINS = {
    'predecessors.json': 'fa2b70562515afb3beee4912dc2814d9902df95b31b2b92a498ae42ba03747cb',
    'native.json': '6984b3dac0344e47f0d7831b28597d87d0889c19605c93d172c9315cf98a39c9',
    'placements.json': 'd5fe82a9832f976e9b28df57d8f2427963e293440b5965531c839986c4524d1d',
    'ob016.ina': 'd28d1ed74fb806184281ee22b557926d3ff5188ec9d128e9a76ea26bd8af0e4d',
    'ob043.ina': '8009d45dc256f319b3c984c4cff5908447d38047fe400af8286cbac6a2be2b4a',
    'ob047.ina': '0f3cfcde2a187a079d9df333f8217363eac5f4cf56893624e40cbb60593829fc',
    'ob303.ina': 'c68978e68dd6588db71820682bb100a9906759df65b2f70da0c2e9e06fb4e241',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(data, expected, label):
    require(sha(data) == expected, 'source SHA differs: ' + label)
    return data


def load_fixtures():
    data = {name: checked(read_source(FIXTURES / name), pin, name)
            for name, pin in PINS.items()}
    manifest = json.loads(data['placements.json'])
    manifest['predecessors'] = json.loads(data['predecessors.json'])
    return (json.loads(data['native.json']), manifest,
            {name[:-4]: parse_ina_bytes(raw, source=name)
             for name, raw in data.items() if name.endswith('.ina')})


def verify_native(native, exe=None):
    require(native['exe_sha256'] == EXE_SHA, 'unexpected EXE identity')
    if exe is not None:
        checked(exe, EXE_SHA, 'MixMaster.exe')
    for w in native['windows']:
        raw = bytes.fromhex(w['hex'])
        require(len(raw) == w['end'] - w['start'], 'native window length')
        checked(raw, w['sha256'], w['name'])
        if exe is not None:
            require(virtual_read(exe, w['start'], len(raw)) == raw, 'native window changed')
    return dict(windows=len(native['windows']), bytes=sum(w['end'] - w['start']
                for w in native['windows']), exe_sha256=EXE_SHA,
                original_exe_checked=exe is not None)


def initial_action(action_u16, declared_count):
    """Model the positive-count, zero-high-word loader subset, not arbitrary INA.

    44fdb8 zeroes the dword local; fread writes its low 16 bits. 44fea8
    subtracts 1 from the declared count; signed JLE retains the source value.
    Count zero writes -1 and can poison the high word on later records, so this
    research helper explicitly rejects it rather than claiming safe fallback.
    """
    require(type(action_u16) is int and 0 <= action_u16 <= 65535, 'expected u16 action')
    require(type(declared_count) is int and 1 <= declared_count <= 99,
            'outside positive native action-slot subset')
    return min(action_u16, declared_count - 1)


def analyze_object(obj, ina, resource):
    """Finite static placement analysis; rejects animation, shadow or step expansion."""
    raw = bytes(obj['raw'])
    require(len(raw) == 34, 'expected full XMP record')
    action, step, speed = struct.unpack_from('<HHH', raw, 19)
    require((action, step, speed) == (obj['action'], obj['step'], obj['speed']),
            'record fields differ')
    require(step == 0 and obj['direction'] == 0, 'outside initial step/direction subset')
    require(raw[26] == 0, 'animated placement requires separate lifecycle proof')
    require(ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0], 'outside single enabled layer')
    count = len(ina['actions'])
    effective = initial_action(action, count)
    candidates = [a for a in ina['actions'] if a['id'] == effective]
    require(len(candidates) == 1, 'effective action slot missing or duplicated')
    selected = candidates[0]
    require(not raw[29] or effective + 1 >= count, 'shadow path not covered')
    rec = selected['steps'][0]['layers'][0]
    require(rec['order'][0] == 0 and rec['flags'] == 32 and
            rec['raw_aux'] == [0, 0, 0], 'outside reviewed layer presentation')
    frame, mirror = resolve(ina, selected, selected['steps'][0], 0, 0)
    require(not mirror, 'outside non-mirrored subset')
    in_bounds = 0 <= frame < resource['an_frame_count']
    require(frame >= 0 and resource['an_frame_count'] > 0, 'unreviewed dimension query')
    dimension_frame = min(frame, resource['an_frame_count'] - 1)
    return dict(map_id=obj['map_id'], object_id=obj['id'], resource=obj['resource'],
                source_action=action, effective_action=effective, step=step, direction=0,
                frame=frame, frame_in_bounds=in_bounds, action_steps=len(selected['steps']),
                animation_enabled=False, shadow_requested=bool(raw[29]), shadow_draw=False,
                fade_enabled=bool(raw[33]), category=obj['category'],
                file_visible=bool(raw[28]), native_visible=True,
                dimension_query_frame=dimension_frame,
                dimension_query=resource['frames'][dimension_frame],
                outcome='valid_frame_reference' if in_bounds else 'static_draw_bounds_no_write')


def analyze(manifest, inas):
    predecessors = verify_predecessors(manifest)
    rows = [analyze_object(o, inas[o['resource']], manifest['resources'][o['resource']])
            for o in manifest['objects']]
    groups = []
    for g in manifest['groups']:
        selected = [r for r in rows if r['map_id'] == g['map_id'] and
                    r['resource'] == g['resource'] and r['source_action'] == g['action']]
        require([r['object_id'] for r in selected] == g['object_ids'], 'group identity differs')
        first = selected[0]
        groups.append({**{k: first[k] for k in ('map_id', 'resource', 'source_action',
            'effective_action', 'frame', 'frame_in_bounds', 'action_steps', 'outcome')},
            'object_ids': g['object_ids'], 'objects': len(selected)})
    require(len({(r['map_id'], r['object_id']) for r in rows}) == len(rows), 'duplicate object')
    return dict(objects=rows, groups=groups, object_count=len(rows),
                outcomes=dict(Counter(r['outcome'] for r in rows)),
                raw_diagnostics_preserved=True, predecessor_proof=predecessors)


def resource_runs(objects):
    runs = []
    for obj in objects:
        if runs and runs[-1][2] == obj['resource']:
            runs[-1][1] = obj['id']
        else:
            runs.append([obj['id'], obj['id'], obj['resource']])
    return runs


def verify_predecessors(manifest):
    """The dword input local is zeroed ONCE, not at each object iteration."""
    proof = manifest['predecessors']
    for name, info in proof['resources'].items():
        header = bytes.fromhex(info['header_hex'])
        require(len(header) == 484 and struct.unpack_from('<I', header)[0] == 0x10000001,
                'unreviewed predecessor INA header')
        count = struct.unpack_from('<I', header, 444)[0]
        require(count == info['declared_count'] == info['strict_parsed_actions']
                and 1 <= count <= 99, 'zero or unsafe predecessor count')
    expected_maps = {o['map_id'] for o in manifest['objects']}
    require({p['map_id'] for p in proof['prefixes']} == expected_maps, 'predecessor maps differ')
    for prefix in proof['prefixes']:
        last = max(o['id'] for o in manifest['objects'] if o['map_id'] == prefix['map_id'])
        next_id = 0
        for start, end, name in prefix['object_resource_runs']:
            require(start == next_id and start <= end and name in proof['resources'],
                    'predecessor coverage gap')
            next_id = end + 1
        require(next_id == prefix['objects'] == last + 1 and prefix['through_object_id'] == last,
                'predecessor coverage endpoint')
        require(sorted({r[2] for r in prefix['object_resource_runs']}) == prefix['resources'],
                'predecessor resource coverage differs')
    return dict(maps=len(proof['prefixes']), ina_count=len(proof['resources']),
                prefix_objects=sum(p['objects'] for p in proof['prefixes']),
                positive_count_range=[min(i['declared_count'] for i in proof['resources'].values()),
                                      max(i['declared_count'] for i in proof['resources'].values())],
                initial_high_word_zero_preserved=True)


def verify_original(client_root, native, manifest):
    """Explicit, bounded original-source read. Recheck all source digests at end."""
    root = Path(client_root)
    reads = {}

    def get(relative, expected):
        value = checked(read_source(root / relative), expected, relative)
        reads[relative] = expected
        return value

    verify_native(native, get('MixMaster.exe', EXE_SHA))
    verify_predecessors(manifest)
    for name, info in manifest['predecessors']['resources'].items():
        data = get('data/objects/' + name + '.ina', info['sha256'])
        require(data[:484].hex() == info['header_hex'], 'predecessor header differs')
        require(len(parse_ina_bytes(data)['actions']) == info['declared_count'],
                'predecessor strict parse differs')
    for name, info in manifest['resources'].items():
        ina = get('data/objects/' + name + '.ina', info['ina_sha256'])
        require(ina == read_source(FIXTURES / (name + '.ina')), 'INA fixture differs')
        an = parse_an_container(get('data/objects/' + name + '.an', info['an_sha256']))
        frames = [{k: f[k] for k in ('index', 'kind', 'anchor', 'dimensions')}
                  for f in an['frames']]
        require(an['frame_count'] == info['an_frame_count'] and frames == info['frames'],
                'AN container metadata differs')
    for info in manifest['maps']:
        mid = info['map_id']
        data = get('data/map/' + mid + '.xmp', info['sha256'])
        parsed = parse_map(data)
        require(len(parsed['objects']) == info['object_count'], 'map object count differs')
        prefix = next(p for p in manifest['predecessors']['prefixes'] if p['map_id'] == mid)
        require(resource_runs(parsed['objects'][:prefix['through_object_id'] + 1]) ==
                prefix['object_resource_runs'], 'original predecessor coverage differs')
        for obj in (o for o in manifest['objects'] if o['map_id'] == mid):
            actual = dict(map_id=mid, **parsed['objects'][obj['id']])
            require(actual == obj, 'full object record differs')
            require(data[obj['offset']:obj['offset'] + 34] == bytes(obj['raw']),
                    'object byte offset differs')
        for g in (g for g in manifest['groups'] if g['map_id'] == mid):
            ids = [o['id'] for o in parsed['objects'] if o['resource'] == g['resource']
                   and o['action'] == g['action'] and o['step'] == g['step']]
            require(ids == g['object_ids'], 'original group coverage differs')
    for relative, pin in reads.items():
        checked(read_source(root / relative), pin, relative + ' end')
    return dict(source_sha256=reads, original_source_count=len(reads),
                source_hashes_stable=True, maps=5, target_resource_pairs=4,
                predecessor_inas=28, objects=70)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path)
    args = parser.parse_args()
    native, manifest, inas = load_fixtures()
    result = dict(scope='T306 finite static evidence; no Windows or production validation',
                  fixture_sha256=PINS, native=verify_native(native),
                  analysis=analyze(manifest, inas))
    if args.client_root is not None:
        result['original'] = verify_original(args.client_root, native, manifest)
        result['native']['original_exe_checked'] = True
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
