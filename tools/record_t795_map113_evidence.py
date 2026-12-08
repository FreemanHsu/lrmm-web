"""Record T795 isolated map113 output and pinned T791 input; no shared-cache writes."""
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
    assert sha(before) == 'd50c9836ab5a168cab26bcb8a771b119ba201f04287cc25abebcc1e726c3fe0d'
    assert set(previous['maps']) == {'003','017','023','057','059','111','112','130'}
    assert all(manifest['maps'][mid] == spec for mid,spec in previous['maps'].items())
    frontier_raw = (output/'t791-frontier.json').read_bytes()
    assert sha(frontier_raw) == '54263e4c87e5ae7b928587651368e1e76c0435f426ac3f5710134f6ebf6bccda'
    frontier = json.loads(frontier_raw)
    assert manifest['maps']['113'] == frontier['map113_manifest_spec']
    raw = (root/'map/113.xmp').read_bytes()
    original = parse_map(raw)
    folder = output/'after/maps/113'
    report = json.loads((folder/'world-validation.json').read_bytes())
    world = json.loads((folder/'world.json').read_bytes())
    assert report['source_sha256'] == frontier['source_sha256']
    for name, digest in report['source_sha256'].items():
        assert sha((root/name).read_bytes()) == digest, name
    previews = json.loads((output/'before/map-preview-specs.json').read_bytes())
    assert all(MAPS[mid] == spec for mid,spec in previews.items())
    return dict(scope='T795 offline map113 registration, full grids, initial references and original pixels; no live acceptance',
        source=manifest['maps']['113'], label=MAPS['113']['label'],
        manifest_sha256=MANIFEST_SHA256,previous_manifest_sha256=sha(before),
        t791_frontier_sha256=sha(frontier_raw),source_sha256=report['source_sha256'],
        old_map_specs=previous['maps'],old_map_previews=previews,
        flags=report['flags'],preview=preview_positions(original,MAPS['113']),
        actual_resources=sorted({o['resource'] for o in original['objects']}),
        ordered_regions=report['region_metadata']['ordered_regions'],tail_hex=original['tail'].hex(),
        ground_frame_count=struct.unpack_from('<I',(root/'tile/12.tile').read_bytes())[0],
        textures=len(world['textures']),animated_objects=[o['id'] for o in original['objects'] if o['speed']],
        output_sha256={p.name:sha(p.read_bytes()) for p in sorted(folder.iterdir()) if p.is_file()},
        unverified=['Browser loading and appearance; real entry, movement and recovery',
                    '113 NPC/monster appearance and business; 114/116 routes',
                    'Map object animation, dynamic collision and Windows display/timing'])


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--evidence',type=Path,required=True)
    args=parser.parse_args()
    args.evidence.write_text(json.dumps(record(args.output_dir,args.client_root),ensure_ascii=False,sort_keys=True,indent=2)+'\n')
