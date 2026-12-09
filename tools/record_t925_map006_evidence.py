"""Record T925 isolated map006 output and pinned T924 input; no shared-cache writes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from build_world import MAPS, parse_map, preview_positions
from map_registered_regions import MANIFEST, MANIFEST_SHA256


def sha(data):
    return hashlib.sha256(data).hexdigest()


def record(output, client_root):
    root = client_root/'data'
    before = (output/'before/map-registered-regions.json').read_bytes()
    previous = json.loads(before)
    manifest = json.loads(MANIFEST.read_bytes())
    assert sha(before) == 'e5fe98b3fa23ccd2ee75103988cf2d99f5d7a24641725a590bf85043d19354f0'
    assert set(previous['maps']) == {'003','017','023','057','059','111','112','113','114','130'}
    assert all(manifest['maps'][mid] == spec for mid,spec in previous['maps'].items())
    frontier_raw = (Path(__file__).resolve().parents[1]/'docs/evidence/t924-map-frontier/source.json').read_bytes()
    assert sha(frontier_raw) == '2a932e3396bb83b243dac37db1e707f437a3d2e5a1561bad96e0e5dc25a68e52'
    frontier = json.loads(frontier_raw)
    assert manifest['maps']['006'] == frontier['candidate_manifest_spec']
    raw = (root/'map/006.xmp').read_bytes()
    original = parse_map(raw)
    folder = output/'after/maps/006'
    report = json.loads((folder/'world-validation.json').read_bytes())
    world = json.loads((folder/'world.json').read_bytes())
    assert report['source_sha256'] == frontier['source_sha256']
    for name, digest in report['source_sha256'].items():
        assert sha((root/name).read_bytes()) == digest, name
    previews = json.loads((output/'before/map-preview-specs.json').read_bytes())
    assert set(previews) == set(previous['maps'])
    assert all(MAPS[mid] == spec for mid,spec in previews.items())
    assert MAPS['006'] == frontier['candidate_registry_spec']
    assert sha(MANIFEST.read_bytes()) == MANIFEST_SHA256
    assert len(world['textures']) == frontier['initial_texture_count']
    assert report['region_metadata']['ordered_regions'] == [dict(zip(('label','xmin','xmax','ymin','ymax'), row)) for row in frontier['ordered_regions']]
    assert {p.name for p in folder.iterdir()} == {'world.json','world-data.js','world-validation.json','ground-atlas.png','objects-atlas.png'}
    return dict(scope='T925 offline map006 registration, full grids, initial references and original pixels; no live acceptance',
        source=manifest['maps']['006'], label=MAPS['006']['label'],
        manifest_sha256=MANIFEST_SHA256,previous_manifest_sha256=sha(before),
        t924_frontier_sha256=sha(frontier_raw),source_sha256=report['source_sha256'],
        old_map_specs=previous['maps'],old_map_previews=previews,
        flags=report['flags'],preview=preview_positions(original,MAPS['006']),
        actual_resources=sorted({o['resource'] for o in original['objects']}),
        ordered_regions=report['region_metadata']['ordered_regions'],tail_hex=original['tail'].hex(),
        ground_frame_count=struct.unpack_from('<I',(root/'tile/8.tile').read_bytes())[0],
        textures=len(world['textures']),animated_objects=[o['id'] for o in original['objects'] if o['speed']],
        output_sha256={p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()},
        unverified=['Browser loading and appearance; real entry, movement and recovery',
                    '006 NPC/monster appearance and business; 002 branch',
                    'Map object animation, dynamic collision and Windows display/timing'])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    args=parser.parse_args()
    args.evidence.write_text(json.dumps(record(args.output_dir,args.client_root),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
