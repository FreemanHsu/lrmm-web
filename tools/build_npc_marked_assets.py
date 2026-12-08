#!/usr/bin/env python3
"""Pinned np618/np620 body-pass sparse RGB565 export; no PNG or config reads."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
from build_npc_assets import (MARKED_VERIFIED, EXE_SHA256, digest, npc_key,
                              parse_npc, source_references, verify_exe, require)
from effect import decode_effect_an
from ina import parse_ina_bytes

ROOT = Path(__file__).resolve().parents[1]
PROFILE = '1707-npc618-620-marked-rgb565-v1'
OUTPUTS = ('npc-marked-assets.json', 'npc-marked-assets.js')


def build_actors(client_root):
    root = Path(client_root)
    verify_exe((root/'MixMaster.exe').read_bytes())
    actors = {}
    for resource, registry in MARKED_VERIFIED.items():
        blobs = {name: (root/name).read_bytes() for name in registry['files']}
        for name, raw in blobs.items():
            require(digest(raw) == registry['files'][name], 'Changed source: '+name)
        meta = parse_npc(blobs[f'data/script/N{resource:04d}.sct'], resource)
        require((meta['sprite'], meta['menu_type'], meta['loop_delay_flag'], meta['raw_field4']) ==
                (registry['sprite'], 51, 0, 0), 'Unexpected marked NPC metadata')
        source = f"np{meta['sprite']:03d}"
        ina = parse_ina_bytes(blobs[f'data/sprite/{source}.ina'])
        require(ina['directions'] == 1 and ina['enabled'] == [1]+[0]*7 and
                ina['banks'] == [0]*8 and ina['strides'] == [30]+[0]*7 and
                [a['id'] for a in ina['actions']] == [0], 'Unsupported marked NPC INA')
        refs = source_references(ina)
        require(list(refs) == ['0:0'] and len(refs['0:0']) == 30, 'Unexpected NPC timeline')
        for i, ref in enumerate(refs['0:0']):
            require(ref['parts'] == [dict(layer=0, order=0, frame=i, mirror=False, an=source)],
                    'Unsupported marked NPC layer/frame/mirror')
        # Reuse the established strict decoder. Both pinned banks fit its existing
        # keep<=29/nonoverflowing subset; do not relax selfheal/evasion/map profiles.
        decoded = decode_effect_an(blobs[f'data/sprite/{source}.an'])
        require(len(decoded['frames']) == 30, 'Unexpected NPC frame count')
        textures = []
        for f, ref in zip(decoded['frames'], refs['0:0']):
            require(0 < f['width'] < 512 and 0 < f['height'] < 512 and
                    all(6 <= p[2] <= 29 for p in f['pixels']), 'Unexpected pinned frame subset')
            textures.append(dict(dx=f['x'], dy=f['y'], w=f['width'], h=f['height'],
                source_bounds=[f['x'], f['y'], f['x']+f['width'], f['y']+f['height']],
                anchor=[-f['x'], -f['y']], parts=ref['parts'], pixels=f['pixels'],
                decoded_xy_keep_rgb555_sha256=f['decoded_xy_keep_rgb555_sha256']))
        key = npc_key(resource)
        actors[key] = dict(schema_version=1, key=key, resource=resource, source=source,
            name=meta['name'], profile=PROFILE, directions=1, placement_offset=[0, 0],
            clips={'0:0': dict(steps=[dict(texture=i, ms=50, ina_step=i) for i in range(30)],
                duration=1500, ina_steps=30, loop_delay_ms=0)}, textures=textures,
            source_references=refs, source_sha256={'MixMaster.exe': EXE_SHA256, **registry['files']},
            timing=dict(tick_ms=25, ticks_per_step=2, loop_delay_ms=0,
                basis='41e520; first 30 steps then immediate frame0, SCT loop flag0',
                phase_verified=False),
            draw=dict(pass_index=1, body='451340 -> 45b870 -> 456050',
                skipped_prepass='41e8a0 -> 45cc00; AN marked gate45ccd3',
                pixel_fields=['x', 'y', 'keep', 'rgb555'], alpha=False, color_key=False),
            limitations=['Only two pinned single-layer/nonmirror NPC banks.',
                'RGB565 reference on opaque scene; active Windows display mode unverified.',
                'Browser/live/Windows appearance and initial animation phase remain unverified.',
                'No NPC interaction/service authorization.'])
    return actors


def javascript(actors):
    payload = json.dumps(actors, ensure_ascii=True, separators=(',', ':'))
    for char, escaped in (('<', '\\u003c'), ('>', '\\u003e'), ('&', '\\u0026')):
        payload = payload.replace(char, escaped)
    return ('/* Original NPC marked body-pass sparse writes, never alpha PNG. */\n'
            '(function(root){"use strict";const actors='+payload+';\n'
            'root.NPC_MARKED_ASSETS=actors;\n'
            'if(typeof module!=="undefined"&&module.exports)module.exports=actors;\n'
            '})(typeof window!=="undefined"?window:globalThis);\n')


def build_npc_marked_assets(client_root, output_dir):
    source, output = Path(client_root).resolve(), Path(output_dir).resolve()
    require(output == ROOT.resolve()/'web' or output.is_relative_to(ROOT.resolve()/'var'),
            'Output must be this checkout web cache or under var')
    require(not output.is_relative_to(source) and not source.is_relative_to(output), 'Output overlaps original')
    require(all(not (output/name).is_symlink() for name in OUTPUTS), 'Output file is a symlink')
    # Authenticate/decode every bank before publishing either output.
    actors = build_actors(source)
    payloads = [json.dumps(actors, ensure_ascii=False, separators=(',', ':'))+'\n', javascript(actors)]
    output.mkdir(parents=True, exist_ok=True)
    for name, payload in zip(OUTPUTS, payloads):
        (output/name).write_text(payload, encoding='utf-8')
    return actors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    result = build_npc_marked_assets(args.client_root, args.output_dir)
    print(json.dumps({key: dict(source=a['source'], textures=len(a['textures']),
          recorded_pixels=sum(len(t['pixels']) for t in a['textures'])) for key,a in result.items()}))
