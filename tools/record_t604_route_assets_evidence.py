"""Reproduce bounded T604 offline evidence from explicit isolated builds."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from build_world import MAPS, parse_map, preview_positions
from decode import ROOT, tiles
from build_gameplay_assets import rows
from map_registered_regions import MANIFEST, MANIFEST_SHA256


def sha(data):
    return hashlib.sha256(data).hexdigest()


def packs(path):
    return json.loads(path.read_text().removeprefix('window.GAMEPLAY_ASSETS=').removesuffix(';\n'))


def record(output):
    before, after = output/'before', output/'after'
    previous = json.loads((before/'map-registered-regions.json').read_text())
    manifest = json.loads(MANIFEST.read_text())
    assert all(manifest['maps'][mid] == spec for mid, spec in previous['maps'].items())
    old, new = packs(before/'gameplay-assets.js'), packs(after/'gameplay-assets.js')
    unchanged = {}
    for key, actor in old.items():
        assert actor == new[key], key
        assert (before/actor['atlas']).read_bytes() == (after/actor['atlas']).read_bytes(), key
        unchanged[key] = dict(actor_sha256=sha(json.dumps(actor,sort_keys=True,separators=(',',':')).encode()),
                              png_sha256=sha((after/actor['atlas']).read_bytes()))
    shared = {}
    for name in ('game-catalog.json','game-catalog.js','gameplay/items.png'):
        assert (before/name).read_bytes() == (after/name).read_bytes(), name
        shared[name] = sha((after/name).read_bytes())
    maps = {}
    for mid in ('059','023'):
        raw = (ROOT/f'map/{mid}.xmp').read_bytes(); original = parse_map(raw)
        report = json.loads((after/f'maps/{mid}/world-validation.json').read_text())
        world = json.loads((after/f'maps/{mid}/world.json').read_text())
        maps[mid] = dict(source=manifest['maps'][mid], label=MAPS[mid]['label'],
            source_sha256=report['source_sha256'], flags=report['flags'],
            preview=preview_positions(original,MAPS[mid]),
            actual_resources=sorted({o['resource'] for o in original['objects']}),
            ordered_regions=report['region_metadata']['ordered_regions'],tail_hex=original['tail'].hex(),
            ground_frame_count=len(tiles(f"{original['tile_set']}.tile")),textures=len(world['textures']),
            animated_objects=[o['id'] for o in original['objects'] if o['speed']])
    gates = {}
    for mid, attr in (('017',101),('059',102),('059',101),('023',101)):
        raw=(ROOT/f'map/{mid}.xmp').read_bytes();m=parse_map(raw)
        cells=[(x,y) for x in range(256) for y in range(256) if m['cells'][x*256+y][1]==attr]
        gates[f'{mid}:{attr}']=dict(source_sha256=sha(raw),count=len(cells),
            bounds=[min(x for x,y in cells),max(x for x,y in cells),min(y for x,y in cells),max(y for x,y in cells)],
            channel0_walkable=sum(not m['cells'][x*256+y][0]&1 for x,y in cells),
            cells_sha256=sha(b''.join(struct.pack('<2H',*p) for p in cells)))
    report=json.loads((after/'gameplay-assets-validation.json').read_text())
    return dict(scope='T604 offline references, pixels, complete static grids and regions; no live acceptance',
        maps=maps,manifest_sha256=MANIFEST_SHA256,previous_manifest_sha256=sha((before/'map-registered-regions.json').read_bytes()),
        old_map_specs=previous['maps'], old_actors=unchanged, unchanged_shared_outputs=shared,
        monster=dict(row=next(r for r in rows('monster') if r[0]=='197'),coverage=report['actor_coverage']['197'],
            source_sha256={k:v for k,v in report['sprite_source_sha256'].items() if 'mh059.' in k},
            monster_sct_sha256=report['source_sha256']['monster']),gates=gates,
        gate_pairing=dict(source='docs/tasks/T598-next-quest-loop.md; original static s_gate.MYD evidence reused',
            sha256='d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a',
            rows=[dict(offset=o,values=v) for o,v in [(135,[17,101,59,102]),(459,[59,102,17,101]),(450,[59,101,23,101]),(180,[23,101,59,101])]]),
        second_set=dict(source='docs/tasks/T601-secondary-map-scope.md',scope='Preserved original values; current 1707 ground draw consumes primary tileset only'),
        output_sha256={str(p.relative_to(after)):sha(p.read_bytes()) for p in sorted(after.rglob('*')) if p.is_file()},
        unverified=['Browser appearance and real movement/entry/recovery','Quest2 and resource197 live entity/drop behavior',
                    'Windows display/combat timing/effects','Dynamic map object animation and complete dynamic collision'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    args=parser.parse_args()
    args.evidence.write_text(json.dumps(record(args.output_dir),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
