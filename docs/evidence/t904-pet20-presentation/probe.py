#!/usr/bin/env python3
"""T904 bounded offline archive/synthetic checks; --sources also rereads original files.
No config, credentials, SQL, API, network, cache or game I/O; stdout only.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import struct
import sys
import wave
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'gateway')]
from research_inventory import virtual_read
from ina import parse_ina_bytes, resolve
from fireball_effect import decode_marked_an
from protocol import crypt, TABLE
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
SHA = lambda b: hashlib.sha256(b).hexdigest()
WINDOWS = [
 ('result gate and result0/1 dispatch',0x401470,0x401540),
 ('99 local caster and level route',0x404099,0x4041f8),
 ('9A pet route',0x40f4b9,0x40f5c0),
 ('pet skill lookup and monster result',0x417f27,0x418084),
 ('pet direction and skill dispatch',0x4181d1,0x418257),
 ('pet20 lv1/2 extra185',0x418370,0x41839a),
 ('pet result14 extra and caster3',0x418413,0x418443),
 ('pet skill jump table',0x4184ac,0x4184d0),
 ('monster virtual table',0x51ba88,0x51bac0),
 ('monster action setter',0x416a70,0x416b1c),
 ('monster action timer and sound',0x416b90,0x416c81),
 ('target effects after body',0x4175b0,0x4175f2),
 ('target effect timer and cleanup',0x4177a0,0x417821),
 ('effect finite timer',0x436180,0x4361e0),
 ('effect static anchor and direction',0x436363,0x4363f3),
 ('effect posture',0x436531,0x436589),
 ('effect active trigger',0x437910,0x4379ab),
 ('effect attach sound and list order',0x437a35,0x437b0d),
 ('append target effect',0x417af0,0x417b40),
]
INPUTS = ['MixMaster.exe','data/script/skillinfo.sct','data/script/monster.sct','data/script/Sound.sct',
 'data/script/spl061.sct','data/script/spl185.sct','data/script/etcspl007.sct'] + [
 f'data/sprite/{n}.{e}' for n in ('ef090','ef091','ef308','mh137','mh067') for e in ('an','ina')
] + [f'data/effect/{n:04}.wav' for n in (97,148,190)]
DEPENDENCIES = ['tools/research_inventory.py','tools/ina.py','tools/fireball_effect.py',
 'tools/build_gameplay_assets.py','web/gameplay-ui.js','web/low-fireball-presentation.js',
 'web/area-damage-presentation.js','tools/build_area_damage_assets.py',
 'docs/evidence/t894-pet-skill-source/source.json',
 'docs/evidence/t770-target-action-source.json',
 'docs/evidence/t883-area-damage-visual-source/source.json']

def ordinary(raw):
    """Bounded ordinary RGB555 AN subset used by ef308; no Pillow/config import."""
    count, = struct.unpack_from('<I',raw)
    assert count == 9
    p=4; frames=[]
    for i in range(count):
        start=p;x,y,w,h,size=struct.unpack_from('<hhHHI',raw,p);p+=12
        assert ((i==0 and (x,y,w,h,size)==(-30,-100,0,0,2)) or (0<w<=512 and 0<h<=512)) and 2<=size<=len(raw)-p
        payload=raw[p:p+size];p+=size;q=2;px=py=0;pixels=[]
        while q<len(payload):
            op,=struct.unpack_from('<H',payload,q);q+=2
            if op==0:
                skip,=struct.unpack_from('<H',payload,q);q+=2;px+=skip;assert px<=w
            elif op==65535:
                width,=struct.unpack_from('<H',payload,q);q+=2
                assert width==px==w and py<h;px=0;py+=1
            else:
                assert py<h and px+op<=w and q+op*2<=len(payload)
                for color in struct.unpack_from('<'+'H'*op,payload,q):
                    pixels.append((px,py,color));px+=1
                q+=op*2
        assert q==len(payload) and py==h and px==0
        decoded=b''.join(struct.pack('<HHH',*v) for v in pixels)
        frames.append(dict(index=i,x=x,y=y,width=w,height=h,source_offset=start,next_offset=p,
            pixels=len(pixels),payload_sha256=SHA(payload),decoded_xy_rgb555_sha256=SHA(decoded)))
    assert p==len(raw)
    return frames

def collect():
    raw={n:(CLIENT/n).read_bytes() for n in INPUTS}
    assert SHA(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
    asm=ASM.read_bytes();assert SHA(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
    lines=[]
    for line in asm.decode().splitlines():
        try:addr=int(line[:8],16)
        except ValueError:continue
        lines.append((addr,line))
    out=dict(task='T904',baseline='4c2f9349052900af22e43e9f7f7b8e0044f77585',offline_only=True,
        live_verified=False,windows_playback_verified=False,client_root=str(CLIENT),asm_path=str(ASM),
        asm_sha256=SHA(asm),source_sha256={n:SHA(b) for n,b in raw.items()},
        dependencies_sha256={n:SHA((ROOT/n).read_bytes()) for n in DEPENDENCIES},windows=[],scripts={},effects={},actors={},sounds={})
    for label,lo,hi in WINDOWS:
        b=virtual_read(raw['MixMaster.exe'],lo,hi-lo)
        out['windows'].append(dict(label=label,va=hex(lo),end_exclusive=hex(hi),hex=b.hex(),sha256=SHA(b),
            disassembly=[l for a,l in lines if lo<=a<hi] if lo<0x500000 else []))
    def text(name):return crypt(raw[f'data/script/{name}.sct'],123,TABLE[500]).decode('gb18030')
    out['skill20_row']=next(r for r in text('skillinfo').splitlines() if r.startswith('20\t'))
    out['monster_rows']=[r for r in text('monster').splitlines() if r.split('\t')[0] in ['269','208']]
    out['sound_rows']=[list(map(int,r.split())) for r in text('Sound').splitlines()]
    for n in ('spl061','spl185','etcspl007'):
        t=text(n);rows=t.splitlines();nums=[list(map(int,r.split())) for r in rows[1:13]]
        assert len(nums)==12 and all(len(r)==6 for r in nums)
        out['scripts'][n]=dict(plaintext=t,slots=[list(v) for v in zip(*nums)])
    for n,cap in [('ef090',21),('ef091',14),('ef308',9)]:
        ina=parse_ina_bytes(raw[f'data/sprite/{n}.ina'])
        if n!='ef308':
            an=decode_marked_an(raw[f'data/sprite/{n}.an'],max_frames=cap,max_pixels=100000)
            frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in an['frames']]
            counts=Counter(p[2] for f in an['frames'] for p in f['pixels'])
            stats=dict(format='marked-rgb565',pixels=sum(counts.values()),keep_counts={str(k):v for k,v in sorted(counts.items())})
        else:
            frames=ordinary(raw[f'data/sprite/{n}.an']);stats=dict(format='ordinary-rgb555',pixels=sum(f['pixels'] for f in frames))
        out['effects'][n]=dict(ina=ina,frames=frames,**stats)
    for resource,n in [(269,'mh137'),(208,'mh067')]:
        ina=parse_ina_bytes(raw[f'data/sprite/{n}.ina']);a=next(a for a in ina['actions'] if a['id']==3)
        layer=ina['enabled'].index(1)
        out['actors'][str(resource)]=dict(resource=n,ina_header={k:v for k,v in ina.items() if k!='actions'},
            action3=a, resolved=[[list(resolve(ina,a,s,layer,d)) for s in a['steps']] for d in range(8)],
            step_ms=50,total_ms=50*len(a['steps']))
    for n in (97,148,190):
        with wave.open(io.BytesIO(raw[f'data/effect/{n:04}.wav'])) as w:
            assert w.getcomptype()=='NONE';pcm=w.readframes(w.getnframes());assert len(pcm)==w.getnframes()*w.getnchannels()*w.getsampwidth()
            out['sounds'][str(n)]=dict(rate=w.getframerate(),frames=w.getnframes(),channels=w.getnchannels(),width=w.getsampwidth(),pcm_sha256=SHA(pcm))
    return out

def check(ref):
    for w in ref['windows']:
        b=bytes.fromhex(w['hex']);assert SHA(b)==w['sha256'];assert len(b)==int(w['end_exclusive'],16)-int(w['va'],16)
    def read(addr,n):
        w=next(w for w in ref['windows'] if int(w['va'],16)<=addr and addr+n<=int(w['end_exclusive'],16))
        off=addr-int(w['va'],16);return bytes.fromhex(w['hex'])[off:off+n]
    def u32(addr):return struct.unpack('<I',read(addr,4))[0]
    assert u32(0x401514)==0x401488 and u32(0x401518)==0x4014ce
    assert read(0x4014ce,6).hex()=='b801000000c3'
    assert u32(0x4184ac+6*4)==0x418370
    assert read(0x418393,5)==b'\xb9'+struct.pack('<I',0x9876a8+185*0x278)
    assert read(0x418430,5)==b'\xb9'+struct.pack('<I',0x984708+7*0x278)
    assert u32(0x51ba88+0x28)==0x416a70 and u32(0x51ba88+0xc)==0x416b90
    assert ref['skill20_row'].split('\t')[3:10]==['60','61','62','63','64','65','66']
    for name,sound,ef in [('spl061',97,90),('spl185',0,91),('etcspl007',0,308)]:
        s=ref['scripts'][name];numeric=[list(map(int,r.split())) for r in s['plaintext'].splitlines()[1:13]]
        assert s['slots']==[list(v) for v in zip(*numeric)]==[[1,1,2,0,1,0,2,0,1,0,sound,ef]]+[[0]*12 for _ in range(5)]
    for name,steps,frames in [('ef090',42,21),('ef091',38,14),('ef308',30,9)]:
        e=ref['effects'][name];a=e['ina']['actions'][0];assert a['id']==0 and len(a['steps'])==steps and len(e['frames'])==frames
        assert all(s['events']==[-1]*5 for s in a['steps'])
        assert e['ina']['enabled']==[1,0,0,0,0,0,0,0] and e['ina']['banks'][0]==0
        for s in a['steps']:
            assert 0<=s['layers'][0]['frame']<frames
    assert [s['layers'][0]['frame'] for s in ref['effects']['ef090']['ina']['actions'][0]['steps']]==[i for i in range(21) for _ in range(2)]
    a=ref['effects']['ef091']['ina']['actions'][0]['steps'];assert [s['layers'][0]['flags'] for s in a]==[0]*10+[32]*28
    # T907/root erratum: full archived INA was correct; prose counted the zero
    # frame run as sixteen instead of seventeen. Never change the source steps.
    b=ref['effects']['ef308']['ina']['actions'][0]['steps']
    assert [s['layers'][0]['frame'] for s in b]==[0]*17+list(range(1,8))+[8]*6
    assert ref['effects']['ef090']['pixels']==29423 and ref['effects']['ef091']['pixels']==23006
    for sound in (97,148,190):assert any(row[1]==sound for row in ref['sound_rows'])
    assert [(k,len(a['action3']['steps']),a['total_ms']) for k,a in ref['actors'].items()]==[('269',8,400),('208',12,600)]
    # Synthetic finite clock retains terminal wrap, then owner-stage cleanup.
    timelines={}
    for name,steps in [('ef090',42),('ef091',38),('ef308',30)]:
        step=timer=0;complete=False
        for tick in range(1,2*(steps-1)+1):
            timer+=1
            if timer==2:
                timer=0;step+=1
                if step>=steps-1:step=0;complete=True
        assert complete and step==0
        timelines[name]=dict(complete_tick=tick,nominal_complete_ms=tick*25,cleanup='next_owner_phase')
    cases={str(result):([] if result==0 else ['ef090','ef091']+(['ef308'] if result==14 else [])) for result in [0,1,14]}
    assert cases=={'0':[],'1':['ef090','ef091'],'14':['ef090','ef091','ef308']}
    return dict(archive_checks='passed',synthetic_checks='passed',windows=len(ref['windows']),source_files=len(ref['source_sha256']),
        result_effects=cases,effect_timelines=timelines,ef308_first_visible_step=17,
        ef308_first_visible_tick=34,ef308_first_visible_ms=850,original_playback_verified=False,live_verified=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sources',action='store_true');args=parser.parse_args()
    ref=json.loads(Path(__file__).with_name('source.json').read_text());result=check(ref)
    if args.sources:
        actual=collect();assert actual==ref,'Original source collection differs from archive'
        result['source_checks']='passed'
    else:result['source_checks']='not_run'
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
