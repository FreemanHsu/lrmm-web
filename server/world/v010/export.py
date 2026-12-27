"""Offline v0.10 extension. Writes generated resources only in var/v010/expanded-web."""
import argparse
import contextlib
import csv
import functools
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INV = HERE/'data'
OUT = ROOT/'var/v010/expanded-web'
sys.path[:0] = [str(ROOT), str(ROOT/'tools')]


def check(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(name):
    return json.loads(name.read_bytes())


def table(path, key, delim='\t'):
    with path.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter=delim))
    result = {r[key]:r for r in rows}
    check(len(result)==len(rows),path)
    return result


def parsed(path):
    return json.loads(path.read_text().split('=',1)[1].strip().rstrip(';'))


def put_js(name, variable, data):
    body = json.dumps(data, ensure_ascii=False, separators=(',',':'))
    (OUT/name).write_text(f'window.{variable}={body};\n')


ORIGINAL_TRACKS = {
    1:'240', 2:'246', 3:'001 176 238 251 252', 4:'177 183', 5:'239',
    7:'095 096 097 098 099 150 151 152 153 181 247', 8:'115 116 117 118',
    10:'103 104 105 106 107', 12:'108 109 110', 105:'204',
}
ORIGINAL_MUSIC = {z:track for track,zones in ORIGINAL_TRACKS.items() for z in zones.split()}


def music(key):
    # Remake's extension supports two validated tracks, outdoor and dungeon.
    return 7 if '095'<=key<='110' or '150'<=key<='153' or key in {'181','204','247'} else 4


def metadata(key, data, parsed, read, *, profile):
    from server.world.export_frontier import metadata as legacy
    tail = parsed['tail']
    prefix = 2 + 10 * tail[0]
    suffix = tail[prefix:]
    check(len(suffix)=={'238':108,'246':12,'251':12}.get(key,0),key+' tail')
    base = dict(parsed,tail=tail[:prefix])
    result = legacy(key,data[:parsed['tail_offset']+prefix],base,read,profile=profile)
    result['profile'] = 'remake-v010'
    result['source_sha256'][f'map/{key}.xmp'] = sha(data)
    result['tail'].update(bytes=len(tail),sha256=sha(tail),suffix_bytes=len(suffix))
    if suffix:
        result['tail']['suffix_sha256'] = sha(suffix)
    return result


def repack(folder, key):
    """Rearrange sky object textures without resampling or changing anchors."""
    from PIL import Image
    path = folder/'objects-atlas.png'
    script = folder/'world-data.js'
    with Image.open(path) as source:
        if source.height <= 8192:
            return
        text = script.read_text()
        prefix, raw = text.split('] = ',1)
        world = json.loads(raw.rstrip().rstrip(';'))
        check(world['map']==key and '103'<=key<='110',key+' unexpected oversized objects')
        textures = sorted((t for t in world['textures'] if 'sx' in t),key=lambda t:(-t['h'],-t['w']))
        width = 6144
        x,y,row = 0,0,0
        positions = []
        for t in textures:
            if x+t['w']>width:
                x,y,row = 0,y+row+2,0
            positions.append((x,y))
            x += t['w']+2
            row = max(row,t['h'])
        check(y+row<=8192,key+' oversized repack')
        packed = Image.new('RGBA',(width,y+row))
        for t,(x,y) in zip(textures,positions):
            a,b,w,h = t['sx'],t['sy'],t['w'],t['h']
            tex = source.crop((a,b,a+w,b+h))
            packed.paste(tex,(x,y))
            check(packed.crop((x,y,x+w,y+h)).tobytes()==tex.tobytes(),key+' changed pixels')
            t.update(sx=x,sy=y)
    packed.save(path)
    script.write_text(prefix+'] = '+json.dumps(world,ensure_ascii=False,separators=(',',':'))+';\n')
    print(key,'repacked',packed.size,flush=True)


def maps(data, selected):
    import decode
    from server.world.export_frontier import world
    from map_region_assets import SCT_SHA256, decode_static_sct
    sct = (data/'script/map.sct').read_bytes()
    check(sha(sct)==SCT_SHA256,'map.sct')
    config = {r[0].zfill(3):r for r in (l.split('\t') for l in decode_static_sct(sct).decode('gb18030').splitlines())}
    probes = table(INV/'map-assets.tsv','zone')
    source = table(ROOT/'server/content/inventory/maps.tsv','key')
    decode.tiles = functools.lru_cache(3)(decode.tiles)
    world.decode_map_an = functools.lru_cache(24)(world.decode_map_an)
    for b in read(INV/'batches.json'):
        for z in b['zones']:
            key = z['map']
            if selected and key not in selected:
                continue
            pin = source[key]
            check(sha((data/f'map/{key}.xmp').read_bytes())==pin['client_sha256']==pin['server_sha256'],key)
            check(config[key][1]==z['label']==pin['name'] and config[key][5]=='0',key)
            check(int(config[key][4])==ORIGINAL_MUSIC[key],key+' music')
            spec = dict(label=z['label'],preview=world.MAPS['017']['preview'])
            with tempfile.TemporaryDirectory(dir=OUT) as tmp:
                with patch.dict(world.MAPS,{key:spec}),patch.object(world.region_assets,'prepare',metadata):
                    with contextlib.redirect_stdout(io.StringIO()):
                        result = world.build(key,output_dir=tmp,ina_profile=world.PROFILE)
                folder = Path(tmp)/'maps'/key
                repack(folder,key)
                inputs = read(folder/'world-validation.json')['source_sha256']
                check(inputs.pop('script/map.sct')==SCT_SHA256,key)
                check(sha(json.dumps(inputs,sort_keys=True).encode())==probes[key]['sources_sha256'],key+' source')
                dest = OUT/'maps'/key
                dest.mkdir(parents=True,exist_ok=True)
                for f in ('ground-atlas.png','objects-atlas.png','world-data.js'):
                    (folder/f).replace(dest/f)
            print(key,z['label'],len(result['objects']),'objects',flush=True)


def actors(data, web):
    import build_gameplay_assets as art
    import build_field_assets as field
    catalog = table(INV/'actors.tsv','kind')
    js = web/'gameplay-assets.js'
    atlas = read(INV/'atlases.json')
    check(sha(js.read_bytes())==atlas['base'],'expected v0.9 cache')
    packs = parsed(js)
    check(sha((data/'script/monster.sct').read_bytes())==art.QUEST_MONSTER_SCT_SHA256,'monster.sct')
    mapping = {r[0]:int(r[2]) for r in art.rows('monster')}
    folder = OUT/'gameplay'
    folder.mkdir(exist_ok=True)
    for kind in atlas['new_atlases']:
        key = str(kind)
        row = catalog[key]
        name = row['source']
        check(key not in packs and row['status']=='ok' and name==f'mh{mapping[key]:03d}',key)
        for ext in ('ina','an'):
            check(sha((data/'sprite'/f'{name}.{ext}').read_bytes())==row[ext+'_sha256'],key)
        loaded = art.load_actor(kind,{'sprite':mapping[key]})
        pack,coverage = art.export_actor(kind,loaded,folder)
        check(coverage['clips']==48 and not coverage['empty_source_frames'],key)
        packs[key] = pack
        print(kind,name,coverage['textures'],'textures',flush=True)
    # Some base sprites already had motion indexes but no published PNG.
    # The original exporter still produces them in the base build directory.
    for kind in atlas['field_atlases']:
        key = str(kind)
        if key not in packs:
            packs[key] = field.export_field(kind, mapping[key], catalog[key], folder)
        check(packs[key]['atlas'] == f'gameplay/{kind}.png', key+' field atlas')
    species = table(ROOT/'server/content/inventory/monsters.tsv', 'key')
    cores = field.export_cores(folder, {k:int(species[k]['race']) for k in packs})
    write_gameplay(OUT, packs, cores)


def write_gameplay(out, packs, cores):
    with (out/'gameplay-assets.js').open('w') as stream:
        for name, data in [('GAMEPLAY_ASSETS', packs), ('FIELD_ITEM_ASSETS', cores)]:
            body = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
            stream.write(f'window.{name}={body};\n')


def minimap(data, web):
    from build_minimap_assets import an_frames, rgba, png, WIDTH, HEIGHT
    from PIL import Image
    checks = read(ROOT/'server/content/v07.json')['catalog']['resources']
    for name in ('remake-frontier.png','remake-frontier.js'):
        check(sha((web/name).read_bytes())==checks[name],name+' needs v0.9')
    pack = parsed(web/'remake-frontier.js')
    pins = table(INV/'map-assets.tsv','zone')
    batches = read(INV/'batches.json')
    height = pack['height'] + HEIGHT * sum(len(b['zones']) for b in batches)
    atlas = Image.new('RGBA',(WIDTH,height))
    with Image.open(web/'remake-frontier.png') as old:
        atlas.paste(old)
    for b in batches:
        for z in b['zones']:
            key = z['map']
            raw = (data/f'map/mm{key}.an').read_bytes()
            check(sha(raw)==pins[key]['mini_sha256'],key+' minimap')
            frame, = an_frames(raw)
            w,h = frame['w'],frame['h']
            # Some dungeon frames use absolute panel offsets. Center their image.
            left,top = (2,1) if (w,h)==(276,138) else (139+frame['x'],69+frame['y'])
            left,top = max(left,0),max(top,0)
            check(left+w<=WIDTH and top+h<=HEIGHT,key+' minimap bounds')
            y = pack['height']
            atlas.paste(rgba(frame,(w,h)),(left,y+top))
            x0,y0 = z['station']
            u,v = int((x0+y0+1)*278/512),int((y0-x0+1)*139/512)+68
            hint = [u-7,v-6,u+7,v+6,f"重制旅行站 ({x0},{y0}) · 返回 {b['hub']}"]
            check(0<=hint[0]<hint[2]<=WIDTH and 0<=hint[1]<hint[3]<=HEIGHT,key)
            pack['maps'][key] = dict(y=y,hints=[hint])
            pack['music'][key] = music(key)
            pack['height'] += HEIGHT
    image = png(atlas)
    pack['sha256'] = sha(image)
    (OUT/'remake-frontier.png').write_bytes(image)
    put_js('remake-frontier.js','REMAKE_FRONTIER',pack)
    print(len(pack['maps']),'minimaps')


def main():
    global OUT
    if not __debug__:
        raise SystemExit('Do not use -O')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('client',type=Path)
    p.add_argument('--output',type=Path,default=OUT)
    p.add_argument('--web',type=Path,default=ROOT/'web/assets')
    p.add_argument('--only',choices=['maps','actors','minimap'])
    p.add_argument('--zones',nargs='+',help='rebuild specified maps only, with --only maps')
    args = p.parse_args()
    OUT = args.output.absolute()
    client = args.client.resolve()
    data = client/'data'
    check(OUT.resolve()==OUT and not OUT.is_relative_to(client) and OUT!=args.web.resolve(),'unsafe output')
    keys = {z['map'] for b in read(INV/'batches.json') for z in b['zones']}
    check(not args.zones or (args.only=='maps' and set(args.zones)<=keys),'unknown map subset')
    OUT.mkdir(parents=True,exist_ok=True)
    check(not any(p.is_symlink() for p in OUT.rglob('*')),'unexpected symlink')
    os.environ.update(LRMM_CLIENT_ROOT=str(client))
    if args.only in (None,'maps'):
        maps(data,args.zones)
    if args.only in (None,'actors'):
        actors(data,args.web)
    if args.only in (None,'minimap'):
        minimap(data,args.web)


if __name__=='__main__':
    main()
