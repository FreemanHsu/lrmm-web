#!/usr/bin/env python3
"""Replay reviewed NPC mapping/timing evidence; never reads configuration."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from build_npc_assets import VERIFIED, parse_npc, verify_exe, source_references, require
from ina import parse_ina_bytes
from research_inventory import virtual_read
from research_core_icons import an_frames, pixels

ASM_SHA256 = 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
RANGES = {
    'sct_mapping': (0x4215d0, 0x4216cf),
    'sct_type_body_menu': (0x4216cf, 0x4217ce),
    'kind5_sprite': (0x4115e3, 0x411653),
    'npc_registration_and_loader': (0x42d550, 0x42d669),
    'np_loader_case': (0x45aec6, 0x45aed1),
    'npc_update': (0x41e520, 0x41e5ce),
    'npc_draw_offset': (0x41e8a0, 0x41e8e1),
    'npc_tick_dispatch': (0x478dd1, 0x478dff),
    'scene_tick': (0x47c8b9, 0x47c8c0),
    'clock_config': (0x42f608, 0x42f614),
    'tick_period': (0x44d740, 0x44d74e),
    'scheduler': (0x44d780, 0x44d7df),
    'npc_ina_draw': (0x45cc80, 0x45ce16),
}


def inspect(client_root, client_asm, resources=None):
    resources = tuple(VERIFIED) if resources is None else tuple(resources)
    require(resources and len(set(resources)) == len(resources), 'Empty/duplicate NPC selection')
    require(all(type(r) is int and r in VERIFIED for r in resources), 'Unreviewed NPC resource')
    client_root = Path(client_root)
    exe = (client_root/'MixMaster.exe').read_bytes()
    verify_exe(exe)
    asm = Path(client_asm).read_bytes()
    if hashlib.sha256(asm).hexdigest() != ASM_SHA256:
        raise ValueError('Unreviewed client disassembly')
    hashes = {'MixMaster.exe': hashlib.sha256(exe).hexdigest(), 'client-disassembly.txt': ASM_SHA256}
    mappings = {}
    for resource in resources:
        registry = VERIFIED[resource]
        blobs = {}
        for name, expected in registry['files'].items():
            blob = (client_root/name).read_bytes()
            if hashlib.sha256(blob).hexdigest() != expected:
                raise ValueError('Changed original NPC source: '+name)
            hashes[name] = expected
            blobs[name] = blob
        metadata = parse_npc(blobs[f'data/script/N{resource:04d}.sct'], resource)
        require((metadata['sprite'], metadata['menu_type']) ==
                (registry['sprite'], registry['menu_type']), 'NPC mapping changed')
        ina = parse_ina_bytes(blobs[f"data/sprite/np{metadata['sprite']:03d}.ina"])
        banks = {}
        for name in {ina['names'][i] for i,e in enumerate(ina['enabled']) if e}:
            frames = an_frames(blobs[f'data/sprite/{name}.an'])
            # Independent scanline decoder: retain source-word evidence, not
            # exported RGB or atlas-derived expected pixels.
            banks[name] = [None if frame is None else dict(
                bounds=[frame[k] for k in ('x', 'y', 'w', 'h')],
                source_pixels_sha256=hashlib.sha256(json.dumps(list(pixels(frame)),
                    separators=(',', ':')).encode()).hexdigest(),
                opaque_pixels=sum(1 for _ in pixels(frame))) for frame in frames]
        mappings[f'npc:{resource}'] = dict(metadata=metadata,
            directions=ina['directions'], enabled=ina['enabled'], names=ina['names'],
            strides=ina['strides'], banks=ina['banks'],
            references=source_references(ina), an_frames=banks)
    excerpts = {}
    lines = asm.decode().splitlines()
    for name, (start, end) in RANGES.items():
        excerpts[name] = [line for line in lines if re.match(r'^[0-9a-f]{8} ',line)
                          and start <= int(line[:8],16) < end]
    return dict(scope='Reviewed NPC art only, static evidence; no service/browser/Windows/live acceptance',
                resources=list(resources), source_sha256=hashes, mappings=mappings,
                excerpts=excerpts,
                code_sha256={name: hashlib.sha256(virtual_read(exe,start,end-start)).hexdigest()
                             for name,(start,end) in RANGES.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--client-asm', type=Path, required=True)
    parser.add_argument('--resource', type=int, action='append')
    args = parser.parse_args()
    print(json.dumps(inspect(args.client_root,args.client_asm,args.resource), ensure_ascii=False, indent=2))
