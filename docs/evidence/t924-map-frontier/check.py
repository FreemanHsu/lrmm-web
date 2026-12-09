#!/usr/bin/env python3
"""T924 bounded source check; stdout JSON only; no config/cache/network imports."""
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
from build_world import MAPS, parse_map, preview_positions
from ina import resolve
from ina_enabled_projection import load_map_ina
from an_container import parse_an_container
from map_region_assets import decode_static_sct
from research_return_shop_route import RawExt, static_member, GATE_SHA, map_info
DATA = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data')
EXPECTED = ('003', '017', '023', '057', '059', '111', '112', '113', '114', '130')
assert tuple(sorted(MAPS)) == EXPECTED
sha = lambda data: hashlib.sha256(data).hexdigest()
fs = RawExt(Path('/Users/jun/Documents/lrmm/server-test/run/root-read.raw'))
try:
    tables = {name: static_member(fs, name) for name in GATE_SHA}
finally:
    fs.f.close()
gates = tables['s_gate.MYD']
assert len(gates) == 1260 and all(gates[i] == 255 for i in range(0, len(gates), 9))
rows = [[i, *struct.unpack_from('<4H', gates, i + 1)] for i in range(0, len(gates), 9)]
selected = [r for r in rows if (r[1], r[3]) in ((3, 6), (6, 3))]
assert selected == [[36, 3, 102, 6, 103], [72, 6, 103, 3, 102]]
registered = [r for r in rows if f'{r[1]:03}' in MAPS]
frontier = [r for r in registered if f'{r[3]:03}' not in MAPS]
assert sorted({r[3] for r in frontier}) == [6, 14, 160, 161]
raw = (DATA / 'map/006.xmp').read_bytes()
assert sha(raw) == '8ae3ea9986139e147b5ee90ee035f687bf81fa31bb04a3e5ad9a4af3f331063c'
m = parse_map(raw)
sources = {'map/006.xmp': sha(raw)}
old_objects = set()
for map_id in MAPS:
    old_objects.update(o['resource'] for o in parse_map((DATA / f'map/{map_id}.xmp').read_bytes())['objects'])
resources = []
all_textures = set()
for name in sorted({o['resource'] for o in m['objects']}):
    ina_raw = (DATA / f'objects/{name}.ina').read_bytes()
    an_raw = (DATA / f'objects/{name}.an').read_bytes()
    sources[f'objects/{name}.ina'] = sha(ina_raw)
    sources[f'objects/{name}.an'] = sha(an_raw)
    ina = load_map_ina(name, ina_raw, None)
    an = parse_an_container(an_raw)
    assert ina['enabled'] == [1, 0, 0, 0, 0, 0, 0, 0] and not an['marked_seen']
    objects = [o for o in m['objects'] if o['resource'] == name]
    textures = set()
    for o in objects:
        action = next(a for a in ina['actions'] if a['id'] == o['action'])
        idx, flip = resolve(ina, action, action['steps'][o['step']], 0, o['direction'])
        assert 0 <= idx < an['frame_count'] and o['category'] in (0, 1, 2)
        assert an['frames'][idx]['kind'] != 'empty_marker'
        textures.add((idx, flip))
        all_textures.add((name, idx, flip))
    resources.append(dict(name=name, objects=len(objects), frames=an['frame_count'],
        initial_textures=len(textures), marked=False, new_to_registered=name not in old_objects))
tile_path = f"tile/{m['tile_set']}.tile"
tile_raw = (DATA / tile_path).read_bytes()
sources[tile_path] = sha(tile_raw)
tile_count, = struct.unpack_from('<I', tile_raw)
assert all(0 <= idx < tile_count for idx in m['ground'])
sct_raw = (DATA / 'script/map.sct').read_bytes()
sources['script/map.sct'] = sha(sct_raw)
plain = decode_static_sct(sct_raw)
sct_rows = []
offset = 0
for line, row in enumerate(plain.splitlines(keepends=True), 1):
    if row.startswith(b'6\t'):
        sct_rows.append(dict(line=line, offset=offset, hex=row.hex(), text=row.decode('gb18030').strip()))
    offset += len(row)
assert len(sct_rows) == 1 and sct_rows[0]['text'].split('\t')[5] == '0'
tail = m['tail']
count = tail[0]
end = 1 + count * 10
assert len(tail) == end + 1 and tail[end] == 0
regions = [list(struct.unpack_from('<5h', tail, i)) for i in range(1, end, 10)]
assert all(0 <= label <= 255 and 0 <= xmin <= xmax < 256 and 0 <= ymin <= ymax < 256
           for label, xmin, xmax, ymin, ymax in regions)
name_count, = struct.unpack_from('<I', raw, 21 + 256 * 256 * 5)
spec = {k: m[k] for k in ('header_flag', 'width', 'height', 'tile_set', 'second_set', 'tail_offset')}
spec.update(bytes=len(raw), sha256=sha(raw), name_count=name_count, object_count=len(m['objects']),
    region_count=count, tail_sha256=sha(tail), background_byte=tail[end], suffix_bytes=0,
    suffix_sha256=sha(b''), sct_row={k: sct_rows[0][k] for k in ('line', 'offset', 'hex')})
preview = {'label': '马吉利塔西海岸', 'preview': {'purpose': 'offline preview only, not server spawn',
    'selection': 'nearest-center-clear-3x3', 'blocked_mask': 7}}
route_maps = {n: map_info(DATA / f'map/{n}.xmp') for n in ('003', '006', '023')}
references = ['docs/tasks/T601-secondary-map-scope.md', 'docs/research/return-to-ordinary-shop.md',
    'docs/research/t791-next-map-frontier.md', 'docs/tasks/T816-next-map.md',
    'tools/build_world.py', 'tools/map_registered_regions.py', 'tools/map-registered-regions.json',
    'tools/research_return_shop_route.py', 'tools/ina.py', 'tools/ina_enabled_projection.py',
    'tools/an_container.py', 'tools/map_region_assets.py']
print(json.dumps(dict(scope='offline bounded source structure only; not pixel/export/live acceptance',
    base='3e03446a8f9d451e270407588103ecc1bff3a88a', registered=EXPECTED,
    gate_fields=['MYD_offset', 'from_zone_idx', 'from_zone_attr', 'dest_zone_idx', 'dest_zone_layer'],
    gate_source_sha256=GATE_SHA, registered_outgoing=registered, frontier_edges=frontier,
    selected_edges=selected, candidate_outgoing=[r for r in rows if r[1] == 6],
    candidate_manifest_spec=spec, candidate_registry_spec=preview,
    offline_preview=preview_positions(m, preview), ordered_regions=regions,
    candidate_sct=sct_rows[0], source_sha256=sources, resources=resources,
    initial_texture_count=len(all_textures), tile_frame_count=tile_count,
    moving_object_ids=[o['id'] for o in m['objects'] if o['speed']], maps=route_maps,
    references_sha256={p: sha((ROOT / p).read_bytes()) for p in references},
    unverified=['pixel export', 'current deployment', 'entry/movement/return/recovery',
                'entity art/business/combat', 'object animation and Windows timing']), ensure_ascii=False, indent=2))
