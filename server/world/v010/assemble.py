"""Compile the v3 movement atlas and check the candidate Web overlay."""
import argparse
from pathlib import Path
import base64
import json
import struct

from export import ORIGINAL_MUSIC, HERE, ROOT, INV, OUT, check, sha, read, table, parsed, music
from server.world.publish import neighbors

BASE = '889a142027bb1c142293758a13a895bdc0dbe8df'
TARGET = OUT.parent/'expanded-atlas.json'
MANIFEST = HERE/'manifest.json'


def original():
    body = (HERE/'base.json').read_bytes()
    check(sha(body)==read(ROOT/'server/content/v07.json')['catalog']['atlas'],'v0.9 atlas')
    return json.loads(body)


def ground(document, station, spawns):
    key = document['map']
    flags = base64.b64decode(document['flags_b64'],validate=True)
    attrs = base64.b64decode(document['metadata_b64'],validate=True)
    check(len(flags)==65536 and len(attrs)==131072,key+' grid')
    walkable = {i for i,(a,) in enumerate(struct.iter_unpack('<H',attrs)) if a<100 and not flags[i]&7}
    start = station[0]*256+station[1]
    check(start in walkable,key+' blocked station')
    queue, steps = [start], {start:0}
    for i in queue:
        for j in neighbors(i):
            if j in walkable and j not in steps:
                queue.append(j)
                steps[j] = steps[i]+1
    bits = bytearray(8192)
    for i in steps:
        bits[i//8] |= 1<<(i%8)
    costs = {}
    for kind,x,y in spawns:
        check(0<=x<256 and 0<=y<256 and x*256+y in steps, f'{key}/{kind} unreachable')
        check(max(abs(x-station[0]),abs(y-station[1]))>=9,key+' station too close')
        costs[kind] = steps[x*256+y]
    return base64.b64encode(bits).decode(), len(steps), costs


def validate_graph(zones):
    graph = {k:set() for k in zones}
    for k,z in zones.items():
        for gate in z['portals']:
            graph[k].add(gate['to'])
        trips = z.get('travel',[])
        check(len(set(trips))==len(trips),k+' duplicate trip')
        for dest in trips:
            check(k!=dest and k in zones[dest]['travel'],k+' no return')
            graph[k].add(dest)
        if trips:
            stop = z['stop']
            x,y = stop['cell']
            check(stop['map']==z['walk']==k and stop['layer']==254 and
                  any(l<=x<=r and t<=y<=b for l,r,t,b in z['layers']['254']),k+' station')
            i = x*256+y
            check(base64.b64decode(z['ground'])[i//8] & (1<<(i%8)),k+' station outside grid')
    reverse = {k:set() for k in graph}
    for k,targets in graph.items():
        for d in targets:
            reverse[d].add(k)
    for edges in (graph,reverse):
        seen = {'057'}
        queue = ['057']
        for k in queue:
            for other in sorted(edges[k]-seen):
                seen.add(other)
                queue.append(other)
        check(seen==zones.keys(),'orphan maps')


def png_size(path):
    from PIL import Image
    with Image.open(path) as image:
        width,height = image.size
        image.verify()
    check(0<width<=16384 and 0<height<=16384,path)
    return width,height


def texture_check(textures, path):
    w,h = png_size(path)
    for t in textures:
        if 'render_kind' in t:
            check(t['render_kind']=='marked-rgb565-v1',path)
            continue
        check(0<=t['sx']<t['sx']+t['w']<=w and 0<=t['sy']<t['sy']+t['h']<=h,path)


def field_indexes(path):
    lines = path.read_text().splitlines()
    check(len(lines) == 2, 'gameplay index count')
    result = []
    for name, line in zip(('GAMEPLAY_ASSETS', 'FIELD_ITEM_ASSETS'), lines):
        prefix = f'window.{name}='
        check(line.startswith(prefix) and line.endswith(';'), name+' wrapper')
        result.append(json.loads(line[len(prefix):-1]))
    return result


def actors(base, web, files, plans):
    pins = table(INV/'actors.tsv','kind')
    atlas = read(INV/'atlases.json')
    extra = set(map(str,atlas['new_atlases']))
    field = set(map(str,atlas['field_atlases']))
    js = 'gameplay-assets.js'
    files[js] = sha((web/js).read_bytes())
    packs, cores = field_indexes(web/js)
    previous = read(ROOT/'server/content/inventory/assets.json')['atlases']
    extra.update(field - previous.keys())
    check(packs.keys()==previous.keys()|extra,'actor set')
    kinds = {str(k) for b in plans for z in b['existing_zones']+b['zones'] for k,*_ in z['spawns']}
    catalog = read(ROOT/'server/content/v07.json')['catalog']
    kinds.update(str(e['Kind']) for e in catalog['encounters'])
    kinds.update(catalog['companions']['pets'])
    check(len(kinds)==250,'distinct species')
    check(len(field) == len(atlas['field_atlases']) == 68 and not field & kinds, 'field atlas set')
    kinds.update(field)
    for key in sorted(kinds):
        p = packs[key]
        path = f'gameplay/{key}.png'
        check(p['source']==pins[key]['source'] and p['atlas']==path,path)
        target = (web if key in extra else base)/path
        fingerprint = sha(target.read_bytes())
        if key in extra:
            files[path] = fingerprint
        else:
            check(previous[key]==fingerprint,path)
        texture_check(p['textures'],target)
        for action in range(6):
            for direction in range(8):
                clip = p['clips'][f'{action}:{direction}']
                check(clip['steps'] and all(0<=s['texture']<len(p['textures']) and s['ms']>0
                                            for s in clip['steps']),path+' clip')
                check(sum(s['ms'] for s in clip['steps'])==clip['duration'],path+' duration')
    path = 'gameplay/cores.png'
    species = table(ROOT/'server/content/inventory/monsters.tsv', 'key')
    check(cores['atlas'] == path and len(cores['frames']) == 24, 'core atlas')
    check(cores['races'] == {k:int(species[k]['race']) for k in packs}, 'core species')
    for i, frame in enumerate(cores['frames']):
        check((frame['sx'], frame['sy']) == (i%8*40, i//8*40)
              and 0 < frame['w'] <= 40 and 0 < frame['h'] <= 40, 'core frame')
    texture_check(cores['frames'], web/path)
    files[path] = sha((web/path).read_bytes())


def compile_package(base, web):
    plans = read(INV/'batches.json')
    pins = table(HERE/'data/maps.csv','id',',')
    route = table(INV/'routes.tsv','zone')
    atlas = original()
    zones = atlas['zones']
    minis = parsed(web/'remake-frontier.js')
    files = {p:sha((web/p).read_bytes()) for p in ('remake-frontier.js','remake-frontier.png')}
    check(minis['sha256']==files['remake-frontier.png'] and
          png_size(web/'remake-frontier.png')==(280,44*140)==(minis['width'],minis['height']),'minimap')
    check(len(minis['maps'])==44 and {v['y'] for v in minis['maps'].values()}==set(range(0,44*140,140)),
          'minimap rows')
    zones['072']['assets'].update(files)
    report = {}
    for b in plans:
        hub = b['hub']
        for z in b['zones']:
            key = z['map']
            check(key not in zones and key in minis['maps'] and minis['music'][key]==music(key),key)
            prefix = f'maps/{key}/'
            assets = {prefix+p:sha((web/(prefix+p)).read_bytes()) for p in
                      ('ground-atlas.png','objects-atlas.png','world-data.js')}
            files.update(assets)
            raw = (web/(prefix+'world-data.js')).read_text()
            wrapper = f'window.MAP_WORLDS = window.MAP_WORLDS || {{}}; window.MAP_WORLDS["{key}"] = '
            check(raw.startswith(wrapper) and raw.endswith(';\n'),key+' wrapper')
            document = json.loads(raw[len(wrapper):-2])
            check(document['width']==document['height']==256 and document['label']==z['label'] and
                  document['map']==key and document['objects'] and document['textures'],key+' data')
            check(document['ground_atlas']==prefix+'ground-atlas.png' and
                  document['objects_atlas']==prefix+'objects-atlas.png',key+' textures')
            texture_check(document['textures'],web/document['objects_atlas'])
            check(all(0<=obj['texture']<len(document['textures']) for obj in document['objects']),key+' objects')
            w,h = png_size(web/document['ground_atlas'])
            check(w==2048 and len(document['ground'])==16384 and
                  all(0<=tile<16*(h//64) for tile in document['ground']),key+' tiles')
            metadata = document['region_metadata']
            check(metadata['map']==key and metadata['source_sha256'][f'map/{key}.xmp']==pins[key]['sha256'],key)
            layers = {}
            for r in metadata['ordered_regions']:
                layers.setdefault(str(r['label']),[]).append([r[k] for k in ('xmin','xmax','ymin','ymax')])
            check(layers==json.loads(pins[key]['layers']),key+' region layers')
            grid,count,costs = ground(document,z['station'],z['spawns'])
            check(count==int(route[key]['ground']),key+' connected component')
            stop = dict(map=key,layer=254,cell=z['station'])
            zones[key] = dict(label=z['label'],walk=key,bgm=music(key),assets=assets,
                              ground=grid,layers=layers,portals=[],stop=stop,travel=[hub])
            zones[hub]['travel'].append(key)
            report[key] = dict(hub=hub,station=z['station'],ground=count,steps=costs,
                               bgm=music(key),original_bgm=ORIGINAL_MUSIC[key],
                               background=metadata['tail']['background_byte'],
                               suffix=metadata['tail']['suffix_bytes'])
    check(len(zones)==81 and len(files)==104,'map scope')
    validate_graph(zones)
    for b in plans:
        for z in b['existing_zones']:
            mask = base64.b64decode(zones[z['map']]['ground'])
            for kind,x,y in z['spawns']:
                i = x*256+y
                check(mask[i//8] & (1<<(i%8)),f'{kind} outside base ground')
    actors(base,web,files,plans)
    check(len(files)==268,'overlay size')
    blob = (json.dumps(atlas,separators=(',',':'))+'\n').encode()
    return blob,dict(schema=1,base=BASE,atlas=sha(blob),files=files,zones=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--web',type=Path,default=OUT,help='expanded overlay, or a merged candidate asset directory')
    parser.add_argument('--base',type=Path,default=ROOT/'web/assets',help='base gameplay/*.png root')
    parser.add_argument('--write',action='store_true',help='write the staged atlas after checking manifest')
    parser.add_argument('--record',action='store_true',help='reviewed update of committed manifest')
    args = parser.parse_args()
    if MANIFEST.exists() and not args.record:
        for name,pin in read(MANIFEST)['files'].items():
            check(sha((args.web/name).read_bytes())==pin,'resource mismatch '+name)
    blob,manifest = compile_package(args.base,args.web)
    if args.record:
        MANIFEST.write_text(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
    check(read(MANIFEST)==json.loads(json.dumps(manifest)),'manifest changed')
    if args.write:
        check(TARGET.resolve()==TARGET,'unsafe atlas target')
        TARGET.write_bytes(blob)
    else:
        check(TARGET.read_bytes()==blob,'stale staged atlas')
    print(manifest['atlas'],len(manifest['files']),'resource hashes,',len(manifest['zones']),'new stations')


if __name__=='__main__':
    main()
