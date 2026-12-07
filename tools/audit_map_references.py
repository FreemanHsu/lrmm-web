"""Read-only XMP dependency inventory. No configuration, images, or network.

The independent XMP envelope reader continues inventory after parse_map rejects a
resource name; its candidate dependencies do NOT extend the renderer's support.
AN/tile readers inspect container bounds only, not RLE pixels or native behavior.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct

from build_world import MAPS, parse_map, xsr_resource
from ina import resolve
from ina_enabled_projection import PROFILE, load_map_ina, validate_profile
from an_container import ANContainerError, parse_an_container
import map_initial_reference as initial_reference


class AuditError(ValueError):
    pass


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, size):
        if size < 0 or size > len(self.data) - self.pos:
            raise AuditError(f'truncated at {self.pos}, need {size}')
        result = self.data[self.pos:self.pos + size]
        self.pos += size
        return result

    def unpack(self, fmt):
        return struct.unpack(fmt, self.take(struct.calcsize(fmt)))

    def end(self):
        if self.pos != len(self.data):
            raise AuditError(f'unexpected container tail: {len(self.data) - self.pos}')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def container(data, kind):
    """Extract every AN/tile frame boundary without allocating decoded pixels."""
    if kind == 'an':
        try:
            result = parse_an_container(data)
        except ANContainerError as exc:
            raise AuditError(str(exc)) from exc
        for frame in result['frames']:
            frame['empty'] = frame['kind'] == 'empty_marker'
        result['renderer_profile'] = ('marked_requires_placement_validation' if result['marked_seen'] else 'ordinary')
        result['validation'] = 'container boundaries only; RLE/pixels not validated'
        return result
    if kind != 'tile':
        raise AuditError('unknown container kind')
    r = Reader(data)
    count, = r.unpack('<I')
    if count > (len(data) - 4) // 4:
        raise AuditError('frame count exceeds remaining container bytes')
    frames = []
    for index in range(count):
        offset = r.pos
        size, = r.unpack('<I')
        frame = dict(index=index, offset=offset)
        frame.update(payload_offset=r.pos, payload_bytes=size)
        r.take(size)
        frames.append(frame)
    r.end()
    return dict(frame_count=count, frames=frames, validation='container boundaries only; RLE/pixels not validated')


def xmp_envelope(data):
    """Read counts before allocation; preserve unsupported names and raw header."""
    r = Reader(data)
    flag, z1, z2, width, height, tile, second = r.unpack('<B4I2H')
    header = dict(flag=flag, reserved=[z1, z2], width=width, height=height,
                  tile_set=tile, secondary_set=second)
    if not (0 < width <= 256 and 0 < height <= 256) or width % 2 or height % 2:
        raise AuditError('unsupported XMP dimensions')
    cells = list(struct.iter_unpack('<BHH', r.take(width * height * 5)))
    count, = r.unpack('<I')
    names = [part[0].split(b'\0')[0].decode('ascii', errors='backslashreplace')
             for part in struct.iter_unpack('<16s', r.take(count * 16))]
    count, = r.unpack('<I')
    records = r.take(count * 34)
    objects = []
    for index in range(count):
        raw = records[index * 34:(index + 1) * 34]
        ref, = struct.unpack_from('<I', raw, 5)
        action, step, speed = struct.unpack_from('<HHH', raw, 19)
        objects.append(dict(id=index, name_index=ref, name=names[ref] if ref < len(names) else None,
                            action=action, step=step, speed=speed, direction=0,
                            category=raw[30], fade=raw[33], file_visible=raw[28]))
    return dict(header=header, names=names, objects=objects, cells=cells,
                ground=[cells[(x * 2 + 1) * height + y * 2 + 1][2]
                        for x in range(width // 2) for y in range(height // 2)],
                tail_offset=r.pos, tail=data[r.pos:])


def candidate(name):
    if name is None:
        return None, 'name_index_out_of_bounds'
    try:
        resource = xsr_resource(name)
    except ValueError:
        return None, 'unsupported_resource_name'
    return resource, 'native_type8_decimal_mapping'


class Auditor:
    def __init__(self, root, *, ina_profile=None, reference_profile=None):
        validate_profile(ina_profile)
        initial_reference.validate_profile(reference_profile)
        self.reference_profile = reference_profile
        self.ina_profile = ina_profile
        self.root = Path(root).resolve()
        self.files = {}
        self.resources = {}
        self.containers = {}
        self.animations = {}

    def read(self, relative, *, refresh=False):
        if relative in self.files and not refresh:
            return self.files[relative], None
        path = self.root / relative
        entry = dict(path=relative)
        self.files[relative] = entry
        # Never follow a resource symlink into config or another directory.
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p != self.root and self.root in p.parents):
            entry['status'] = 'symlink_rejected'
            return entry, None
        if not path.is_file():
            entry['status'] = 'missing'
            return entry, None
        try:
            data = path.read_bytes()
        except OSError as exc:
            entry.update(status='read_error', error=type(exc).__name__)
            return entry, None
        entry.update(status='present', bytes=len(data), sha256=digest(data))
        return entry, data

    def get_container(self, relative, kind):
        if relative in self.containers:
            return self.containers[relative]
        file, data = self.read(relative)
        result = dict(path=relative, status=file['status'])
        if data is not None:
            try:
                result.update(container(data, kind), status='container_valid')
            except (ValueError, struct.error) as exc:
                result.update(status='parse_failure', error=str(exc))
        self.containers[relative] = result
        return result

    def resource(self, name):
        if name in self.resources:
            return self.resources[name]
        path = f'objects/{name}.ina'
        file, data = self.read(path)
        result = dict(ina=path, status=file['status'], issues=[], actions=[])
        self.resources[name] = result
        # Existing exporter always chooses this AN, even when INA differs.
        result['exporter_an'] = self.get_container(f'objects/{name}.an', 'an')['path']
        if data is None:
            return result
        try:
            an_data = b''
            if self.ina_profile == PROFILE and name == 'ob138':
                _, an_data = self.read(f'objects/{name}.an', refresh=True)
                if an_data is None:
                    raise AuditError('ob138 projection AN source unavailable')
            ina = load_map_ina(name, data, an_data, profile=self.ina_profile, source=path)
        except (ValueError, struct.error) as exc:
            result.update(status='parse_failure', error=str(exc))
            return result
        self.animations[name] = ina
        status = 'compat_enabled_projection' if 'projection' in ina else 'parsed'
        if 'projection' in ina:
            result['projection'] = ina['projection']
        result.update(status=status, enabled=ina['enabled'], names=ina['names'],
                      directions=ina['directions'], banks=ina['banks'], strides=ina['strides'])
        layers = [i for i, value in enumerate(ina['enabled']) if value]
        if ina['enabled'] != [1, 0, 0, 0, 0, 0, 0, 0]:
            result['issues'].append('unsupported_layer_configuration')
        layer_paths = {}
        for layer in layers:
            an_name = ina['names'][layer]
            if not re.fullmatch(r'[A-Za-z0-9_-]+', an_name):
                result['issues'].append(f'unsafe_or_unsupported_layer_name:{layer}')
                continue
            layer_paths[layer] = f'objects/{an_name}.an'
            self.get_container(layer_paths[layer], 'an')
            if self.containers[layer_paths[layer]].get('marked_seen'):
                result['issues'].append('marked_requires_placement_validation')
            if layer == 0 and an_name != name:
                result['issues'].append('ina_name_differs_from_exporter_an')
        result['layer_an'] = layer_paths
        ids = Counter(action['id'] for action in ina['actions'])
        if any(count > 1 for count in ids.values()):
            result['issues'].append('duplicate_action_ids')
        for action in ina['actions']:
            references = []
            for step_index, step in enumerate(action['steps']):
                row = dict(step=step_index, events=step['events'], layers=[])
                for layer in layers:
                    rec = step['layers'][layer]
                    refs = []
                    for direction in range(ina['directions']):
                        try:
                            frame, mirror = resolve(ina, action, step, layer, direction)
                            target = self.containers.get(layer_paths.get(layer), {})
                            valid = (0 <= frame < target['frame_count']) if target.get('status') == 'container_valid' else None
                            refs.append(dict(frame=frame, mirror=mirror, in_bounds=valid))
                        except (ValueError, IndexError) as exc:
                            refs.append(dict(error=str(exc), in_bounds=False))
                    row['layers'].append(dict(layer=layer, raw_frame=rec['frame'], rotation=rec['rotation'],
                                               flags=rec['flags'], auxiliary=rec['raw_aux'], order=rec['order'],
                                               directions=refs))
                references.append(row)
            result['actions'].append(dict(id=action['id'], direction_offsets=action['direction_offsets'], steps=references))
        result['invalid_frame_references'] = sum(ref['in_bounds'] is False for a in result['actions']
            for s in a['steps'] for l in s['layers'] for ref in l['directions'])
        result['unresolved_frame_references'] = sum(ref['in_bounds'] is None for a in result['actions']
            for s in a['steps'] for l in s['layers'] for ref in l['directions'])
        result['mechanisms'] = dict(animated=any(len(a['steps']) > 1 for a in ina['actions']),
            nonzero_events=sum(any(s['events']) for a in ina['actions'] for s in a['steps']),
            nonzero_layer_flags=sum(bool(l['flags']) for a in ina['actions'] for s in a['steps'] for l in s['layers']),
            nonzero_layer_auxiliary=sum(any(l['raw_aux']) for a in ina['actions'] for s in a['steps'] for l in s['layers']))
        if 'projection' in ina:
            result['mechanisms']['scope'] = 'enabled projection only; disabled fields omitted'
        return result

    def map(self, path):
        relative = 'map/' + path.name
        file, data = self.read(relative)
        result = dict(path=relative, map_id=path.stem, source=file,
                      export_status='registered_export' if path.stem in MAPS else 'not_registered',
                      export_evidence='build_world.MAPS only; generated cache not inspected', issues=[])
        if data is None:
            result['status'] = file['status']
            return result
        if len(data) >= 21:
            values = struct.unpack_from('<B4I2H', data)
            result['header'] = dict(zip(('flag', 'reserved_1', 'reserved_2', 'width', 'height', 'tile_set', 'secondary_set'), values))
        try:
            m = xmp_envelope(data)
        except (ValueError, struct.error) as exc:
            result.update(status='envelope_failure', error=str(exc))
            result['renderer_parser'] = dict(status='not_attempted_invalid_envelope')
            return result
        try:
            parse_map(data)
            result['renderer_parser'] = dict(status='parsed')
        except (ValueError, struct.error, IndexError) as exc:
            result['renderer_parser'] = dict(status='parse_failure', error=str(exc))
        result.update(status='inventoried', name_table=m['names'], object_count=len(m['objects']),
                      tail=dict(offset=m['tail_offset'], bytes=len(m['tail']), sha256=digest(m['tail']),
                                prefix_hex=m['tail'][:32].hex()),
                      flags=dict(sorted(Counter(c[0] for c in m['cells']).items())),
                      metadata=dict(sorted(Counter(c[1] for c in m['cells']).items())))
        header = m['header']
        tile = self.get_container(f"tile/{header['tile_set']}.tile", 'tile')
        refs = Counter(m['ground'])
        result['ground'] = dict(container=tile['path'], references=dict(sorted(refs.items())),
            invalid_refs=sorted(i for i in refs if not 0 <= i < tile['frame_count']) if tile['status'] == 'container_valid' else None)
        # No evidence establishes secondary-set resource naming or its rendering semantics.
        result['secondary_set'] = dict(value=header['secondary_set'], status='unsupported_semantics' if header['secondary_set'] else 'zero')
        if header['secondary_set']:
            result['issues'].append('secondary_set_unresolved')
        if m['tail']:
            result['issues'].append('unparsed_xmp_tail')
        if header['flag'] not in (0, 3):
            result['issues'].append('unsupported_header_flag')
        groups = defaultdict(list)
        for obj in m['objects']:
            groups[(obj['name_index'], obj['action'], obj['step'], obj['direction'])].append(obj['id'])
        used_names = Counter(o['name_index'] for o in m['objects'])
        result['declared_resources'] = []
        for index, name in enumerate(m['names']):
            resource, mapping = candidate(name)
            result['declared_resources'].append(dict(index=index, name=name, resource=resource,
                mapping=mapping, object_references=used_names[index]))
            if resource:
                self.resource(resource)
        result['objects'] = []
        for (name_index, action_id, step_index, direction), ids in sorted(groups.items()):
            name = m['names'][name_index] if name_index < len(m['names']) else None
            resource, mapping = candidate(name)
            group = dict(name_index=name_index, name=name, resource=resource, mapping=mapping,
                         action=action_id, step=step_index, direction=direction, object_ids=ids)
            if resource:
                res = self.resource(resource)
                matches = [a for a in res['actions'] if a['id'] == action_id]
                if not matches:
                    group['status'] = 'missing_action' if res['status'] in ('parsed', 'compat_enabled_projection') else 'ina_unavailable'
                elif len(matches) != 1:
                    group['status'] = 'ambiguous_action'
                elif step_index >= len(matches[0]['steps']):
                    group['status'] = 'step_out_of_bounds'
                else:
                    layers = matches[0]['steps'][step_index]['layers']
                    group['initial_frames'] = [dict(layer=l['layer'], **l['directions'][direction]) for l in layers]
                    group['status'] = 'references_in_bounds' if layers and all(x['in_bounds'] is True for x in group['initial_frames']) else 'invalid_or_unresolved_frames'
                    if group['status'] == 'references_in_bounds' and res['status'] == 'compat_enabled_projection':
                        group['status'] = 'compat_enabled_references_in_bounds'
                        group['profile'] = res['projection']['profile']
            else:
                group['status'] = mapping
            result['objects'].append(group)
        if self.reference_profile is not None and path.stem in initial_reference.TARGET_MAPS:
            def read_reference(relative):
                return self.read(relative, refresh=True)[1]
            try:
                projected = initial_reference.prepare(path.stem, data, parse_map(data),
                    read_reference, profile=self.reference_profile)
                if projected:
                    result['initial_reference_projection'] = dict(projected['diagnostic'],
                        status='compat_initial_reference_projection',
                        objects=list(projected['rows'].values()))
            except (ValueError, struct.error, IndexError) as exc:
                result['initial_reference_projection'] = dict(profile=self.reference_profile,
                    status='projection_rejected', error=str(exc))
        result['mechanisms'] = dict(categories=dict(sorted(Counter(o['category'] for o in m['objects']).items())),
            fade_values=dict(sorted(Counter(o['fade'] for o in m['objects']).items())),
            speed_values=dict(sorted(Counter(o['speed'] for o in m['objects']).items())),
            file_visibility=dict(sorted(Counter(o['file_visible'] for o in m['objects']).items())),
            nonzero_initial_steps=sum(o['step'] != 0 for o in m['objects']),
            unknown_collision_flag_cells=sum(bool(c[0] & ~7) for c in m['cells']))
        if any(o['category'] not in (0, 1, 2) for o in m['objects']):
            result['issues'].append('unsupported_draw_category')
        return result

    def run(self):
        folder = self.root / 'map'
        if not folder.is_dir() or folder.is_symlink():
            raise AuditError('map directory missing or symlinked')
        maps = [self.map(path) for path in sorted(folder.iterdir(), key=lambda p: p.name)
                if path.suffix.lower() == '.xmp']
        if not maps:
            raise AuditError('no map/*.xmp entries')
        summary = dict(map_count=len(maps), map_status=dict(Counter(m['status'] for m in maps)),
            renderer_parser=dict(Counter(m.get('renderer_parser', {}).get('status', 'unavailable') for m in maps)),
            registered_maps=[m['map_id'] for m in maps if m['export_status'] == 'registered_export'],
            unregistered_maps=[m['map_id'] for m in maps if m['export_status'] == 'not_registered'],
            file_status=dict(Counter(f['status'] for f in self.files.values())),
            container_status=dict(Counter(c['status'] for c in self.containers.values())),
            ina_status=dict(Counter(r['status'] for r in self.resources.values())))
        inventoried = [m for m in maps if m['status'] == 'inventoried']
        summary.update(object_count=sum(m['object_count'] for m in inventoried),
            initial_reference_groups=dict(Counter(g['status'] for m in inventoried for g in m['objects'])),
            nonzero_secondary_set_maps=sum(bool(m['secondary_set']['value']) for m in inventoried),
            unparsed_tail_maps=sum(bool(m['tail']['bytes']) for m in inventoried))
        if self.reference_profile is not None:
            summary['initial_reference_projection'] = dict(Counter(
                m['initial_reference_projection']['status'] for m in inventoried
                if 'initial_reference_projection' in m))
        candidates = []
        for m in inventoried:
            resources = {g['resource'] for g in m['objects'] if g['resource']}
            if (m['export_status'] == 'not_registered' and m['renderer_parser']['status'] == 'parsed'
                    and not m['secondary_set']['value'] and m['ground']['invalid_refs'] == []
                    and all(g['status'] == 'references_in_bounds' for g in m['objects'])
                    and all(not self.resources[r]['issues'] and not self.resources[r].get('invalid_frame_references')
                            and not self.resources[r].get('unresolved_frame_references') for r in resources)):
                candidates.append(dict(map_id=m['map_id'], objects=m['object_count'],
                    object_resources=len(resources), unresolved_tail_bytes=m['tail']['bytes']))
        summary['offline_research_candidates'] = sorted(candidates, key=lambda c: (c['objects'], c['map_id']))
        return dict(schema_version=1, scope='offline client resource inventory; not server activation, entry, collision inference, pixel, or runtime validation',
            limitations=['Registered export means MAPS membership; no generated cache validation.',
                'mo/ob ASCII decimal .xsr names use the T283 reviewed native type-8 mapping; other spellings remain unsupported.',
                'Secondary set and XMP tail semantics unresolved; zero issues is not rendering acceptance.',
                ('Every enabled INA layer/action/step/direction is resolved; disabled layers retained only in mechanism counts.'
                 if self.ina_profile is None else
                 'Explicit ob138 profile resolves only source-backed enabled records; disabled fields omitted, source remains incomplete. Other INA parsing stays strict.'),
                'Out-of-bounds/resolve failures across all INA directions are not necessarily map initial-state failures; negative frames may be unverified sentinels.',
                'Offline research candidates are ranked by object count; unresolved tails still block full mechanism acceptance.',
                'AN/tile payloads checked for bounds, not RLE validity or pixel dimensions.',
                'T286 renders four pinned marked sources; this inventory checks only container bounds and leaves marked placement validation to build_world.',
                'Map object direction is the existing loader interpretation (zero). Animation playback/events/fade/dynamic collision not implemented here.'],
            summary=summary, maps=maps, resources=dict(sorted(self.resources.items())),
            containers=dict(sorted(self.containers.items())), files=dict(sorted(self.files.items())))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-root', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, help='new JSON file outside source tree; never overwritten')
    parser.add_argument('--ina-profile', choices=[PROFILE])
    parser.add_argument('--reference-profile', choices=[initial_reference.PROFILE])
    args = parser.parse_args(argv)
    root = args.data_root.resolve()
    output = args.output.resolve()
    if output == root or root in output.parents or args.output.is_symlink():
        parser.error('output must be outside read-only source tree and not a symlink')
    if output.exists():
        parser.error('output already exists')
    report = Auditor(root, ina_profile=args.ina_profile, reference_profile=args.reference_profile).run()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        stream.write('\n')
    print(json.dumps(report['summary'], ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()
