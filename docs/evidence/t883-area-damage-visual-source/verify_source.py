#!/usr/bin/env python3
"""T883 bounded offline delta probe. Writes only JSON to stdout; run with -B."""
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import wave
from collections import Counter

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_effect_timing import PE
from protocol import crypt, TABLE
from ina import parse_ina_bytes
from fireball_effect import decode_marked_an

CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sha = lambda b: hashlib.sha256(b).hexdigest()
REFS = {
 'docs/evidence/t766-fireball-level-source.json': '912479fbbe29c527fc1768df41142620b3d1bcd3aa2b5f26c2ce1e39a8429235',
 'docs/evidence/t770-target-action-source.json': 'ccad40c8237884f1f7de33820876dd52f348cd8b6899ab105c98b88d40c404be',
 'docs/evidence/t869-area-heal-visual-source/source.json': 'b7b0f04c80692c0e6521f61a75bac1438f16eca05ac2f6135ab8f2752823303c',
 'docs/evidence/t875-area-damage-source/source.json': 'a126a7c0225905c7287fe1b4773473055d1304ecc571e2bea567f94e700d0f16',
}
refs = {}
for name, digest in REFS.items():
    b=(ROOT/name).read_bytes(); assert sha(b)==digest, name
    refs[name]=json.loads(b)
low, action4, heal, damage = refs.values()
PINS = dict(low['source_sha256'])
PINS.update({
 'data/script/skillinfo.sct':'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899',
 'data/script/spl230.sct':'ecbde9f7005feb3835e9bd16d5a648743feb7fcf7f1e93414cc67c49b94e4758',
 'data/script/spl231.sct':'264e3696058d043d3ebee54d472a1ea3a83630bae157bfc80df9d0281763e682',
 'data/script/spl232.sct':'f72b6de11bb60bc37dd957fd4842b20e48e5ad763331b603040ee63b3ca83746',
 'data/sprite/ef296.an':'eae9b27ceaba791a3e74632d1343df947a1d241f098ed633ca9ec773d6500dde',
 'data/sprite/ef296.ina':'0447ae00f0efc5fe3aa49c0b421338a3f572cd29eadca1b3fcdcbd98365e8725',
 'data/effect/0219.wav':'fea46702c3981fa82ac113796f584bf57ae03f942dce526683a1546143880f15',
})
raw={n:(CLIENT/n).read_bytes() for n in PINS}
for n,b in raw.items(): assert sha(b)==PINS[n], n
asm=ASM.read_bytes(); assert sha(asm)==low['asm_sha256']
pe=PE(raw['MixMaster.exe'])
reused=[]
for name, ref in refs.items():
    windows=[w for w in ref['windows'] if int(w.get('va',w.get('start')),16)<0x600000]
    for w in windows:
        b=pe.read(int(w.get('va',w.get('start')),16),len(bytes.fromhex(w['hex'])))
        assert b.hex()==w['hex'] and sha(b)==w['sha256'], w['label']
    reused.append(dict(path=name,sha256=REFS[name],client_windows_verified=len(windows)))
out=dict(task='T883',baseline='9deea8d1',offline_only=True,live_verified=False,
    original_windows_playback_verified=False,source_sha256=PINS,asm_sha256=sha(asm),
    reused=reused,scripts={},windows=[])
for n in (230,231,232):
    txt=crypt(raw[f'data/script/spl{n}.sct'],123,TABLE[500]).decode('gb18030')
    rows=txt.splitlines(); numeric=[list(map(int,r.split())) for r in rows[1:13]]
    assert len(numeric)==12 and all(len(r)==6 for r in numeric)
    slots=[list(s) for s in zip(*numeric)]
    assert int(rows[0].split()[8])==15
    out['scripts'][str(n)]=dict(plaintext=txt,slots=slots,projectile_speed=15)
assert out['scripts']['230']['slots']==low['scripts'][0]['slots']==low['scripts'][1]['slots']
assert out['scripts']['231']['slots']==low['scripts'][2]['slots']==low['scripts'][3]['slots']
assert out['scripts']['232']['slots']==[[1,1,2,0,4,0,2,0,1,0,219,296]]+[[0]*12 for _ in range(5)]
skill_rows=crypt(raw['data/script/skillinfo.sct'],123,TABLE[500]).decode('gb18030').splitlines()
out['skill13_row']=next(r for r in skill_rows if r.startswith('13\t'))
assert out['skill13_row'].split()[3:5]==['230','231']
dispatch=pe.read(0x41b028+13-2,1)[0]
assert pe.u32(0x41affc+4*dispatch)==0x41ae7e
assert pe.read(0x41aea3,5)==b'\xb9'+struct.pack('<I',0x9876a8+232*0x278)
ina=parse_ina_bytes(raw['data/sprite/ef296.ina'])
assert ina['directions']==1 and ina['banks']==[0]*8 and ina['enabled']==[1]+[0]*7
assert ina['strides']==[13]+[0]*7 and [a['id'] for a in ina['actions']]==[0]
act=ina['actions'][0]; assert act['direction_offsets']==[0]
frames_by_step=[i for i,n in enumerate([4,4,4,6,5,4,4,4,4,4,4,4,5]) for _ in range(n)]
assert len(frames_by_step)==56
assert [s['layers'][0]['frame'] for s in act['steps']]==frames_by_step
for step_index, step in enumerate(act['steps']):
    assert step['events']==([219,-1,-1,-1,-1] if step_index==18 else [-1]*5)
    for i,l in enumerate(step['layers']):
        assert l['order']==[i] and l['rotation']==0 and l['raw_aux']==[0]*3
        assert l['flags']==(32 if i==0 else 0) and (i==0 or l['frame']==-1)
an=decode_marked_an(raw['data/sprite/ef296.an'],max_frames=13,max_pixels=562739)
assert len(an['frames'])==13 and sum(len(f['pixels']) for f in an['frames'])==562739
counts=Counter(p[2] for f in an['frames'] for p in f['pixels'])
overflow=sum(any(((color>>s)&31)+31*keep//30>31 for s in (10,5,0)) for f in an['frames'] for x,y,keep,color in f['pixels'])
assert overflow==17358
out['center_effect']=dict(resource='ef296',ina=ina,
    frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in an['frames']],
    recorded_pixels=562739,keep_counts=dict(sorted(counts.items())),overflow_pixels_on_white=overflow,
    bounds=[min(f['x'] for f in an['frames']),min(f['y'] for f in an['frames']),max(f['x']+f['width'] for f in an['frames']),max(f['y']+f['height'] for f in an['frames'])],
    completion_step=55,completion_frame=0,timer_calls_per_tick=2,ticks_per_step=2,nominal_complete_ms=1375)
sound_txt=crypt(raw['data/script/Sound.sct'],123,TABLE[500]).decode('gb18030')
sound_rows=[list(map(int,r.split())) for r in sound_txt.splitlines()]
assert len(sound_rows)==189 and all(len(r)==2 for r in sound_rows)
assert not any(r[1]==219 for r in sound_rows)
assert all(any(r[1]==n for r in sound_rows) for n in (85,86,87))
with wave.open(io.BytesIO(raw['data/effect/0219.wav'])) as w:
    assert (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(22050,22048,1,2,'NONE')
    assert len(w.readframes(22048))==44096
out['sound219']=dict(script_request=219,ina_event=dict(step=18,events=[219,-1,-1,-1,-1]),file_exists=True,sample_rate=22050,sample_frames=22048,channels=1,sample_width=2,
    loaded_by_sound_sct=False,web_playback_enabled=False,reason='fixed Sound.sct omits slot219; do not add audible playback from file presence')
out['sound_table_rows']=sound_rows
lines=[]
for l in asm.decode().splitlines():
    try:address=int(l[:8],16)
    except ValueError:continue
    lines.append((address,l))
loader_calls=[l for a,l in lines if 'call 0x453ee0' in l]
assert loader_calls==['00421340 call 0x453ee0']
out['sound_loader_direct_calls']=loader_calls
for label,start,end in [
    ('Sound.sct loader second column and filename',0x4212f4,0x421345),
    ('sound slot allocation and zero fill',0x45418e,0x45423f),
    ('sound load writes slot',0x453ee0,0x453f4f),
    ('effect sound switch',0x4218e0,0x421901),
    ('play rejects missing slot',0x453f60,0x453fa2),
]:
    b=pe.read(start,end-start)
    out['windows'].append(dict(label=label,va=hex(start),end_exclusive=hex(end),hex=b.hex(),sha256=sha(b),disassembly=[l for a,l in lines if start<=a<end]))
assert pe.read(0x51bd2c,24).split(b'\0')[0]==b'.\\data\\effect\\%04d.wav'
out['sound_filename_format']='.\\data\\effect\\%04d.wav'
out['tool_sha256']={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in [Path(__file__).resolve(),ROOT/'tools/ina.py',ROOT/'tools/fireball_effect.py']}
print(json.dumps(out,ensure_ascii=False,indent=2))
