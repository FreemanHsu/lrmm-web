"""Offline remake-only XMP conversion. Run with -B and Pillow in the project venv."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import struct
import sys
from unittest.mock import patch

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'tools/build_world.py').is_file())
sys.path.insert(0, str(ROOT/'tools'))
import build_world as world
from map_region_assets import (REGION_FIELDS, SCT_SHA256, decode_static_sct, require, sha)

IDS = '072 073 074 075 091 092 093 094 244 245'.split()
INVENTORY = ROOT/'server/content/inventory/frontier.json'


def metadata(key, data, parsed, read, *, profile):
    tail = parsed['tail']
    offset = parsed['tail_offset']
    require(data[offset:] == tail and len(tail) == 2 + 10*tail[0], 'unexpected region tail')
    regions = []
    for values in struct.iter_unpack('<5h', tail[1:-1]):
        label, x, X, y, Y = values
        require(0 <= label <= 255 and 0 <= x <= X <= 255 and 0 <= y <= Y <= 255, 'bad region')
        regions.append(dict(zip(REGION_FIELDS, values)))
    return dict(schema=1, profile='remake-frontier-v1', map=key,
                source_sha256={f'map/{key}.xmp': sha(data), 'script/map.sct': SCT_SHA256},
                static_label=0, ordered_regions=regions,
                tail=dict(offset=offset, bytes=len(tail), sha256=sha(tail), region_count=len(regions),
                          background_byte=tail[-1], background_offset=offset+len(tail)-1, suffix_bytes=0),
                scope='region_geometry_and_static_label_only')


def export(client, out):
    os.environ.update(LRMM_CONFIG=os.devnull, LRMM_CLIENT_ROOT=str(client))
    source = client/'data'
    plain = decode_static_sct((source/'script/map.sct').read_bytes()).decode('gb18030')
    rows = [r.split('\t') for r in plain.splitlines()]
    pins = {m['id']:m for m in json.loads(INVENTORY.read_bytes())['maps']}
    require(list(pins) == IDS and not set(IDS).intersection(world.ALL_MAP_IDS), 'registry collision')
    for key in IDS:
        pin = pins[key]
        row, = [r for r in rows if r[0] == str(int(key))]
        require(row[1] == pin['name'] and row[5] == '0' and int(row[4]) == (4 if key < '091' else 7), key)
        require(sha((source/f'map/{key}.xmp').read_bytes()) == pin['sha256'], key)
        spec = dict(label=pin['name'], preview=world.MAPS['017']['preview'])
        # Keep the original catalog and strict original profiles unchanged.
        with patch.dict(world.MAPS, {key:spec}), patch.object(world.region_assets, 'prepare', metadata):
            with contextlib.redirect_stdout(io.StringIO()):
                w = world.build(key, output_dir=out, ina_profile=world.PROFILE)
        require(w['region_metadata']['source_sha256'][f'map/{key}.xmp'] == pin['sha256'], key)
        print(key, pin['name'], len(w['objects']), 'objects', flush=True)


def minimap(client, out):
    from build_minimap_assets import an_frames, hints, png, rgba, HEIGHT, WIDTH
    from PIL import Image
    atlas = Image.new('RGBA', (WIDTH, HEIGHT * len(IDS)))
    maps, music, sources = {}, {}, {}
    for i, key in enumerate(IDS):
        paths = [f'map/mm{key}.an', f'script/{key}.sct']
        raw, script = [(client/'data'/p).read_bytes() for p in paths]
        sources.update(zip(paths, (sha(raw), sha(script))))
        frame, = an_frames(raw)
        # Align the 276x138 image itself with the dungeon viewport. The 094
        # sprite has a different origin but identical drawable dimensions.
        require((frame['w'], frame['h']) == (276, 138), 'unexpected minimap size')
        require((frame['x'], frame['y']) == ((-160, -178) if key == '094' else (0, 0)), key)
        y = i * HEIGHT
        atlas.paste(rgba(frame, (276, 138)), (2, y+1))
        labels = hints(script)
        # The original 075/091 shortcut is outside the reciprocal gate set.
        if key == '075':
            labels.pop(2)
        if key == '091':
            labels.pop(0)
        if key == '245':
            for row in labels:
                row[4] = '劳吉塔地下8层方向'  # Both return gates lead to 244.
        maps[key] = dict(y=y, hints=labels)
        music[key] = 4 if key < '091' else 7
    require(sha(json.dumps(sources, sort_keys=True).encode()) ==
            '2b654ed08539b81e5e0a069b949a631778939587d324eaa4194447baf6b4e4f1', 'minimap source changed')
    data = png(atlas)
    (out/'remake-frontier.png').write_bytes(data)
    pack = dict(width=WIDTH, height=atlas.height, maps=maps, music=music, sha256=sha(data))
    body = json.dumps(pack, ensure_ascii=False, separators=(',', ':'))
    (out/'remake-frontier.js').write_text('window.REMAKE_FRONTIER='+body+';\n')



if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('client', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    require(not args.out.resolve().is_relative_to(args.client.resolve()), 'output within client')
    args.out.mkdir(parents=True, exist_ok=True)
    minimap(args.client.resolve(), args.out.resolve())
    export(args.client.resolve(), args.out.resolve())
