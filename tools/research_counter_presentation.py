#!/usr/bin/env python3
"""Bounded original skill 3 recheck, including all five self-cast levels."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'gateway')]
from build_counter_assets import build_pack, javascript, SOURCE_SHA256, LOWER_SOURCES
from evasion_effect import require
from protocol import crypt, TABLE
from research_inventory import virtual_read


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source_summary(client_root):
    root = Path(client_root)
    pack, wav = build_pack(root)
    exe = (root / 'MixMaster.exe').read_bytes()
    legacy = json.loads((ROOT / 'docs/evidence/t447-evasion-presentation.json').read_text())
    anchors = []
    # The same original handler, effect timer, target attachment, draw pass,
    # actor action, PCM loader and native RGB565 arithmetic are reused unchanged.
    for anchor in legacy['anchors']:
        raw = bytes.fromhex(anchor['hex'])
        require(sha(raw) == anchor['sha256'], 'Legacy anchor corrupt')
        require(virtual_read(exe, int(anchor['va'], 16), len(raw)) == raw, 'Original handler differs')
        anchors.append(anchor)
    # Unlike skill1's unsigned out-of-range default, skill3 indexes switch case10.
    index = virtual_read(exe, 0x41b029, 1)
    destination = virtual_read(exe, 0x41b024, 4)
    require(index == b'\x0a' and struct.unpack('<I', destination)[0] == 0x41aee7,
            'Skill3 no longer selects the single-effect default')
    for name, va, raw in [('skill3 switch index', 0x41b029, index),
                           ('case10 destination', 0x41b024, destination)]:
        anchors.append(dict(name=name, va=hex(va), hex=raw.hex(), sha256=sha(raw)))
    def rows(name):
        return [r.split('\t') for r in crypt((root / f'data/script/{name}.sct').read_bytes(),
                                             123, TABLE[500]).decode('gb18030').splitlines()]
    skill = next(r for r in rows('skillinfo') if r[0] == '3')
    script = rows('spl124')
    require(skill[2:8] == ['5','120','121','122','123','124'], 'Skill3 mapping differs')
    require(script[0][2:] == ['270','1','1','1','1','8','15','1','0','50','45','0','6000'], 'Header differs')
    require(script[1:13] == [[str(x),'0','0','0','0','0'] for x in
                            (1,1,2,0,1,0,2,0,1,0,91,270)], 'Effect slots differ')
    levels = []
    for level, number in enumerate((414,414,290,290,270),1):
        effect = pack if level==5 else pack['lower']['ef'+str(number)]
        body = rows('spl'+str(119+level))
        require(int(body[0][2])==number and int(body[0][11])==10*level and
                [int(r[0]) for r in body[11:13]]==[91,number], 'Counter level differs')
        levels.append(dict(level=level, effect=number, cost=int(body[0][11]),
                           hidden_steps=effect['steps'].count(-1),
                           effect_cleanup_ms=(len(effect['steps'])*2-1)*25))
    return dict(source_sha256={**SOURCE_SHA256,**LOWER_SOURCES}, skill3=skill, spl124=script, levels=levels,
                anchors=anchors, actor=pack['actor'], sound=pack['sound'], metadata=pack['metadata'],
                outputs={'counter-assets.js':sha(javascript(pack).encode()), '0091.wav':sha(wav)},
                limits=['Static source and offline tests only; no original Windows or live playback',
                        'skill3 self success only. Top-level metadata and actor describe the legacy level 5 sample.',
                        'Nonzero result value numbers and actual combat retaliation excluded'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--client-root', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = source_summary(args.client_root)
    if args.output:
        output = args.output.resolve()
        require(output.is_relative_to(ROOT / 'var/t842-assets'), 'Output must be under var/t842-assets')
        require(not args.output.is_symlink(), 'Unsafe output')
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(dict(status='PASS', outputs=result['outputs'], metadata=result['metadata'])))


if __name__ == '__main__':
    main()
