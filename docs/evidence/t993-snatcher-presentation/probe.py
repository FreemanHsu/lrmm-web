#!/usr/bin/env python3
"""T993 bounded offline original skill5 presentation; no original code execution.
Default verifies fixed source.json/manifest. --write only refreshes this exclusive directory.
"""
import argparse,hashlib,io,json,struct,sys,wave
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path('/Users/jun/Repos/lrmm-web')
ROOT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
OUT=Path('/private/tmp/t993-exclusive')
sys.path[:0]=[str(REPO/'tools'),str(REPO/'gateway')]
from protocol import crypt,TABLE
from ina import parse_ina_bytes,resolve,duration_ms
from fireball_effect import decode_marked_an
from build_pet_target_assets import decode_ordinary_an
from research_effect_timing import PE
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS=['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct','data/script/monster.sct',*[f'data/script/spl{i}.sct' for i in range(140,147)],'data/script/etcspl007.sct',*[f'data/sprite/{n}.{ext}' for n in ['ef210','ef220','ef230','ef308'] for ext in ['ina','an']],'data/sprite/hg000.ina','data/sprite/mh001.ina','data/effect/0094.wav','data/effect/0148.wav']
DEPS=['gateway/protocol.py','tools/ina.py','tools/fireball_effect.py','tools/build_pet_target_assets.py','tools/research_effect_timing.py']
REFS=['docs/evidence/t991-owner-snatcher-contract/source.json','docs/evidence/t977-haste-presentation/source.json','docs/evidence/t955-weaken-presentation/source.json']
WINDOWS=[
('network dispatcher',0x41464b,0x414676),('99 and 9A routes',0x414ba0,0x414bbe),
('99 learned level and gate',0x404090,0x4041f8),('9A packet parse and remote owner call',0x40f4b0,0x40f613),('result gate and table',0x401470,0x401540),
('script level lookup monster resolution and numeric display',0x41aab7,0x41ab7d),('target direction and skill dispatch',0x41ac25,0x41ac9d),('skill5 single creation result14 and caster state3',0x41aee7,0x41af1f),('skill jump tables',0x41affc,0x41b044),('client target success flag5',0x41af1f,0x41af92),('script slot default zeros',0x435c00,0x435c70),
('skillinfo loader',0x424c58,0x424ded),('skillinfo filename',0x51bf64,0x51bf80),('script array loader',0x424ac8,0x424b09),('script loader type exclusions and filename',0x436b50,0x436d35),('script header loader',0x436d35,0x436e6a),('script twelve rows to six slots',0x436e6a,0x4374e4),('script filename literals',0x51c788,0x51c7c4),
('create active trigger attach sound list',0x437910,0x437b1e),('effect constructor slot copy and direction',0x435c70,0x435e0d),('effect target posture',0x436531,0x436589),('target list tail insert',0x417af0,0x417b40),('target effect draw pass',0x4175b0,0x4175f2),('target after body call',0x417620,0x41763b),('target cleanup update',0x4177a0,0x417821),('target update entry',0x417830,0x41784d),
('attached update motion0',0x436870,0x436913),('effect timer dispatch',0x4369dd,0x4369fc),('effect vtable',0x51c700,0x51c718),('finite timer Nminus1 completion',0x436180,0x4361dd),('completion',0x435ee0,0x435fa9),('successor trigger increment',0x437ff3,0x43801e),
('caster alternating timer and sound',0x4187d4,0x4188ab),('target timer and sound',0x416b90,0x416c81),('target floating number death guard',0x417a30,0x417a9d),('sound switch volume mixer',0x4218e0,0x421901),('25ms clock',0x42f608,0x42f614),
('INA names read',0x45b38a,0x45b3d6),('INA enabled AN lookup',0x45b677,0x45b6ab),('AN filename format call',0x45aa43,0x45aa68),('AN filename format',0x51d234,0x51d23c),('ef INA filename select',0x45aef8,0x45af03),('ef INA filename format',0x51d2f0,0x51d2fc),('INA visibility',0x45b95b,0x45b972),('marked dispatch',0x45ba62,0x45bab0),('marked convert',0x454d40,0x454e06),('marked native arithmetic',0x4561b0,0x45627e)]
PINS={'sources': {'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a', 'data/script/skillinfo.sct': 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899', 'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872', 'data/script/monster.sct': 'accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820', 'data/script/spl140.sct': 'c1c7a878156a2aec092ebf317cfaf1b9d5c12f7f83bd697ff8c97abb74633f64', 'data/script/spl141.sct': 'd29a1af697222956cb38801bc025b0e9700cb5aaefd113b2779a07ab5c453a6c', 'data/script/spl142.sct': 'd9c566ff35207b75c360f57e222b2f7ed96bd9404eeff259fe3c02bdecc74aff', 'data/script/spl143.sct': '9600ccbb6840abf3d00fd92ec2b8687cb887e6fd3e829c2654a6d22cd6d5e4ff', 'data/script/spl144.sct': '2c3860ee60bc92a4b803c31a7e1d15b125c670b8e8e3b69f29699ffad0c1fd7d', 'data/script/spl145.sct': '4fd928b0f7bb10bb09bb6d351eb9bf4d6a4e8f5d940d2cbf9f0ff61e48f72c47', 'data/script/spl146.sct': 'debdb56af9ef48175b691fe3bfcb16b18a9fa7c8594f79e76f12b3109290c1d8', 'data/script/etcspl007.sct': '7a2d4f90b297984a337091d73b7a32e9af4f3e106ef67974766b053507ec1314', 'data/sprite/ef210.ina': 'faec7d0fd043992a96bf3692c727036f8d7a95fdcc078ad08d78990e629112d5', 'data/sprite/ef210.an': '4906eb717284ba64da5a9bd9fffd3d6f0c9f214a043efdc31878ef8e65bbd218', 'data/sprite/ef220.ina': '1c0f3346b0254132dc4c7862bbd98d508b234cb654a8a2190623c89707b44148', 'data/sprite/ef220.an': 'b4c6b715e8f8ad3a57127cb67fb551d18708424bd03a7a2433f01eadaa6b539d', 'data/sprite/ef230.ina': '1078a6e5178bc9f5d7f6df702efd2661c53e5e397c7e351bd8963f515459a767', 'data/sprite/ef230.an': 'bb68bec12feee99eccf39b926d86d91e3ffc4b0b60d7428d9eb19221490dea45', 'data/sprite/ef308.ina': '32f69516065f99a289a7bcd7a94a794443549931da44f423e482465bf5ba50ed', 'data/sprite/ef308.an': 'dd3ea66a23b54145f9a312b10f96e5c61d499c732b5add4b37b6517aef8d9814', 'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a', 'data/sprite/mh001.ina': 'f8cb777e157016200e53f56afca253ccf8648bc3d3b18aead5015b6bf8ac3515', 'data/effect/0094.wav': '930f155b6ef021cc50425eabfebc42478397c0c68c3716c63246b17b4b976a93', 'data/effect/0148.wav': 'af64ab588037d48442650dcd173d5cb48cccb6f4996869ffc93ebcd9af31ba07'}, 'dependencies': {'gateway/protocol.py': 'd020533e47da6110ae1c55d3c4aa90332973c480972efad1176c4682ae591135', 'tools/ina.py': '1032a7a1fc5677937e8ec04ff9ca6b56ad46968ba8146e0c8dc897b9fda3e3c6', 'tools/fireball_effect.py': '198d38c81a7c377b3ebdb64520badbf2596dbc56dc3086ca119ef8523fbc7664', 'tools/build_pet_target_assets.py': '3ed223aa9b90a5da65f7564113628fe0f1627ba910a20bbb680f28f8cdd8ba37', 'tools/research_effect_timing.py': '149e0690575ba64f82987ad77abcc4fefd69e587c90741e501987b23c04f6ed2'}, 'references': {'docs/evidence/t991-owner-snatcher-contract/source.json': '3b65e25694770ad55df70417187cae18ff42bc820ffa3db555c473095ef41ac1', 'docs/evidence/t977-haste-presentation/source.json': '721a512e095c75c08982aee682c0305f2e9d5d2ea45e43edcfb98e823bd8fdd4', 'docs/evidence/t955-weaken-presentation/source.json': '9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad'}}
def collect():
 raw={n:(ROOT/n).read_bytes() for n in INPUTS}; ab=ASM.read_bytes();p=PE(raw['MixMaster.exe'])
 assert sha(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 assert sha(ab)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 e=dict(task='T993',baseline='948a7d8c',offline_only=True,live_verified=False,windows_verified=False,client_root=str(ROOT),asm_path=str(ASM),asm_sha256=sha(ab),source_sha256={n:sha(b) for n,b in raw.items()},dependencies_sha256={n:sha((REPO/n).read_bytes()) for n in DEPS},references_sha256={n:sha((REPO/n).read_bytes()) for n in REFS},scripts={},effects={},sounds={},windows=[])
 assert e['source_sha256']==PINS['sources'] and e['dependencies_sha256']==PINS['dependencies'] and e['references_sha256']==PINS['references'],'Pinned input drift'
 def text(n):return crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
 e['skill5_row']=next(l for l in text('skillinfo').splitlines() if l.startswith('5\t'));assert list(map(int,e['skill5_row'].split('\t')[2:10]))==[7,140,141,142,143,144,145,146]
 offsets=[0x38,0x3c,0x40,0x44,0x48,0x4c,0x50,0x54,0x58,0x60,0x64,0x68]
 e['slot_fields']=[dict(row=i+1,offset=hex(o),name=n) for i,(o,n) in enumerate(zip(offsets,['active','trigger','attach','reserved','draw_pass','action','timer_threshold','motion','posture','offset_y','creation_sound','resource']))]
 for i in [*range(140,147),'etcspl007']:
  n=f'spl{i}' if isinstance(i,int) else i; b=crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]);t=b.decode('gb18030');slots=list(map(list,zip(*[list(map(int,l.split())) for l in t.splitlines()[1:13]])))
  resource=210 if isinstance(i,int) and i<=142 else 220 if isinstance(i,int) and i<=144 else 230 if isinstance(i,int) else 308
  sound=94 if isinstance(i,int) else 0
  assert slots==[[1,1,2,0,1,0,2,0,1,0,sound,resource]]+[[0]*12 for _ in range(5)]
  e['scripts'][n]=dict(plaintext=t,plaintext_sha256=sha(b),slots=slots,header=t.splitlines()[0].split('\t'),slot0_dwords_hex={hex(o):struct.pack('<I',v).hex() for o,v in zip(offsets,slots[0])})
 for name,nframes,nsteps in [('ef210',28,28),('ef220',18,36),('ef230',19,38),('ef308',9,30)]:
  a=parse_ina_bytes(raw[f'data/sprite/{name}.ina']); ac=a['actions'][0];assert a['enabled']==[1]+[0]*7 and a['names'][0]==name and a['banks'][0]==0 and ac['id']==0 and len(ac['steps'])==nsteps
  b=raw[f'data/sprite/{name}.an'];assert struct.unpack_from('<I',b)[0]==nframes
  if name=='ef308':fs=decode_ordinary_an(b)
  else:
   fs=[];pos=4
   for i in range(nframes):
    assert struct.unpack_from('<H',b,pos)[0]==0x7531;size=struct.unpack_from('<I',b,pos+10)[0];end=pos+14+size;assert end<=len(b)
    f=decode_marked_an(struct.pack('<I',1)+b[pos:end],max_frames=1,max_pixels=1000000)['frames'][0];f.update(index=i,source_offset=pos,next_offset=end);fs.append(f);pos=end
   assert pos==len(b)
  assert all(s['events']==[-1]*5 for s in ac['steps'])
  steps=[dict(frame=s['layers'][0]['frame'],flags=s['layers'][0]['flags'],visible=(s['layers'][0]['flags']&0xf0)>0x10,nonempty=bool(fs[s['layers'][0]['frame']]['pixels']),events=s['events']) for s in ac['steps']]
  assert all(0<=resolve(a,ac,s,0,d)[0]<nframes for s in ac['steps'] for d in range(a['directions']))
  if name!='ef308':assert [s['frame'] for s in steps]==([i for i in range(nframes)] if name=='ef210' else [i for i in range(nframes) for _ in range(2)]) and all(s['flags']==32 for s in steps)
  summaries=[{**{k:v for k,v in f.items() if k not in ('pixels','record_stream')},'pixel_count':len(f['pixels'])} for f in fs]
  pixels=sum(len(f['pixels']) for f in fs);assert pixels<1000000
  completion=2*(nsteps-1);trace=[];st=timer=0;done=False
  for tick in range(completion+2):
   deleted=bool(tick and done)
   if tick and not done:
    timer+=1
    if timer==2:
     timer=0;st+=1
     if st>=nsteps-1:st=0;done=True
   trace.append(dict(tick=tick,step=st,frame=steps[st]['frame'],visible=steps[st]['visible'],completed=done,deleted=deleted))
  assert trace[completion]['completed'] and not trace[completion]['deleted'] and trace[completion+1]['deleted']
  e['effects'][name]=dict(ina=a,steps=steps,frames=summaries,pixel_count=pixels,format='ordinary_rgb555' if name=='ef308' else 'marked_rgb565',creation_count=1,attach=2,draw_pass=1,action=0,direction=0,motion=0,posture=1,offset=[0,0],ticks_per_step=2,completion_step=nsteps-1,completion_tick=completion,nominal_completion_ms=completion*25,cleanup_tick=completion+1,successor_trigger=None,synthetic_trace=trace)
 for id in [94,148]:
  b=raw[f'data/effect/{id:04}.wav']
  with wave.open(io.BytesIO(b)) as w:
   e['sounds'][str(id)]=dict(sample_rate=w.getframerate(),frames=w.getnframes(),channels=w.getnchannels(),width=w.getsampwidth(),duration_ms=w.getnframes()*1000/w.getframerate(),pcm_sha256=sha(w.readframes(w.getnframes())),loader_rows=[l for l in text('Sound').splitlines() if l.split('\t')[-1]==str(id)])
 assert e['sounds']['94']['frames']==40435
 a=parse_ina_bytes(raw['data/sprite/hg000.ina']);ac=next(x for x in a['actions'] if x['id']==3)
 assert len(ac['steps'])==20 and all(s['events']==[-1]*5 for s in ac['steps'])
 e['caster_type0']=dict(action=3,ina_action=ac,total_ms=sum(duration_ms('player',i) for i in range(20)),direction='toward target via 4483b0',equipped_avatar=True)
 a=parse_ina_bytes(raw['data/sprite/mh001.ina']);ac=next(x for x in a['actions'] if x['id']==2);row=next(l for l in text('monster').splitlines() if l.startswith('1\t'));assert row.split('\t')[2]=='1'
 e['target_resource1_example']=dict(row=row,ina_header={k:v for k,v in a.items() if k!='actions'},action2=ac,resolved=[[resolve(a,ac,s,0,d) for s in ac['steps']] for d in range(8)],nominal_ms=len(ac['steps'])*50,sounds=[dict(step=i,id=s['events'][0],nominal_tick=(i+1)*2) for i,s in enumerate(ac['steps']) if s['events'][0]>0],limit='Only resource1; target kind4 is not a species identifier; other target actions/sounds unverified')
 routes={}
 for op,dest,call in [(0x99,0x414ba0,0x404090),(0x9a,0x414baf,0x40f4b0)]:
  ix=p.read(0x415024+op,1)[0];ptr=0x414e3c+4*ix;assert p.u32(ptr)==dest and p.call_target(dest+5)==call
  routes[hex(op)]=dict(index=ix,byte_va=hex(0x415024+op),byte_hex=p.read(0x415024+op,1).hex(),pointer_va=hex(ptr),pointer_hex=p.read(ptr,4).hex(),entry=hex(call))
 assert p.read(0x41b02b,1)==b'\x0a' and p.u32(0x41b024)==0x41aee7 and p.call_target(0x41aef1)==0x437910
 assert p.u32(0x401514+4)==0x4014ce and p.u32(0x51c708)==0x436870 and p.u32(0x51c70c)==0x436180
 assert (0x985850-0x984708)//0x278==7
 e['dispatch']=dict(packet_routes=routes,skill5=dict(byte_va='0x41b02b',byte_hex='0a',pointer_va='0x41b024',pointer_hex=p.read(0x41b024,4).hex(),entry='0x41aee7',call='0x41aef1',success_instances=1),result_gate={str(i):hex(p.u32(0x401514+4*i)) for i in range(11)},accepted_results=[1,14],result0='message 0x90; no particles, creation sound or cast action',result14='same normal level effect plus type2 etcspl007 ef308; no extra creation sound',packet9A='9a casterPacked:u16 targetPacked:u16 result:u8 skill:u16 tail:u16 level:u8; each packed kind3bits/id13bits',packet99='99 combinedPacked:u16 result:u8 skill:u16 tail:u16; current owner learned level',no_owner_heal_particle=True)
 lines=[(i+1,int(l[:8],16),l) for i,l in enumerate(ab.decode().splitlines())]
 for label,start,end in WINDOWS:
  b=p.read(start,end-start);excerpt=[dict(line=i,text=l) for i,v,l in lines if start<=v<end]
  e['windows'].append(dict(label=label,va=hex(start),end_exclusive=hex(end),file_offset=hex(p.offset(start)),hex=b.hex(),sha256=sha(b),disassembly=excerpt))
 e['disassembly_caveat']={'0x40f4b0':'Existing linear ASM starts this function misaligned at 40f4b5. Authoritative PE bytes 83ec18 8b4c241c 53 57 decode sub esp,18; mov ecx,[esp+1c]; push ebx; push edi. Alignment is correct again at40f4b7. Jump-table bytes are data, not asm instructions.'}
 e['limits']=['Static original packet-entry reconstruction; not live service or Windows visual/audio acceptance','No product implementation/assets cache mutation','No other owner types; resource1 target pose is illustrative, other kind4 species not researched','9A route shares handler but local broadcast suppression/dedup and real network ordering not tested','Original same-tick draw/cleanup phase, mixer and natural movement/death interruptions not reproduced','No floating-number typography/color asset reconstruction; original numeric call recorded only','Client success writes its local target flag5, not proof of a server effect slot; T991 service contract remains authoritative','Source skill strings include legacy Korean bytes decoded as gb18030; original bytes retained by SHA; no guessed translation']
 return e

def dump(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');args=ap.parse_args();assert OUT.is_dir() and not OUT.is_symlink();e=collect();b=dump(e)
 if args.write:(OUT/'source.json').write_bytes(b)
 else:
  assert b==(OUT/'source.json').read_bytes(),'source reconstruction differs'
  m=json.loads((OUT/'manifest.json').read_text())
  for n,h in m['files_sha256'].items():assert sha((OUT/n).read_bytes())==h,n
 print(json.dumps(dict(status='passed',sources=len(INPUTS),windows=len(WINDOWS),source_sha256=sha(b),effects={n:dict(frames=len(v['frames']),pixels=v['pixel_count'],completion_ms=v['nominal_completion_ms']) for n,v in e['effects'].items()},sound94=e['sounds']['94']),ensure_ascii=False))
if __name__=='__main__':main()
