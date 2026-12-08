"""T750 offline, read-only source probe. Writes only this task's var directory."""
import argparse
import hashlib
import json
import sys
import types
import wave
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / 'tools'), str(REPO / 'gateway')]
from protocol import crypt, TABLE
from ina import parse_ina_bytes
import fireball_effect
from research_inventory import virtual_read

ROOT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', required=True, type=Path)
OUT = parser.parse_args().output.resolve()
if OUT.parent != REPO / 'var':
    parser.error('output must be a fresh direct child of repository var')
OUT.mkdir(exist_ok=False)
sha = lambda b: hashlib.sha256(b).hexdigest()
exe = (ROOT / 'MixMaster.exe').read_bytes()
asm = ASM.read_bytes()
assert sha(exe) == '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
assert sha(asm) == 'baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
result = {'source_sha256': {'MixMaster.exe': sha(exe), 'client-disassembly.txt': sha(asm)},
          'scripts': {}, 'effects': {}, 'sounds': {}, 'anchors': []}

def read(name):
    b = (ROOT / name).read_bytes()
    result['source_sha256'][name] = sha(b)
    return b

for name in ['skillinfo', 'Sound', 'etcspl007'] + [f'spl{i}' for i in range(130, 136)]:
    s = crypt(read(f'data/script/{name}.sct'), 123, TABLE[500]).decode('gb18030')
    if name == 'skillinfo': s = '\n'.join(l for l in s.splitlines() if l.startswith('4\t'))
    if name == 'Sound': s = '\n'.join(l for l in s.splitlines() if l in ['81\t92', '82\t93'])
    result['scripts'][name] = s

# Research-only function clone. The proven marked-pixel algorithm is unchanged;
# only private caps accommodate ef170's 26 frames. No shared module/file mutation,
# production profile registration, or production builder invocation occurs.
scope = dict(fireball_effect.decode_fireball_an.__globals__)
scope.update(MAX_FRAMES=26, MAX_PIXELS=1_000_000)
decode = types.FunctionType(fireball_effect.decode_fireball_an.__code__, scope,
                            'research_decode_26', fireball_effect.decode_fireball_an.__defaults__)
decode.__kwdefaults__ = dict(fireball_effect.decode_fireball_an.__kwdefaults__)
for name in ['ef170', 'ef171']:
    ina = parse_ina_bytes(read(f'data/sprite/{name}.ina'))
    an = decode(read(f'data/sprite/{name}.an'))
    actions = []
    assert ina['directions'] == 1 and ina['enabled'] == [1] + [0] * 7
    for a in ina['actions']:
        assert a['direction_offsets'] == [0]
        for s in a['steps']:
            assert s['events'] == [-1] * 5
            for j, layer in enumerate(s['layers']):
                assert layer['order'] == [j] and layer['rotation'] == 0 and layer['raw_aux'] == [0] * 3
                if j: assert layer['frame'] == -1 and layer['flags'] == 0
        actions.append({'id': a['id'], 'steps': [dict(frame=s['layers'][0]['frame'],
                        flags=s['layers'][0]['flags']) for s in a['steps']]})
    counts = Counter(p[2] for f in an['frames'] for p in f['pixels'])
    overflow = sum(any(((c >> s) & 31) + 31 * k // 30 > 31 for s in [10, 5, 0])
                   for f in an['frames'] for _, _, k, c in f['pixels'])
    result['effects'][name] = {
        'directions': ina['directions'], 'enabled': ina['enabled'], 'banks': ina['banks'],
        'strides': ina['strides'], 'actions': actions,
        'frames': [{k: v for k, v in f.items() if k not in ['pixels', 'record_stream']}
                   for f in an['frames']],
        'pixels': sum(counts.values()), 'keep_counts': dict(sorted(counts.items())),
        'overflow_pixels_on_white': overflow}
for sound in [92, 93]:
    name = f'data/effect/{sound:04}.wav'
    read(name)
    with wave.open(str(ROOT / name)) as w:
        result['sounds'][str(sound)] = dict(channels=w.getnchannels(), sample_rate=w.getframerate(),
                                          frames=w.getnframes(), sample_width=w.getsampwidth())

monster_text = crypt(read('data/script/monster.sct'), 123, TABLE[500]).decode('gb18030')
row = next(l for l in monster_text.splitlines() if l.startswith('373\t'))
assert row.split('\t')[2] == '270'
target_ina = parse_ina_bytes(read('data/sprite/mh270.ina'))
action = next(a for a in target_ina['actions'] if a['id'] == 2)
result['actual_target_pose'] = dict(row=row, ina='mh270.ina', directions=target_ina['directions'],
    banks=target_ina['banks'], enabled=target_ina['enabled'], action=action)

windows = [
    ('result1/result14 select slot1 active and extra resist effect', 0x41aeaa, 0x41af1f),
    ('etcspl type2 table initialization', 0x424ae9, 0x424b09),
    ('etcspl filename type switch', 0x436c40, 0x436c88),
    ('type switch table', 0x43784c, 0x43785c),
    ('etcspl filename', 0x51c788, 0x51c7a8),
    ('completion mark and branch', 0x435ee0, 0x435f00),
    ('completion type1 branch', 0x435f4e, 0x435fa9),
    ('completion branch table', 0x436150, 0x436160),
    ('resolved objects then trigger+1', 0x437ff3, 0x43801e),
    ('active and exact trigger gate', 0x437990, 0x4379ab),
    ('attached sound and owner list', 0x437a60, 0x437ae8),
    ('timer completion', 0x436180, 0x4361dd),
    ('owner cleanup/update', 0x4177c0, 0x417821),
    ('owner destructor', 0x4176be, 0x4176d8),
    ('effect destructor', 0x435c10, 0x435c65),
    ('owner effect deletion', 0x417420, 0x417495),
    ('pass1 draw', 0x4175b0, 0x4175f0),
    ('monster45 skill flag only', 0x40d4f3, 0x40d54f),
    ('global sound entry', 0x4218e0, 0x421901),
    ('mixer track selection/start', 0x453f60, 0x45403b),
]
lines = []
for l in asm.decode().splitlines():
    try: address = int(l.split()[0], 16)
    except (ValueError, IndexError): continue
    lines.append((address, l))
for label, start, end in windows:
    b = virtual_read(exe, start, end - start)
    result['anchors'].append(dict(label=label, va=hex(start), end_exclusive=hex(end),
                                  sha256=sha(b), hex=b.hex()))
    (OUT / ('window-' + hex(start)[2:] + '.txt')).write_text(
        '\n'.join(l for address, l in lines if start <= address < end) + '\n')
(OUT / 'evidence.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'effects': {n: {'frames': len(e['frames']), 'pixels': e['pixels'],
                 'keep30': e['keep_counts'].get(30, 0), 'overflow': e['overflow_pixels_on_white'],
                 'steps': len(e['actions'][0]['steps']),
                 'visible_steps': [i for i, s in enumerate(e['actions'][0]['steps']) if (s['flags'] & 240) > 16]}
                 for n, e in result['effects'].items()},
                 'evidence_sha256': sha((OUT / 'evidence.json').read_bytes())}, ensure_ascii=False))
