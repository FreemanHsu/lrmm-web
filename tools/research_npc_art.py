#!/usr/bin/env python3
"""Replay bounded NPC383 mapping/timing evidence; never reads configuration."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from build_npc_assets import VERIFIED, parse_npc, verify_exe, source_references
from ina import parse_ina_bytes
from research_inventory import virtual_read

ASM_SHA256 = 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
RANGES = {
    'sct_mapping': (0x4215d0, 0x4216cf),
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


def inspect(client_root, client_asm):
    client_root = Path(client_root)
    exe = (client_root/'MixMaster.exe').read_bytes()
    verify_exe(exe)
    asm = Path(client_asm).read_bytes()
    if hashlib.sha256(asm).hexdigest() != ASM_SHA256:
        raise ValueError('Unreviewed client disassembly')
    hashes = {'MixMaster.exe': hashlib.sha256(exe).hexdigest(), 'client-disassembly.txt': ASM_SHA256}
    blobs = {}
    for name, expected in VERIFIED[383]['files'].items():
        blob = (client_root/name).read_bytes()
        if hashlib.sha256(blob).hexdigest() != expected:
            raise ValueError('Changed original NPC source: '+name)
        hashes[name] = expected
        blobs[name] = blob
    metadata = parse_npc(blobs['data/script/N0383.sct'], 383)
    ina = parse_ina_bytes(blobs['data/sprite/np028.ina'])
    excerpts = {}
    lines = asm.decode().splitlines()
    for name, (start, end) in RANGES.items():
        excerpts[name] = [line for line in lines if re.match(r'^[0-9a-f]{8} ',line)
                          and start <= int(line[:8],16) < end]
    return dict(scope='NPC383 only, static evidence; no Windows/live acceptance',
                source_sha256=hashes, mapping=metadata,
                references=source_references(ina), excerpts=excerpts,
                code_sha256={name: hashlib.sha256(virtual_read(exe,start,end-start)).hexdigest()
                             for name,(start,end) in RANGES.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--client-asm', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.client_root,args.client_asm), ensure_ascii=False, indent=2))
