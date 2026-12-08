#!/usr/bin/env python3
"""T706 finite original NPC draw chain, frames and reproducible source evidence."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import struct
from build_npc_assets import MARKED_VERIFIED, digest, parse_npc, verify_exe, source_references, require
from build_npc_marked_assets import PROFILE
from effect import decode_effect_an, blend_rgb565
from ina import parse_ina_bytes
from research_inventory import virtual_read
from research_evasion_presentation import native_oracle

ROOT = Path(__file__).resolve().parents[1]
ASM_SHA256 = 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
RANGES = {
    'npc_ctor_vtable_kind6': (0x41ec7e, 0x41ecc5),
    'actor_constructor_chain': (0x450a90, 0x450ab2),
    'actor_default_visible_zero_effect_flags': (0x450db0, 0x450e46),
    'npc_vtable_first_six': (0x51bc20, 0x51bc38),
    'scene_normal_two_passes': (0x475cd8, 0x475d83),
    'npc_prepass_y_minus7': (0x41e8a0, 0x41e8e1),
    'prepass_marked_skip': (0x45ccb4, 0x45cce9),
    'prepass_draw_dispatch': (0x45cdda, 0x45ce16),
    'inherited_body_conditions': (0x451340, 0x451426),
    'body_normal_origin': (0x451426, 0x451459),
    'body_marked_or_ordinary': (0x45ba46, 0x45bac5),
    'npc_timing': (0x41e520, 0x41e5ce),
}
REUSED_RANGES = [(0x454d40, 0x454e05), (0x456050, 0x4562b8), (0x45ab5d, 0x45ac80)]


def native_evidence(exe, asm):
    verify_exe(exe)
    require(digest(asm) == ASM_SHA256, 'Changed disassembly source')
    old_raw = (ROOT/'tests/fixtures/t288-marked-map-draw/native-windows.json').read_bytes()
    require(digest(old_raw) == '4993b05050ba42d8c6404cee0987416fc02080537e6e6f5e19e4c452e5eb67f1',
            'Changed reused marked evidence')
    windows = []
    for name, (start,end) in RANGES.items():
        raw = virtual_read(exe,start,end-start)
        windows.append(dict(name=name,start=start,end=end,hex=raw.hex(),sha256=digest(raw)))
    for w in json.loads(old_raw)['windows']:
        if (w['start'],w['end']) in REUSED_RANGES:
            raw = bytes.fromhex(w['hex'])
            require(virtual_read(exe,w['start'],len(raw)) == raw and digest(raw) == w['sha256'],
                    'Reused native window differs')
            windows.append(dict(name='reused_t288_'+hex(w['start']), **{k:w[k] for k in ('start','end','hex','sha256')}))
    # Decode exact call targets, not inferred proximity or function names.
    targets = {}
    for va, expected in ((0x41ec7e,0x450a90),(0x41e8d9,0x45cc00),
                         (0x45144c,0x45b870),(0x45ba7e,0x456050),
                         (0x45ce08,0x456b20),(0x45bac0,0x455070)):
        raw=virtual_read(exe,va,5)
        require(raw[0] == 0xe8 and va+5+struct.unpack_from('<i',raw,1)[0] == expected, 'Native call differs')
        targets[hex(va)] = hex(expected)
    vtable=list(struct.unpack('<6I',virtual_read(exe,0x51bc20,24)))
    require(vtable[3:6] == [0x41e520,0x41e8a0,0x451340], 'NPC dispatch differs')
    require(virtual_read(exe,0x475d68,3) == b'\xff\x52\x10' and
            virtual_read(exe,0x475d7a,3) == b'\xff\x52\x14', 'Scene pass order differs')
    lines=asm.decode().splitlines()
    excerpts={name:[line for line in lines if re.match(r'^[0-9a-f]{8} ',line) and
              start<=int(line[:8],16)<end] for name,(start,end) in RANGES.items() if start<0x500000}
    return dict(exe_sha256=digest(exe),asm_sha256=digest(asm),windows=windows,
                calls=targets,vtable=[hex(v) for v in vtable],excerpts=excerpts,
                reused_evidence='T288 loader/color conversion/nonmirror RGB565; T447 register oracle')


def inspect(client_root, client_asm):
    root=Path(client_root)
    native=native_evidence((root/'MixMaster.exe').read_bytes(),Path(client_asm).read_bytes())
    actors={}
    for r, registry in MARKED_VERIFIED.items():
        for name,sha in registry['files'].items():
            require(digest((root/name).read_bytes()) == sha, 'Changed source: '+name)
        meta=parse_npc((root/f'data/script/N{r:04d}.sct').read_bytes(),r)
        source=f"np{registry['sprite']:03d}"
        ina=parse_ina_bytes((root/f'data/sprite/{source}.ina').read_bytes())
        bank=decode_effect_an((root/f'data/sprite/{source}.an').read_bytes())
        pairs={(p[3],p[2]) for f in bank['frames'] for p in f['pixels']}
        backgrounds=(0,0x20,0x7e0,0x1f,0xf800,0xffff,0x4208,0x7bef)
        for color,keep in pairs:
            for dest in backgrounds:
                require(blend_rgb565(color,keep,dest) == native_oracle(color,keep,dest), 'Pixel arithmetic differs')
        frames=[]
        for f in bank['frames']:
            frames.append({**{k:f[k] for k in ('index','x','y','width','height','records','source_offset',
                'next_offset','payload_bytes','payload_sha256','decoded_xy_keep_rgb555_sha256')},
                'recorded_pixels':len(f['pixels']),
                'recorded_black_pixels':sum(p[3] == 0 for p in f['pixels'])})
        actors[str(r)]=dict(metadata=meta, source_sha256=registry['files'],
            directions=ina['directions'],enabled=ina['enabled'],banks=ina['banks'],strides=ina['strides'],
            references=source_references(ina),frames=frames,
            pixels=sum(len(f['pixels']) for f in bank['frames']),
            keep_histogram={str(k):v for k,v in sorted(Counter(p[2] for f in bank['frames'] for p in f['pixels']).items())},
            black_writes=sum(p[3]==0 for f in bank['frames'] for p in f['pixels']),
            source_keep_pairs=len(pairs),arithmetic_comparisons=len(pairs)*len(backgrounds),
            maximum_destination_overflow_pixels=0)
    return dict(scope='Offline finite original code/source/pixel evidence; no Windows/browser/live execution',
        profile=PROFILE,native=native,actors=actors,
        decision=dict(prepass='NPC kind6 takes vtable+0x10 then +0x14; prepass skips marked AN entirely',
            body='normal unhighlighted inherited451340 calls45b870 with world-camera, no y-7',
            marked='AN-level marked flag selects456050 nonmirror; no alpha or color-key argument',
            blend='S5 + floor(D5*keep/30); dest green low bit discarded; no overflow in pinned banks',
            ordinary='body45ba85 also handles ordinary; y-7 alone belongs to the prepass, not body',
            mixed='marked flag is AN-wide/sticky. Mixed AN would route through marked decoder; unsupported, not safe',
            old29='unchanged. Their standalone atlas at y-7 does not establish full original two-pass composition; '
                  'ordinary shadow/projection/selection paths remain a separate unaccepted presentation item'))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root',type=Path,required=True)
    parser.add_argument('--client-asm',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(inspect(args.client_root,args.client_asm),ensure_ascii=False,indent=2))
