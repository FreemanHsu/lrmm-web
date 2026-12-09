#!/usr/bin/env python3
"""T965 finite offline reconstruction. --write writes only /tmp/lrmm-t965.
Default compares exact reconstructed source and checks archived output hashes.
No network, SQL, accounts, configuration, game execution or repository edits.
"""
import argparse, hashlib, io, json, sys, wave
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path('/Users/jun/Repos/lrmm-web')
OUT=Path('/tmp/lrmm-t965')
CLIENT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sys.path[:0]=[str(REPO/'tools'),str(REPO/'gateway')]
from protocol import crypt,TABLE
from ina import parse_ina_bytes,resolve,duration_ms
from fireball_effect import decode_marked_an
from research_effect_timing import PE
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS=['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct']+[f'data/script/spl{i}.sct' for i in (290,291,292)]+['data/sprite/ef256.ina','data/sprite/ef556.an','data/sprite/hg000.ina','data/effect/0237.wav']
DEPS=['tools/ina.py','tools/fireball_effect.py','tools/research_effect_timing.py','gateway/protocol.py','web/self-evasion-presentation.js','tools/build_evasion_assets.py','docs/tasks/T961-owner-speed-integration.md','docs/evidence/t959-owner-speed-contract/source.json','docs/evidence/t959-owner-speed-contract/report.md','docs/evidence/t955-weaken-presentation/source.json','docs/evidence/t957-bind-presentation/source.json']
WINDOWS=[
 ('99 learned level and result gate',0x404099,0x4041f8),('result gate',0x401470,0x401540),
 ('skill level lookup',0x41aab7,0x41aafa),('owner target resolution direction dispatch',0x41abd5,0x41ac9d),
 ('28 double identical creation then state3',0x41aed8,0x41af1f),('skill jump tables',0x41affc,0x41b044),
 ('success activity and opposing flag',0x41af50,0x41af92),('active trigger attach sound owner insertion',0x437990,0x437b0d),
 ('constructor config and direction0',0x435c70,0x435e0d),('self target posture0 death guard',0x436531,0x436589),
 ('owner list tail insertion',0x41a760,0x41a7c6),('owner pass1 draw',0x419b00,0x419b40),
 ('owner after-body pass and update entry',0x41a250,0x41a2ad),('owner completed cleanup before update',0x419880,0x419991),
 ('effect update attached location',0x436870,0x436913),('effect update timer dispatch',0x4369dd,0x4369fc),
 ('effect vtable',0x51c700,0x51c718),('finite timer',0x436180,0x4361dd),
 ('completion potential successor',0x435ee0,0x435fa9),('successor trigger increment',0x437ff3,0x43801e),
 ('player alternating timer and sound events',0x4187d4,0x4188ab),('self zero delta direction0',0x4483b0,0x448409),
 ('45 owner complete branch',0x40d4c0,0x40d69c),('66 effect tail only',0x40c40a,0x40c44c),
 ('network dispatcher',0x41464b,0x414676),('45 dispatch route',0x4148a3,0x4148b2),('66 dispatch route',0x414975,0x414984),
 ('99 dispatch route',0x414ba0,0x414baf),
 ('INA layer names read',0x45b38a,0x45b3d6),('INA active layer AN lookup',0x45b677,0x45b6ab),
 ('AN filename formatting',0x45aa43,0x45aa68),('AN filename format',0x51d234,0x51d23c),
 ('INA visibility',0x45b95b,0x45b972),('marked dispatch',0x45ba62,0x45bab0),
 ('marked RGB565 source conversion',0x454d40,0x454e06),('native RGB565 adds OR u16 store',0x4561b0,0x45627e),
 ('sound switch volume and mixer',0x4218e0,0x421901),('25ms clock',0x42f608,0x42f614)]

def collect():
 raw={n:(CLIENT/n).read_bytes() for n in INPUTS};asm=ASM.read_bytes()
 assert sha(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 assert sha(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 e=dict(task='T965',baseline='794e8b39',scope='owner skill28 level3 result1 static presentation only',offline_only=True,live_verified=False,windows_playback_verified=False,client_root=str(CLIENT),asm_path=str(ASM),asm_sha256=sha(asm),source_sha256={n:sha(b) for n,b in raw.items()},dependencies_sha256={n:sha((REPO/n).read_bytes()) for n in DEPS},scripts={},windows=[])
 def txt(n):return crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
 row=next(l for l in txt('skillinfo').splitlines() if l.startswith('28\t'));assert row.split('\t')[2:6]==['3','290','291','292'];e['skill28_row']=row
 for i in (290,291,292):
  t=txt(f'spl{i}');slots=list(map(list,zip(*[list(map(int,l.split())) for l in t.splitlines()[1:13]])))
  assert slots==[[1,1,2,0,1,0,2,0,1,0,237,256]]+[[0]*12 for _ in range(5)]
  e['scripts'][f'spl{i}']=dict(plaintext=t,slots=slots)
 a=parse_ina_bytes(raw['data/sprite/ef256.ina']);ac=a['actions'][0]
 assert a['enabled']==[1]+[0]*7 and a['names'][0]=='ef556' and a['banks'][0]==0 and a['directions']==8
 assert len(a['actions'])==1 and ac['id']==0 and len(ac['steps'])==16 and ac['direction_offsets']==[0]*8
 for i,s in enumerate(ac['steps']):
  assert s['events']==[-1]*5
  assert s['layers'][0]['frame']==i and s['layers'][0]['flags']==32
  assert all(resolve(a,ac,s,0,d)==(i,False) for d in range(8))
  assert all(l['rotation']==0 and l['raw_aux']==[0]*3 for l in s['layers'])
  assert all((l['frame'],l['flags']) in ([(-1,0),(0,32)] if l['layer']==2 else [(-1,0)]) for l in s['layers'][1:])
 d=decode_marked_an(raw['data/sprite/ef556.an'],max_frames=16,max_pixels=204254);fs=d['frames']
 assert len(fs)==16 and sum(len(f['pixels']) for f in fs)==204254
 e['effect']=dict(script='spl292',ina_resource='ef256',an_resource='ef556',ina=a,format='marked-rgb565',frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in fs],pixels=204254,overflow_pixels_on_white=sum(any(((c>>sh)&31)+31*k//30>31 for sh in (10,5,0)) for f in fs for _,_,k,c in f['pixels']),creation_count=2,trigger=1,attach=2,draw_pass=1,action=0,direction=0,motion=0,posture=1,offset=[0,0],ticks_per_step=2,first_visible_tick=0,completion_tick=30,nominal_completion_ms=750,cleanup_next_tick=31,successor_trigger=None)
 with wave.open(io.BytesIO(raw['data/effect/0237.wav'])) as w:
  assert (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(22050,17640,2,2,'NONE')
  e['sound']=dict(id=237,loader_rows=[l for l in txt('Sound').splitlines() if l.split('\t')[-1]=='237'],rate=22050,frames=17640,channels=2,width=2,duration_ms=800,requests_per_cast=2,request_at='each creation before first draw',pcm_sha256=sha(w.readframes(w.getnframes())))
 assert e['sound']['loader_rows']==['184\t237']
 a=parse_ina_bytes(raw['data/sprite/hg000.ina']);ac=next(x for x in a['actions'] if x['id']==3)
 assert len(ac['steps'])==20 and all(s['events']==[-1]*5 for s in ac['steps'])
 e['caster']=dict(type=0,action3=ac,step_ms=[duration_ms('player',i) for i in range(20)],total_ms=750,self_direction=0,uses_current_equipment_avatar=True,posture_requests_before_state3=[0,0],action_sound_events=[])
 p=PE(raw['MixMaster.exe']);j=p.read(0x41b028+28-2,1)[0]
 assert j==9 and p.u32(0x41affc+4*j)==0x41aed8
 assert p.call_target(0x41aee2)==p.call_target(0x41aef1)==0x437910
 assert p.read(0x41aee7,2)==bytes.fromhex('8bcd')
 assert p.u32(0x51c700+8)==0x436870 and p.u32(0x51c700+12)==0x436180
 routes={}
 for op,dest in [(0x45,0x4148a3),(0x66,0x414975),(0x99,0x414ba0)]:
  ix=p.read(0x415024+op,1)[0];assert p.u32(0x414e3c+4*ix)==dest
  routes[hex(op)]=dict(index=ix,table_byte_va=hex(0x415024+op),table_byte_hex=p.read(0x415024+op,1).hex(),pointer_va=hex(0x414e3c+4*ix),pointer_hex=p.read(0x414e3c+4*ix,4).hex(),route=hex(dest))
 e['dispatch']=dict(skill_jump_index=j,entry='0x41aed8',create_calls=['0x41aee2','0x41aef1'],same_script_twice=True,level_branches=[290,291,292],packet_routes=routes)
 lines=[]
 for l in asm.decode().splitlines():
  try:v=int(l[:8],16)
  except ValueError:continue
  lines.append((v,l))
 for label,start,end in WINDOWS:
  b=p.read(start,end-start);e['windows'].append(dict(label=label,va=hex(start),end_exclusive=hex(end),file_offset=hex(p.offset(start)),hex=b.hex(),sha256=sha(b),disassembly=[l for v,l in lines if start<=v<end]))
 # Two independent synthetic stages; completion precedes cleanup, no status clock.
 trace=[];step=timer=0;done=False;deleted=False
 for tick in range(32):
  if tick:
   if done:deleted=True
   else:
    timer+=1
    if timer==2:
     timer=0;step+=1
     if step>=15:step=0;done=True
  trace.append(dict(tick=tick,step=step,completed=done,deleted=deleted))
 assert trace[28]['step']==14 and trace[29]['step']==14 and trace[30]==dict(tick=30,step=0,completed=True,deleted=False) and trace[31]['deleted']
 e['synthetic_timing_trace']=trace
 e['limits']=['No Windows playback/mixer or live cast verification','Only fixed type0 owner action measured; other types not borrowed','No standalone persistent aura or status icon asset contract; bounded 45/66 handlers only','No inference from eight-minute state to particle lifetime','Web live/history/MP/99/45 receipt guards are product policy, not an original request-id gate']
 return e

def dump(e):return (json.dumps(e,ensure_ascii=False,indent=2)+'\n').encode()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--write',action='store_true');args=ap.parse_args();e=collect();b=dump(e)
 if args.write:
  assert OUT.is_dir() and not OUT.is_symlink();(OUT/'source.json').write_bytes(b)
  checks=dict(task='T965',status='passed',original_files=len(INPUTS),bounded_pe_windows=len(WINDOWS),frames=16,pixels=204254,effect_instances=2,sound_requests=2,completion_tick=30,cleanup_tick=31,checks=['original SHA pins','28 exact dispatcher double call','1..3 identical visual slots','INA ef256 references AN ef556','all 16 frames all eight directions','PCM237 and two creation requests','type0 action3 750ms','45 and 66 original handler route pins','finite synthetic timing, not runtime'],output_sha256={n:sha((OUT/n).read_bytes()) for n in ['probe.py','source.json','report.md']},reproduce='python3 -B /tmp/lrmm-t965/probe.py')
  (OUT/'checks.json').write_bytes(dump(checks))
 else:
  assert b==(OUT/'source.json').read_bytes(),'source reconstruction differs'
  checks=json.loads((OUT/'checks.json').read_bytes())
  for n,h in checks['output_sha256'].items():assert sha((OUT/n).read_bytes())==h,n
 print(json.dumps(dict(status='passed',source_sha256=sha(b),original_files=len(INPUTS),pe_windows=len(WINDOWS),frames=16,pixels=204254,instances=2,sounds=2,completion_ms=750)))
if __name__=='__main__':main()
