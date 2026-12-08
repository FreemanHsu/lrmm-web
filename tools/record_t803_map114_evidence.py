"""T803 bounded original-map evidence; isolated output only, no live access."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from build_world import MAPS, parse_map, preview_positions
from map_registered_regions import MANIFEST, MANIFEST_SHA256
from map_region_assets import decode_static_sct
from research_return_shop_route import GATE_SHA, RawExt, static_member, map_info
from an_container import parse_an_container
from ina_enabled_projection import load_map_ina
from ina import resolve

PREVIOUS = '78df501bd827d9c975986758ab93d2ef84609f37b7fcb7445dc3839eaf7d8a17'
HISTORY = '1e253a9eeb8c865628a45cf8f658470f9a10e08861c44bf3a1503947ff3d53bc'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def inspect(root, history_path, image):
    raw = (root/'map/114.xmp').read_bytes()
    assert sha(raw) == '6b75af803f470f9d5793a24a47afa67533eaaa53b4424f4ff904b288acb205fd'
    original = parse_map(raw)
    assert (original['header_flag'], original['width'], original['height'], original['tile_set'], original['second_set']) == (0,256,256,12,0)
    tail = original['tail']; end = 1 + 10*tail[0]
    assert len(tail) == end+1 and tail[end] == 0
    sct = (root/'script/map.sct').read_bytes()
    rows=[]; offset=0
    for line,row in enumerate(decode_static_sct(sct).splitlines(keepends=True),1):
        if row.startswith(b'114\t'): rows.append(dict(line=line,offset=offset,hex=row.hex()))
        offset += len(row)
    assert len(rows)==1
    label=bytes.fromhex(rows[0]['hex']).decode('gb18030').split('\t')[1]
    spec={k:original[k] for k in ('header_flag','width','height','tile_set','second_set','tail_offset')}
    spec.update(bytes=len(raw),sha256=sha(raw),name_count=struct.unpack_from('<I',raw,327701)[0],object_count=len(original['objects']),region_count=tail[0],tail_sha256=sha(tail),background_byte=tail[end],suffix_bytes=0,suffix_sha256=sha(b''),sct_row=rows[0])
    sources={'map/114.xmp':sha(raw),'script/map.sct':sha(sct)}
    resources=[]; textures=set()
    for name in sorted({o['resource'] for o in original['objects']}):
        ina_raw=(root/f'objects/{name}.ina').read_bytes(); an_raw=(root/f'objects/{name}.an').read_bytes()
        sources[f'objects/{name}.ina']=sha(ina_raw);sources[f'objects/{name}.an']=sha(an_raw)
        ina=load_map_ina(name,ina_raw,None);an=parse_an_container(an_raw)
        assert ina['enabled']==[1,0,0,0,0,0,0,0] and not an['marked_seen']
        selected=[o for o in original['objects'] if o['resource']==name]; refs=set()
        for obj in selected:
            action=next(a for a in ina['actions'] if a['id']==obj['action'])
            idx,flip=resolve(ina,action,action['steps'][obj['step']],0,obj['direction'])
            assert 0<=idx<an['frame_count'] and obj['category'] in (0,1,2)
            assert an['frames'][idx]['kind']!='empty_marker'
            refs.add((idx,flip));textures.add((name,idx,flip))
        resources.append(dict(name=name,objects=len(selected),frames=an['frame_count'],initial_textures=len(refs)))
    tile=(root/'tile/12.tile').read_bytes();sources['tile/12.tile']=sha(tile)
    tile_count=struct.unpack_from('<I',tile)[0]
    assert all(0<=idx<tile_count for idx in original['ground'])
    fs=RawExt(image)
    try: tables={name:static_member(fs,name) for name in GATE_SHA}
    finally: fs.f.close()
    gates=tables['s_gate.MYD']
    assert len(gates)==1260 and all(gates[i]==255 for i in range(0,len(gates),9))
    selected=[[i,*struct.unpack_from('<4H',gates,i+1)] for i in range(0,len(gates),9) if struct.unpack_from('<H',gates,i+1)[0] in (113,114)]
    assert selected==[[909,113,151,111,151],[918,113,152,114,101],[927,114,101,113,152]]
    history_raw=history_path.read_bytes();assert sha(history_raw)==HISTORY
    history=json.loads(history_raw)
    assert [1,113,152,114,101,0] in history['rows'] and [1,114,101,113,152,0] in history['rows']
    return dict(source=spec,label=label,source_sha256=sources,resources=resources,
        actual_resources=[r['name'] for r in resources],ground_frame_count=tile_count,textures=len(textures),
        ordered_regions=[dict(zip(('label','xmin','xmax','ymin','ymax'),struct.unpack_from('<5h',tail,p))) for p in range(1,end,10)],tail_hex=tail.hex(),
        animated_objects=[o['id'] for o in original['objects'] if o['speed']],
        gate_source_sha256=GATE_SHA,gate_fields=['MYD_offset','from_zone_idx','from_zone_attr','dest_zone_idx','dest_zone_layer'],selected_edges=selected[1:],
        historical_t088=dict(sha256=HISTORY,observed_utc=history['observed_utc'],scope='Historical deployment only; no new SQL/live observation'),
        route_maps={mid:map_info(root/f'map/{mid}.xmp') for mid in ('113','114')})

def record(output, root, history, image, source_only=False):
    result=inspect(root,history,image)
    if source_only: return result
    before=(output/'before/map-registered-regions.json').read_bytes();assert sha(before)==PREVIOUS
    previous=json.loads(before);manifest=json.loads(MANIFEST.read_bytes())
    assert set(previous['maps'])=={'003','017','023','057','059','111','112','113','130'}
    assert manifest['maps']['114']==result['source']
    assert all(manifest['maps'][mid]==spec for mid,spec in previous['maps'].items())
    previews=json.loads((output/'before/map-preview-specs.json').read_bytes())
    assert set(previews)==set(previous['maps']) and all(MAPS[mid]==spec for mid,spec in previews.items())
    folder=output/'after/maps/114';report=json.loads((folder/'world-validation.json').read_bytes());world=json.loads((folder/'world.json').read_bytes())
    assert report['source_sha256']==result['source_sha256']
    assert len(world['textures'])==result['textures'] and report['region_metadata']['ordered_regions']==result['ordered_regions']
    assert sha(MANIFEST.read_bytes())==MANIFEST_SHA256
    result.update(scope='T803 offline map114 registration/full grids/initial references/pixels; no live acceptance',
        manifest_sha256=MANIFEST_SHA256,previous_manifest_sha256=sha(before),old_map_specs=previous['maps'],old_map_previews=previews,
        flags=report['flags'],preview=preview_positions(parse_map((root/'map/114.xmp').read_bytes()),MAPS['114']),
        output_sha256={p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()},
        unverified=['Browser and real 113/114 entry, movement, recovery and return','114 entity appearance/business/combat','Object animation, dynamic collision, Windows appearance/timing'])
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--history',type=Path,required=True)
    parser.add_argument('--root-image',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--source-only',action='store_true')
    args=parser.parse_args()
    args.evidence.write_text(json.dumps(record(args.output_dir,args.client_root/'data',args.history,args.root_image,args.source_only),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
