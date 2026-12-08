"""Record bounded T599 offline source/build evidence; explicit client and isolated output."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

from build_npc_assets import parse_npc
from build_world import MAPS, parse_map, preview_positions
from decode import tiles
from map_registered_regions import MANIFEST, MANIFEST_SHA256


def sha(data):
    return hashlib.sha256(data).hexdigest()


def actor_sha(actor):
    return sha(json.dumps(actor, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode())


def record(client, output):
    root = client/'data'
    raw = (root/'map/017.xmp').read_bytes()
    original = parse_map(raw)
    report = json.loads((output/'after/maps/017/world-validation.json').read_text())
    before = json.loads((output/'before/npc-assets.json').read_text())
    after = json.loads((output/'after/npc-assets.json').read_text())
    old = {}
    for key, actor in before.items():
        assert actor == after[key], key
        png = actor['atlas']
        assert (output/'before'/png).read_bytes() == (output/'after'/png).read_bytes(), png
        old[key] = dict(actor_sha256=actor_sha(actor), png_sha256=sha((output/'after'/png).read_bytes()))
    previous = json.loads((output/'before/map-registered-regions.json').read_text())
    manifest = json.loads(MANIFEST.read_text())
    assert all(manifest['maps'][mid] == spec for mid, spec in previous['maps'].items())
    gates = {}
    for mid, attr in (('003', 101), ('017', 102)):
        data = (root/f'map/{mid}.xmp').read_bytes(); parsed = parse_map(data)
        cells = [(x, y) for x in range(256) for y in range(256) if parsed['cells'][x*256+y][1] == attr]
        gates[f'{mid}:{attr}'] = dict(source_sha256=sha(data), count=len(cells),
            bounds=[min(x for x,y in cells), max(x for x,y in cells), min(y for x,y in cells), max(y for x,y in cells)],
            channel0_walkable=sum(not parsed['cells'][x*256+y][0]&1 for x,y in cells),
            cells_sha256=sha(b''.join(struct.pack('<2H',*p) for p in cells)))
    result = dict(scope='T599 offline sources, references and pixels only; no browser/server acceptance',
        source=manifest['maps']['017'], manifest_sha256=MANIFEST_SHA256,
        previous_manifest_sha256=sha((output/'before/map-registered-regions.json').read_bytes()),
        old_map_specs=previous['maps'], old_npcs=old,
        source_sha256=report['source_sha256'], preview=preview_positions(original, MAPS['017']),
        actual_resources=sorted({o['resource'] for o in original['objects']}),
        ordered_regions=report['region_metadata']['ordered_regions'], tail_hex=original['tail'].hex(),
        ground_frame_count=len(tiles('8.tile')), gates=gates,
        gate_pairing=dict(source='docs/tasks/T598-next-quest-loop.md; original s_gate.MYD static row evidence reused',
            source_sha256='d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a',
            rows=[dict(offset=27, values=[3,101,17,102]),dict(offset=144,values=[17,102,3,101])],
            scope='Static configuration, not a live transition'),
        npc=dict(metadata=parse_npc((root/'script/N0251.sct').read_bytes(),251),
                 actor_sha256=actor_sha(after['npc:251']), source_sha256=after['npc:251']['source_sha256'],
                 references=after['npc:251']['source_references']),
        output_sha256={str(p.relative_to(output/'after')):sha(p.read_bytes()) for p in sorted((output/'after').rglob('*')) if p.is_file()},
        unverified=['Browser appearance','003↔017 real movement/entry and reconnect','NPC251 business/menu and quest consumption',
                    'Windows timing/display equivalence','Dynamic map object animation and complete collision'])
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    args=parser.parse_args()
    args.evidence.write_text(json.dumps(record(args.client_root,args.output_dir), ensure_ascii=False,sort_keys=True,indent=2)+'\n')
