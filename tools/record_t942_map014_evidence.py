"""T942 bounded original 014 source/build evidence; only explicit output writes.

Reuses original gate/zone readers and established XMP/INA/AN/reference paths.
No config, network, SQL, game, browser or shared-cache operations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from build_world import MAPS, parse_map, preview_positions
from ina import resolve
from ina_enabled_projection import load_map_ina
from an_container import parse_an_container
from map_region_assets import decode_static_sct
from map_registered_regions import MANIFEST, MANIFEST_SHA256
from research_return_shop_route import RawExt, static_member, GATE_SHA, map_info
from research_basic_shop import lp_fields

REPO = Path(__file__).resolve().parents[1]
PREVIOUS_SHA = '595bad6cc64834da9517e1b1a2a39b5f72a551d78b45adb62297252b7a6d789f'
FRONTIER_SHA = '2a932e3396bb83b243dac37db1e707f437a3d2e5a1561bad96e0e5dc25a68e52'
OLD_IDS = {'003','006','017','023','057','059','111','112','113','114','130'}
ZONE_PINS = {'s_zone.frm':'717849678b3ef89e02b3de7c8885110faf3394aebc905a25aab755b6da1de1bd',
             's_zone.MYD':'f592e11c8f340ad2f2cc6f4d27117d884dba7344c7b80d055d6832ba3b639bb0'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def zone_member(fs, name):
    assert name in ZONE_PINS
    parent = 2
    for part in ('var','lib','mysql','S_Data',name):
        raw, at = fs.content(parent), 0
        while at < len(raw):
            child, length, count, _ = struct.unpack_from('<IHBB',raw,at)
            assert length >= 8 and at+length <= len(raw)
            if child and raw[at+8:at+8+count] == part.encode():
                parent = child
                break
            at += length
        else:
            raise FileNotFoundError(part)
    raw = fs.content(parent)
    assert sha(raw) == ZONE_PINS[name]
    return raw


def inspect(client_root, root_image):
    root = client_root/'data'
    frontier_raw = (REPO/'docs/evidence/t924-map-frontier/source.json').read_bytes()
    assert sha(frontier_raw) == FRONTIER_SHA
    frontier = json.loads(frontier_raw)
    raw = (root/'map/014.xmp').read_bytes()
    assert sha(raw) == '0723fbcebff7dd7c730c648ceee3fcc74aad0025da49fec6e4a2e16bcb96b04c'
    original = parse_map(raw)
    assert (original['header_flag'],original['width'],original['height'],original['tile_set'],original['second_set']) == (0,256,256,9,4)
    sources = {'map/014.xmp':sha(raw)}
    resources, textures = [], set()
    for name in sorted({o['resource'] for o in original['objects']}):
        ina_raw = (root/f'objects/{name}.ina').read_bytes()
        an_raw = (root/f'objects/{name}.an').read_bytes()
        sources[f'objects/{name}.ina'],sources[f'objects/{name}.an'] = sha(ina_raw),sha(an_raw)
        ina, an = load_map_ina(name,ina_raw,None),parse_an_container(an_raw)
        assert ina['enabled'] == [1,0,0,0,0,0,0,0] and not an['marked_seen']
        objects = [o for o in original['objects'] if o['resource'] == name]
        refs = set()
        for o in objects:
            action = next(a for a in ina['actions'] if a['id'] == o['action'])
            index,mirror = resolve(ina,action,action['steps'][o['step']],0,o['direction'])
            assert 0 <= index < an['frame_count'] and o['category'] in (0,1,2)
            assert an['frames'][index]['kind'] != 'empty_marker'
            refs.add((index,mirror));textures.add((name,index,mirror))
        resources.append(dict(name=name,objects=len(objects),frames=an['frame_count'],initial_textures=len(refs),marked=False,enabled=ina['enabled']))
    tile_raw = (root/'tile/9.tile').read_bytes()
    sources['tile/9.tile'] = sha(tile_raw)
    tile_count, = struct.unpack_from('<I',tile_raw)
    assert all(0 <= i < tile_count for i in original['ground'])
    sct_raw = (root/'script/map.sct').read_bytes()
    sources['script/map.sct'] = sha(sct_raw)
    rows, offset = [],0
    for line,row in enumerate(decode_static_sct(sct_raw).splitlines(keepends=True),1):
        if row.startswith(b'14\t'):
            rows.append(dict(line=line,offset=offset,hex=row.hex(),text=row.decode('gb18030').strip()))
        offset += len(row)
    assert len(rows) == 1 and rows[0]['text'].split('\t')[5] == '0'
    label = rows[0]['text'].split('\t')[1]
    tail = original['tail']; count = tail[0]; end = 1+count*10
    assert len(tail) == end+1 and tail[end] == 0
    regions = [dict(zip(('label','xmin','xmax','ymin','ymax'),struct.unpack_from('<5h',tail,p))) for p in range(1,end,10)]
    assert all(0 <= r['label'] <= 255 and 0 <= r['xmin'] <= r['xmax'] < 256 and 0 <= r['ymin'] <= r['ymax'] < 256 for r in regions)
    spec = {k:original[k] for k in ('header_flag','width','height','tile_set','second_set','tail_offset')}
    spec.update(bytes=len(raw),sha256=sha(raw),name_count=struct.unpack_from('<I',raw,327701)[0],object_count=len(original['objects']),region_count=count,tail_sha256=sha(tail),background_byte=0,suffix_bytes=0,suffix_sha256=sha(b''),sct_row={k:rows[0][k] for k in ('line','offset','hex')})
    registry = dict(label=label,preview=dict(purpose='offline preview only, not server spawn',selection='nearest-center-clear-3x3',blocked_mask=7))
    fs = RawExt(root_image)
    try:
        gate_tables = {n:static_member(fs,n) for n in GATE_SHA}
        zone_tables = {n:zone_member(fs,n) for n in ZONE_PINS}
    finally:
        fs.f.close()
    gates = gate_tables['s_gate.MYD']
    assert len(gates) == 1260 and all(gates[i] == 255 for i in range(0,len(gates),9))
    gate_rows = [[i,*struct.unpack_from('<4H',gates,i+1)] for i in range(0,len(gates),9)]
    related = [r for r in gate_rows if 14 in (r[1],r[3])]
    assert related == [[81,14,101,25,103],[90,14,102,23,103],[99,14,103,23,102],[189,23,102,14,103],[198,23,103,14,102],[234,25,103,14,101]]
    assert [r for r in frontier['frontier_edges'] if r[3] == 14] == related[3:5]
    zone_old = json.loads((REPO/'docs/evidence/t924-map-frontier/zone-fields.json').read_bytes())
    columns = zone_old['columns']
    field_bytes = b'\xff'.join(x.encode() for x in columns)+b'\xff'
    assert zone_tables['s_zone.frm'][13302:13302+len(field_bytes)] == field_bytes
    name_bytes = label.encode()
    prefix = b'\x0214'+bytes([len(name_bytes)])+name_bytes
    zone = zone_tables['s_zone.MYD']
    assert zone.count(prefix) == 1
    start = zone.index(prefix); at = start
    assert start == 971
    for _ in columns:
        at += 1+zone[at]
    payload = zone[start:at]
    zone_rows = [dict(offset=start,hex=payload.hex(),fields=dict(zip(columns,lp_fields(payload,20))))]
    old = next(r for r in zone_old['rows'] if r['fields']['idx'] == '23')
    assert zone[old['offset']:old['offset']+len(bytes.fromhex(old['hex']))] == bytes.fromhex(old['hex'])
    zone_rows.append(old)
    return dict(scope='bounded original source only; not current deployment or live acceptance',
        t924_frontier_sha256=FRONTIER_SHA,source=spec,label=label,registry=registry,
        source_sha256=sources,resources=resources,textures=len(textures),actual_resources=[r['name'] for r in resources],
        ground_frame_count=tile_count,preview=preview_positions(original,registry),
        ordered_regions=regions,tail_hex=tail.hex(),animated_objects=[o['id'] for o in original['objects'] if o['speed']],
        gate_source_sha256=GATE_SHA,gate_fields=frontier['gate_fields'],gate_rows=related,
        preferred_gate_rows=[related[2],related[3]],secondary_gate_rows=[related[1],related[4]],
        route_maps={mid:map_info(root/f'map/{mid}.xmp') for mid in ('014','023')},
        zone_source_sha256=ZONE_PINS,zone_columns=columns,zone_rows=zone_rows,
        semantic_boundary='Fixed original zone payloads/column names only; no new entry predicates or full active-row inventory')


def record(output, client_root, root_image):
    evidence = inspect(client_root,root_image)
    before = (output/'before/map-registered-regions.json').read_bytes()
    previous = json.loads(before)
    assert sha(before) == PREVIOUS_SHA and set(previous['maps']) == OLD_IDS
    manifest = json.loads(MANIFEST.read_bytes())
    assert sha(MANIFEST.read_bytes()) == MANIFEST_SHA256
    assert set(manifest['maps']) == OLD_IDS|{'014'}
    assert all(manifest['maps'][mid] == spec for mid,spec in previous['maps'].items())
    assert manifest['maps']['014'] == evidence['source']
    previews = json.loads((output/'before/map-preview-specs.json').read_bytes())
    assert set(previews) == OLD_IDS and all(MAPS[mid] == spec for mid,spec in previews.items())
    assert MAPS['014'] == evidence['registry']
    folder = output/'after/maps/014'
    assert {p.name for p in folder.iterdir()} == {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'}
    report = json.loads((folder/'world-validation.json').read_bytes())
    world = json.loads((folder/'world.json').read_bytes())
    assert report['source_sha256'] == evidence['source_sha256']
    assert report['region_metadata']['ordered_regions'] == evidence['ordered_regions']
    assert len(world['textures']) == evidence['textures']
    evidence.update(scope='T942 isolated original 014 build; pixel/grid/reference tests reported separately; no live acceptance',
        manifest_sha256=MANIFEST_SHA256,previous_manifest_sha256=sha(before),old_map_specs=previous['maps'],old_map_previews=previews,
        flags=report['flags'],output_sha256={p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir())},
        unverified=['Browser appearance and real entry/movement/return/recovery','Secondary 023 route and unregistered025','NPC/monster appearance and business/combat','Map object animation, dynamic collision and Windows display/timing'])
    return evidence


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    parser.add_argument('--root-image',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--evidence',type=Path,required=True)
    args = parser.parse_args()
    result = record(args.output_dir,args.client_root,args.root_image) if args.output_dir else inspect(args.client_root,args.root_image)
    args.evidence.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
