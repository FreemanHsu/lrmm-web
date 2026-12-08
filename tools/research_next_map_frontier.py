#!/usr/bin/env python3
"""T791 bounded read-only gate/frontier evidence; emits JSON to stdout only.

No game, SQL, configuration, cache, pixel export, or network access. Reuses the
existing pinned gate reader and production XMP/INA/AN container parsers.
"""
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from an_container import parse_an_container
from build_world import parse_map
from ina import resolve
from ina_enabled_projection import load_map_ina
from map_region_assets import decode_static_sct
from research_return_shop_route import GATE_SHA, RawExt, map_info, static_member

DATA = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data')
REGISTERED = (3, 17, 23, 57, 59, 111, 112, 130)
MAP_SHA = 'a5667058ede019516293f4f4c1d20aaf5a27691e9f5b54abe0595a4137d316bd'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    fs = RawExt(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
    try:
        tables = {name: static_member(fs, name) for name in GATE_SHA}
    finally:
        fs.f.close()
    gates = tables['s_gate.MYD']
    assert len(gates) == 1260 and all(gates[i] == 255 for i in range(0, len(gates), 9))
    rows = [[i, *struct.unpack_from('<4H', gates, i + 1)] for i in range(0, len(gates), 9)]
    selected = [row for row in rows if (row[1], row[3]) in ((111, 113), (113, 111))]
    assert selected == [[891, 111, 151, 113, 151], [909, 113, 151, 111, 151]]
    raw = (DATA / 'map/113.xmp').read_bytes()
    assert sha(raw) == MAP_SHA
    parsed = parse_map(raw)
    sources = {'map/113.xmp': sha(raw)}
    resources = []
    all_textures = set()
    for name in sorted({obj['resource'] for obj in parsed['objects']}):
        ina_raw = (DATA / f'objects/{name}.ina').read_bytes()
        an_raw = (DATA / f'objects/{name}.an').read_bytes()
        sources[f'objects/{name}.ina'] = sha(ina_raw)
        sources[f'objects/{name}.an'] = sha(an_raw)
        ina = load_map_ina(name, ina_raw, None)
        an = parse_an_container(an_raw)
        assert ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0] and not an['marked_seen']
        objects = [obj for obj in parsed['objects'] if obj['resource'] == name]
        textures = set()
        for obj in objects:
            action = next(action for action in ina['actions'] if action['id'] == obj['action'])
            idx, flip = resolve(ina, action, action['steps'][obj['step']], 0, obj['direction'])
            assert 0 <= idx < an['frame_count'] and obj['category'] in (0, 1, 2)
            textures.add((idx, flip))
            all_textures.add((name, idx, flip))
        resources.append(dict(name=name, objects=len(objects), frames=an['frame_count'],
                              initial_textures=len(textures), marked=False,
                              empty_initial_frames=sorted({idx for idx, _ in textures
                                  if an['frames'][idx]['kind'] == 'empty_marker'})))
    # Tile header/range check only. Full RLE/pixel validation belongs to export.
    tile_path = f"tile/{parsed['tile_set']}.tile"
    tile_raw = (DATA / tile_path).read_bytes()
    sources[tile_path] = sha(tile_raw)
    tile_count, = struct.unpack_from('<I', tile_raw)
    assert all(0 <= idx < tile_count for idx in parsed['ground'])
    sct = (DATA / 'script/map.sct').read_bytes()
    sources['script/map.sct'] = sha(sct)
    plain = decode_static_sct(sct)
    offset = 0
    sct_rows = []
    for line, row in enumerate(plain.splitlines(keepends=True), 1):
        if row.startswith(b'113\t'):
            sct_rows.append(dict(line=line, offset=offset, hex=row.hex(), text=row.decode('gb18030').strip()))
        offset += len(row)
    assert len(sct_rows) == 1
    assert sct_rows[0]['text'].split('\t')[5] == '0'
    tail = parsed['tail']
    count = tail[0]
    end = 1 + count * 10
    assert len(tail) == end + 1 and tail[end] == 0
    regions = [list(struct.unpack_from('<5h', tail, i)) for i in range(1, end, 10)]
    assert all(0 <= label <= 255 and 0 <= xmin <= xmax < 256 and 0 <= ymin <= ymax < 256
               for label, xmin, xmax, ymin, ymax in regions)
    name_count, = struct.unpack_from('<I', raw, 21 + 256 * 256 * 5)
    spec = {key: parsed[key] for key in ('header_flag', 'width', 'height', 'tile_set', 'second_set', 'tail_offset')}
    spec.update(bytes=len(raw), sha256=sha(raw), name_count=name_count,
                object_count=len(parsed['objects']), region_count=count, tail_sha256=sha(tail),
                background_byte=tail[end], suffix_bytes=0, suffix_sha256=sha(b''),
                sct_row={key: sct_rows[0][key] for key in ('line', 'offset', 'hex')})
    registered_objects = set()
    for map_id in REGISTERED:
        original = parse_map((DATA / f'map/{map_id:03}.xmp').read_bytes())
        registered_objects.update(obj['resource'] for obj in original['objects'])
    print(json.dumps(dict(scope='offline original sources; structural feasibility, not live acceptance or pixel validation',
        gate_source_sha256=GATE_SHA,
        gate_fields=['MYD_offset', 'from_zone_idx', 'from_zone_attr', 'dest_zone_idx', 'dest_zone_layer'],
        registered_outgoing={f'{map_id:03}': [row for row in rows if row[1] == map_id] for map_id in REGISTERED},
        selected_edges=selected, candidate_outgoing=[row for row in rows if row[1] == 113],
        map113_manifest_spec=spec, ordered_regions=regions, source_sha256=sources,
        map113_sct=sct_rows[0], tile_frame_count=tile_count, initial_texture_count=len(all_textures),
        resources=resources, resources_not_used_by_registered_maps=sorted({r['name'] for r in resources} - registered_objects),
        maps={map_id: map_info(DATA / f'map/{map_id}.xmp') for map_id in ('111', '113')},
        unresolved=['full tile/AN pixel export', 'actual B0/B1/66 and movement', 'refresh/recovery',
                    '113 NPC/monster coverage and original dynamic object timing']), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
