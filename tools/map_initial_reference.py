"""Explicit finite T306 initial-reference projection; raw XMP/INA stay strict.

The manifest is production data derived from reviewed evidence, not a runtime
research-fixture dependency. Only five complete XMP identities and 70 static
placements qualify. Other maps retain the ordinary strict path.
"""
import copy
import hashlib
import json
from pathlib import Path
import struct

from an_container import parse_an_container
from ina import FormatError, parse_ina_bytes, resolve

PROFILE = 'xmp-initial-action-upper-bound-v1'
TARGET_MAPS = ('025', '055', '056', '061', '062')
NO_WRITE_KIND = 'native-static-bounds-no-write-v1'
MANIFEST_SHA256 = 'bcfacf75317440772bcb724bf63e25b2895de3ca9be656acfb1052e214f09fb9'


def require(condition, message):
    if not condition:
        raise FormatError('Initial reference projection: ' + message)


def validate_profile(profile):
    require(profile in (None, PROFILE), 'unknown profile')


def manifest():
    data = Path(__file__).with_name('map_initial_reference_manifest.json').read_bytes()
    require(hashlib.sha256(data).hexdigest() == MANIFEST_SHA256, 'manifest identity mismatch')
    return json.loads(data)


def projected_object(source, row):
    return {**{k: copy.deepcopy(v) for k, v in source.items() if k != 'map_id'},
            'reference_profile': PROFILE, 'source_action': row['source_action'],
            'effective_action': row['effective_action'], 'native_visible': True,
            'animation_enabled': False}


def diagnostic(m, map_id):
    info = next(i for i in m['maps'] if i['map_id'] == map_id)
    prefix = next(i for i in m['predecessors']['prefixes'] if i['map_id'] == map_id)
    targets = sorted({o['resource'] for o in m['objects'] if o['map_id'] == map_id})
    sources = {f'objects/{name}.ina': m['predecessors']['resources'][name]['sha256']
               for name in prefix['resources']}
    sources.update({f'objects/{name}.an': m['resources'][name]['an_sha256'] for name in targets})
    rows = [r for r in m['outcomes'] if r['map_id'] == map_id]
    return dict(profile=PROFILE, manifest_sha256=MANIFEST_SHA256, map_sha256=info['sha256'],
                source_sha256=dict(sorted(sources.items())),
                object_ids=sorted(r['object_id'] for r in rows),
                raw_status='missing_action', raw_diagnostics_preserved=True,
                valid_frame_references=sum(r['frame_in_bounds'] for r in rows),
                static_bounds_no_write=sum(not r['frame_in_bounds'] for r in rows),
                predecessor_objects=prefix['objects'], predecessor_positive_counts=True)


def texture_contract(row):
    query = row['dimension_query']
    result = dict(source=row['resource'] + '.an', frame=row['frame'], mirror=False,
                  dx=query['anchor'][0], dy=query['anchor'][1],
                  w=query['dimensions'][0], h=query['dimensions'][1])
    if not row['frame_in_bounds']:
        result.update(render_kind=NO_WRITE_KIND, reference_profile=PROFILE,
                      dimension_query_frame=row['dimension_query_frame'])
    return result


def browser_contract():
    """Canonical embedded JS table; tests require exact agreement with this data."""
    m = manifest()
    return {i['map_id']: dict(projection=diagnostic(m, i['map_id']),
                object_count=i['object_count'],
                objects={str(o['id']): projected_object(o, next(r for r in m['outcomes']
                    if (r['map_id'], r['object_id']) == (o['map_id'], o['id'])))
                    for o in m['objects'] if o['map_id'] == i['map_id']},
                textures={r['resource']: texture_contract(r) for r in m['outcomes']
                          if r['map_id'] == i['map_id']}) for i in m['maps']}


def validate_resolution(obj, row, ina, frame, mirror):
    require(obj['reference_profile'] == PROFILE and obj['source_action'] == obj['action']
            and obj['effective_action'] == row['effective_action'] and
            obj['step'] == obj['direction'] == 0 and obj['raw'][26] == 0 and
            obj['animation_enabled'] is False and obj['native_visible'] is True,
            'static placement mismatch')
    require(ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0] and
            ina['names'][0] == obj['resource'], 'enabled resource mismatch')
    directions, bank, stride = (8, 1, 6) if obj['resource'] == 'ob016' else (1, 0, {'ob303': 8, 'ob043': 32, 'ob047': 24}[obj['resource']])
    require(ina['directions'] == directions and ina['banks'] == [bank] + [0]*7
            and ina['strides'] == [stride] + [0]*7, 'direction/bank/stride mismatch')
    count = len(ina['actions'])
    require(1 <= count <= 99 and [a['id'] for a in ina['actions']] == list(range(count))
            and min(obj['action'], count - 1) == row['effective_action'], 'action upper bound mismatch')
    action = ina['actions'][obj['effective_action']]
    layer = action['steps'][0]['layers'][0]
    require(action['direction_offsets'] == [0]*directions and
            len(action['steps']) == row['action_steps'] and layer['order'] == [0]*directions and layer['rotation'] == 0 and
            layer['flags'] == 32 and layer['raw_aux'] == [0, 0, 0], 'layer mismatch')
    require(not obj['raw'][29] or obj['effective_action'] + 1 >= count, 'unreviewed shadow')
    require(frame == row['frame'] and mirror is False and
            resolve(ina, action, action['steps'][0], 0, 0) == (frame, False), 'frame/mirror mismatch')


def prepare(map_id, data, parsed, read, *, profile=None):
    """Validate complete provenance before returning any replacement objects.

    read(relative) supplies bytes rooted at data/. It is shared with the auditor's
    symlink-rejecting reader. No disk writes or source mutation occur here.
    """
    validate_profile(profile)
    if profile is None:
        return None
    m = manifest()
    info = next((i for i in m['maps'] if i['map_id'] == map_id), None)
    if info is None:
        return None
    require(len(data) == info['bytes'] and hashlib.sha256(data).hexdigest() == info['sha256'],
            'map source identity mismatch')
    require(len(parsed['objects']) == info['object_count'], 'map object count mismatch')
    prefix = next(i for i in m['predecessors']['prefixes'] if i['map_id'] == map_id)
    sources = diagnostic(m, map_id)
    loaded = {}
    for relative, expected in sources['source_sha256'].items():
        raw = read(relative)
        require(isinstance(raw, bytes) and hashlib.sha256(raw).hexdigest() == expected,
                'source identity mismatch: ' + relative)
        loaded[relative] = raw
    inas = {}
    for name in prefix['resources']:
        raw = loaded[f'objects/{name}.ina']
        p = m['predecessors']['resources'][name]
        count = struct.unpack_from('<I', raw, 444)[0]
        require(raw[:484].hex() == p['header_hex'] and
                count == p['declared_count'] == p['strict_parsed_actions'] and 1 <= count <= 99,
                'predecessor positive count/header mismatch')
        ina = parse_ina_bytes(raw, source=name + '.ina')
        require(len(ina['actions']) == count, 'predecessor strict action count mismatch')
        inas[name] = ina
    runs = []
    for o in parsed['objects'][:prefix['objects']]:
        if runs and runs[-1][2] == o['resource']:
            runs[-1][1] = o['id']
        else:
            runs.append([o['id'], o['id'], o['resource']])
    require(runs == prefix['object_resource_runs'], 'predecessor coverage mismatch')
    for name in {o['resource'] for o in m['objects'] if o['map_id'] == map_id}:
        expected = m['resources'][name]
        require(hashlib.sha256(loaded[f'objects/{name}.ina']).hexdigest() == expected['ina_sha256'],
                'target INA identity mismatch')
        an = parse_an_container(loaded[f'objects/{name}.an'])
        require(an['frame_count'] == expected['an_frame_count'] and not an['marked_seen'] and
                [{k: f[k] for k in ('index', 'kind', 'anchor', 'dimensions')} for f in an['frames']]
                == expected['frames'], 'AN shape mismatch')
    objects, rows = {}, {}
    for source in (o for o in m['objects'] if o['map_id'] == map_id):
        obj = parsed['objects'][source['id']]
        require(dict(map_id=map_id, **obj) == source and
                data[obj['offset']:obj['offset'] + 34] == bytes(obj['raw']), 'complete object record mismatch')
        row = next(r for r in m['outcomes'] if (r['map_id'], r['object_id']) == (map_id, obj['id']))
        projected = projected_object(source, row)
        validate_resolution(projected, row, inas[obj['resource']], row['frame'], False)
        objects[obj['id']], rows[obj['id']] = projected, row
    return dict(diagnostic=sources, objects=objects, rows=rows, source_bytes=loaded)
