#!/usr/bin/env python3
"""T869 bounded offline source check. Only output is stdout; no config/network."""
import hashlib, io, json, struct, sys, wave
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import CLIENT, CLIENT_ASM, HASHES, virtual_read
from protocol import crypt, TABLE
from ina import parse_ina_bytes
from fireball_effect import decode_marked_an
sha = lambda b: hashlib.sha256(b).hexdigest()
PINS = {
'MixMaster.exe':'666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a',
'data/script/skillinfo.sct':'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899',
'data/script/spl220.sct':'31149fe27c386a9cf45b1a340e0dc0cbdc76485d0ee4552174f12cd8a2d3cc53',
'data/script/spl221.sct':'5eb59ec5dc416e04980068c0715f2a3965e64336457af42b9895516eac2ba849',
'data/script/spl222.sct':'1e52d9a409b3823019e189ed01daff9acfb551dd188f922add070540e4182643',
'data/effect/0095.wav':'bfda132b4936c6ff754f2eb055ea39f82cc09c12bb7c50bb7c5eabc6713d69c8',
'data/sprite/ef120.an':'45c85fef967b2a10407293a901b74d48f2ba297aa63dc335fc27fe05c1f9fadc',
'data/sprite/ef120.ina':'25d1863c7393646160310f6a9d46d13e870a3b091c188ae9f10ae38ad70782e2',
'data/sprite/ef130.an':'654f18f01f61d95ead541e98b6c62d194871b88aff1417286c3a0b12ffff8f18',
'data/sprite/ef130.ina':'7700b4b58510f51ab519fddec35a4bbde5291b3e2e07f54cd9931c6cbbf5d23e',
'data/sprite/ef412.an':'b7083a467b1cac9d6c189bf048c93505f1d74efb4f39efe42fcd1a17df73a015',
'data/sprite/ef412.ina':'1c8f8be578932758fa9c1c9f5516acaa8c62c89082da505e5d61fa9da10b4090'}
raw = {n:(CLIENT.parent/n).read_bytes() for n in PINS}
for n,b in raw.items(): assert sha(b)==PINS[n], n
asm = CLIENT_ASM.read_bytes()
assert sha(asm)==HASHES['client_asm']
exe=raw['MixMaster.exe']
out=dict(task='T869',offline_only=True,original_windows_playback_verified=False,source_sha256=PINS,
         asm_sha256=sha(asm),scripts={},effects={},windows=[],reused=[])
for n in ['skillinfo','spl220','spl221','spl222']:
    txt=crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
    out['scripts'][n]=[l for l in txt.splitlines() if l.startswith('12\t')] if n=='skillinfo' else txt.splitlines()
assert out['scripts']['skillinfo'][0].split('\t')[3:5]==['220','221']
for n,res,drawpass,snd in [('spl220',120,1,95),('spl221',130,1,95),('spl222',412,4,0)]:
    rows=[list(map(int,l.split())) for l in out['scripts'][n][1:13]]
    assert [r[0] for r in rows]==[1,1,2,0,drawpass,0,2,0,1,0,snd,res]
    assert all(r[1:]==[0]*5 for r in rows)
for r,frames,pixels,steps in [('ef120',15,60825,30),('ef130',19,126588,38),('ef412',6,643202,31)]:
    ina=parse_ina_bytes(raw[f'data/sprite/{r}.ina'])
    assert ina['directions']==1 and ina['enabled']==[1]+[0]*7 and ina['banks']==[0]*8
    assert ina['strides']==[frames]+[0]*7 and [a['id'] for a in ina['actions']]==[0]
    action=ina['actions'][0]; assert action['direction_offsets']==[0] and len(action['steps'])==steps
    for st in action['steps']:
        assert st['events']==[-1]*5
        for i,layer in enumerate(st['layers']):
            assert layer['rotation']==0 and layer['raw_aux']==[0]*3 and layer['order']==[i]
            assert (0<=layer['frame']<frames and layer['flags']==32) if i==0 else (layer['frame']==-1 and layer['flags']==0)
    an=decode_marked_an(raw[f'data/sprite/{r}.an'],max_frames=frames,max_pixels=pixels)
    assert sum(len(f['pixels']) for f in an['frames'])==pixels
    counts=Counter(p[2] for f in an['frames'] for p in f['pixels'])
    overflow=sum(any(((color>>s)&31)+31*keep//30>31 for s in (10,5,0)) for f in an['frames'] for x,y,keep,color in f['pixels'])
    out['effects'][r]=dict(ina=ina,frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in an['frames']],pixels=pixels,
        keep_counts=dict(sorted(counts.items())),overflow_pixels_on_white=overflow,
        bounds=[min(f['x'] for f in an['frames']),min(f['y'] for f in an['frames']),max(f['x']+f['width'] for f in an['frames']),max(f['y']+f['height'] for f in an['frames'])])
with wave.open(io.BytesIO(raw['data/effect/0095.wav'])) as w:
    assert (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(22050,49376,2,2,'NONE')
    assert len(w.readframes(49376))==197504
out['sound']=dict(id=95,sample_rate=22050,sample_frames=49376,channels=2,sample_width=2)
for name in ['docs/evidence/t779-area-stun-presentation-source.json','docs/evidence/t750-original-source/evidence.json']:
    data=(ROOT/name).read_bytes(); ref=json.loads(data); windows=ref.get('windows',ref.get('anchors',[])); verified=0
    for w in windows:
        b=virtual_read(exe,int(w['va'],16),len(bytes.fromhex(w['hex'])))
        assert b.hex()==w['hex'] and sha(b)==w['sha256'],w.get('label')
        verified+=1
    out['reused'].append(dict(path=name,sha256=sha(data),verified_windows=verified))
specs=[('skill level loader',0x424dbe,0x424deb),('skill12 dispatch and center222',0x41aa80,0x41af1f),
('effect slot creation and sound',0x437910,0x437b15),('effect setup',0x435c70,0x435ee0),
('effect finite timer',0x436180,0x436210),('effect completion',0x435ee0,0x435fa0),
('effect following position',0x436870,0x436a00),('target posture',0x436531,0x436589),
('hero effect cleanup',0x419880,0x419991),('hero foreground pass',0x419b00,0x419b40),
('pet effect registration',0x417af0,0x417b4f),('pet foreground pass',0x4175b0,0x4175f0),
('pet effect cleanup',0x4177a0,0x417821),('pet effect clear',0x4173a0,0x4174e0),
('background double timer',0x478da0,0x478dd1),
('background draw',0x4790f0,0x4791a8),('scene draw order one',0x47b384,0x47b395),
('scene draw order two',0x47b504,0x47b528),('effect vtable',0x51c700,0x51c738)]
lines=[]
for l in asm.decode().splitlines():
    try:a=int(l.split()[0],16)
    except (ValueError,IndexError):continue
    lines.append((a,l))
for label,start,end in specs:
    b=virtual_read(exe,start,end-start)
    out['windows'].append(dict(label=label,va=hex(start),end_exclusive=hex(end),hex=b.hex(),sha256=sha(b),disassembly=[l for a,l in lines if start<=a<end]))
index=virtual_read(exe,0x41b028+12-2,1)[0]
assert struct.unpack('<I',virtual_read(exe,0x41affc+index*4,4))[0]==0x41ae4e
assert virtual_read(exe,0x41ae77,5)==b'\xb9'+struct.pack('<I',0x9876a8+222*0x278)
out['mapping']={'1':{'target_script':220,'target_resource':'ef120','center_script':222,'center_resource':'ef412'},'2':{'target_script':221,'target_resource':'ef130','center_script':222,'center_resource':'ef412'}}
out['source_windows_verified']=True
out['tool_sha256']={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in [Path(__file__).resolve(),ROOT/'tools/ina.py',ROOT/'tools/fireball_effect.py']}
print(json.dumps(out,ensure_ascii=False,indent=2))
