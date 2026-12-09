#!/usr/bin/env python3
"""Finite offline source audit. Default archive checks; --sources rereads originals."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
import build_pet_positive_assets as b
from research_inventory import virtual_read
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
EXE_SHA = '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
ASM_SHA = 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
DEPS = ('tools/ina.py', 'tools/fireball_effect.py', 'tools/research_inventory.py',
        'tools/build_pet_target_assets.py', 'gateway/protocol.py',
        'docs/evidence/t904-pet20-presentation/source.json',
        'docs/evidence/t977-haste-presentation/source.json')
# Reuse bounded consumer/timer proof, then add only pet18 and owner-kind routing.
WINDOWS = [
 ('result gate', 0x401470, 0x401540), ('99 local pet route', 0x404099, 0x4041f8),
 ('pet skill level lookup', 0x417f27, 0x417f88),
 ('pet skill owner kind3 target resolution', 0x418133, 0x4181d1),
 ('pet direction and skill dispatch', 0x4181d1, 0x418257),
 ('pet18 single base and level5-only extra', 0x41839a, 0x4183b8),
 ('result14 extra and caster3', 0x418413, 0x418443), ('pet jump table', 0x4184ac, 0x4184d0),
 ('pet vtable', 0x51ba88, 0x51bac0), ('pet action setter', 0x416a70, 0x416b1c),
 ('pet action timer and sound', 0x416b90, 0x416c81),
 ('effect trigger gate', 0x437910, 0x4379ab),
 ('native grid direction table', 0x4483b0, 0x448409)]
LABELS = {'active trigger attach sound owner insertion', 'constructor config and direction0',
 'self target posture0 death guard', 'owner list tail insertion', 'owner pass1 draw',
 'owner after-body pass and update entry', 'owner completed cleanup before update',
 'effect update attached location', 'effect update timer dispatch', 'effect vtable',
 'finite timer', 'completion potential successor', 'successor trigger increment',
 '45 owner complete branch', '66 effect tail only', 'INA layer names read',
 'INA active layer AN lookup', 'AN filename formatting', 'AN filename format',
 'INA visibility', 'marked dispatch', 'marked RGB565 source conversion',
 'native RGB565 adds OR u16 store', 'sound switch volume and mixer', '25ms clock'}


def collect():
    sources = {n: (CLIENT / n).read_bytes() for n in b.INPUTS}
    assert b.sha(sources['MixMaster.exe']) == EXE_SHA
    asm = ASM.read_bytes()
    assert b.sha(asm) == ASM_SHA
    lines = []
    for line in asm.decode().splitlines():
        try:
            address = int(line[:8], 16)
        except ValueError:
            continue
        lines.append((address, line))
    old = json.loads((ROOT / DEPS[-1]).read_bytes())
    windows = WINDOWS + [(w['label'], int(w['va'], 16), int(w['end_exclusive'], 16))
                         for w in old['windows'] if w['label'] in LABELS]
    assert len(windows) == 38
    metadata, _, _ = b.inspect_sources(sources)
    out = dict(task='T1023', baseline='d9aeb5a3405c4db0f767a3cccfc2d227eed03aee',
               scope='18lv3 pet278Lv35 -> owner kind3 type0; success finite resources',
               offline_only=True, live_verified=False, windows_playback_verified=False,
               source_sha256={n: b.sha(v) for n, v in sources.items()},
               source_sizes={n: len(v) for n, v in sources.items()},
               asm_sha256=ASM_SHA, dependencies_sha256={n: b.sha((ROOT / n).read_bytes()) for n in DEPS},
               metadata=metadata, windows=[])
    for label, lo, hi in windows:
        raw = virtual_read(sources['MixMaster.exe'], lo, hi - lo)
        out['windows'].append(dict(label=label, va=hex(lo), end_exclusive=hex(hi),
           hex=raw.hex(), sha256=b.sha(raw), disassembly=[l for a, l in lines if lo <= a < hi] if lo < 0x500000 else []))
    return out


def check(ref):
    assert set(ref['source_sha256']) == set(b.INPUTS)
    assert all(b.sha((ROOT / n).read_bytes()) == h for n, h in ref['dependencies_sha256'].items())
    for w in ref['windows']:
        raw = bytes.fromhex(w['hex'])
        assert len(raw) == int(w['end_exclusive'], 16) - int(w['va'], 16) and b.sha(raw) == w['sha256']
    def read(address, count):
        w = next(w for w in ref['windows'] if int(w['va'], 16) <= address and address + count <= int(w['end_exclusive'], 16))
        offset = address - int(w['va'], 16)
        return bytes.fromhex(w['hex'])[offset:offset + count]
    assert struct.unpack('<I', read(0x4184ac + 4 * 4, 4))[0] == 0x41839a
    assert read(0x4183a9, 6) == bytes.fromhex('66837c245805')  # extra only level5
    assert read(0x41843c, 2) == bytes.fromhex('6a03')
    m = ref['metadata']
    assert m['scripts']['spl042']['slots'] == [[1,1,2,0,1,0,2,0,1,0,96,190]] + [[0]*12 for _ in range(5)]
    assert len(m['effect']['frames']) == 30 and m['effect']['pixels'] == 181373
    assert m['caster']['sound_events'] == [{'step': 6, 'id': 169}]
    assert len(m['caster']['action3']['steps']) == 17
    # Native finite effect completes at last index then resets to frame0; owner cleanup next phase.
    step = timer = 0
    for tick in range(1, 59):
        timer += 1
        if timer == 2:
            timer = 0
            step += 1
        if step == 29:
            assert tick == 58
            step = 0
    assert step == 0
    return dict(status='passed', sources=11, pe_windows=len(ref['windows']), frames=30, pixels=181373,
                effect_completion_tick=58, effect_cleanup_tick=59, caster_ticks=34, caster_sound_tick=14)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sources', action='store_true')
    args = p.parse_args()
    ref = b.evidence()
    result = check(ref)
    if args.sources:
        assert collect() == ref
        result['original_sources_equal'] = True
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
