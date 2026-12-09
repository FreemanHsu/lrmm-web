#!/usr/bin/env python3
"""T977 skill29/lv2 finite read-only evidence probe; --write only its own tmp directory."""
import argparse,hashlib,io,json,struct,sys,wave
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path('/Users/jun/Repos/lrmm-web')
CLIENT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
OUT=Path('/private/tmp/t977-exclusive/presentation')
sys.path[:0]=[str(REPO/'tools'),str(REPO/'gateway')]
from protocol import crypt,TABLE
from ina import parse_ina_bytes,resolve,duration_ms
from fireball_effect import decode_marked_an
from research_effect_timing import PE
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS=['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct','data/script/spl300.sct','data/script/spl301.sct','data/sprite/ef257.ina','data/sprite/ef557.an','data/sprite/hg000.ina','data/effect/0238.wav']
DEPS=['tools/ina.py','tools/fireball_effect.py','tools/research_effect_timing.py','gateway/protocol.py','tools/build_owner_speed_assets.py','web/owner-speed-presentation.js','docs/evidence/t965-speed-presentation/source.json','docs/evidence/t965-speed-presentation/report.md','docs/evidence/t965-speed-presentation/probe.py']
def collect():
 raw={n:(CLIENT/n).read_bytes() for n in INPUTS};asm=ASM.read_bytes()
 refraw=(REPO/'docs/evidence/t965-speed-presentation/source.json').read_bytes()
 assert sha(refraw)=='96658d2d4a6b27994429aaf7d7652465d1c470fe0892e50753d18bdb8b810c34'
 ref=json.loads(refraw)
 assert sha(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 assert sha(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 for n in set(INPUTS)&set(ref['source_sha256']): assert sha(raw[n])==ref['source_sha256'][n],n
 e=dict(task='T977',baseline='1c13a2a6',scope='skill29 level2 owner type0 self target result1 finite original presentation',offline_only=True,live_verified=False,windows_playback_verified=False,client_root=str(CLIENT),asm_path=str(ASM),asm_sha256=sha(asm),source_sha256={n:sha(b) for n,b in raw.items()},dependencies_sha256={n:sha((REPO/n).read_bytes()) for n in DEPS},scripts={},windows=[])
 def txt(n): return crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
 row=next(l for l in txt('skillinfo').splitlines() if l.startswith('29\t'));assert row.split('\t')[2:6]==['2','300','301','-1'];e['skill29_row']=row
 for i in (300,301):
  t=txt(f'spl{i}');slots=list(map(list,zip(*[list(map(int,l.split())) for l in t.splitlines()[1:13]])))
  assert slots==[[1,1,2,0,1,0,2,0,1,0,238,257]]+[[0]*12 for _ in range(5)]
  e['scripts'][f'spl{i}']=dict(plaintext=t,slots=slots)
 a=parse_ina_bytes(raw['data/sprite/ef257.ina']);ac=a['actions'][0]
 assert a['enabled']==[1]+[0]*7 and a['names'][0]=='ef557' and a['banks'][0]==0 and a['directions']==8
 assert len(a['actions'])==1 and ac['id']==0 and len(ac['steps'])==34 and ac['direction_offsets']==[0]*8
 for i,s in enumerate(ac['steps']):
  assert s['events']==[-1]*5
  assert s['layers'][0]['frame']==i and s['layers'][0]['flags']==32
  assert all(resolve(a,ac,s,0,d)==(i,False) for d in range(8))
  assert all(l['rotation']==0 and l['raw_aux']==[0]*3 for l in s['layers'])
  assert all((l['frame'],l['flags'])==((0,32) if i==0 and l['layer']==2 else (-1,0)) for l in s['layers'][1:])
 # Current public decoder caps an entire AN at 26 frames. Preserve it unchanged.
 # Split this pinned original by original marked header/payload boundaries, decode
 # one frame through the same existing parser, then restore original file offsets.
 b=raw['data/sprite/ef557.an'];count,=struct.unpack_from('<I',b);assert count==34
 pos=4;fs=[];total=0;overflow=0
 for i in range(count):
  assert pos+14<=len(b);marker,=struct.unpack_from('<H',b,pos);assert marker==0x7531
  size,=struct.unpack_from('<I',b,pos+10);end=pos+14+size;assert end<=len(b)
  f=decode_marked_an(struct.pack('<I',1)+b[pos:end],max_frames=1,max_pixels=400376)['frames'][0]
  total+=len(f['pixels']);assert total<=400376
  overflow+=sum(any(((c>>sh)&31)+31*k//30>31 for sh in (10,5,0)) for _,_,k,c in f['pixels'])
  f={k:v for k,v in f.items() if k not in ('pixels','record_stream')}
  f.update(index=i,source_offset=pos,next_offset=end);fs.append(f);pos=end
 assert pos==len(b) and total==400376
 e['effect']=dict(script='spl301',ina_resource='ef257',an_resource='ef557',ina=a,format='marked-rgb565',frames=fs,pixels=total,overflow_pixels_on_white=overflow,creation_count=2,trigger=1,attach=2,draw_pass=1,action=0,direction=0,motion=0,posture=1,offset=[0,0],ticks_per_step=2,first_visible_tick=0,completion_step=33,completion_tick=66,nominal_completion_ms=1650,cleanup_next_tick=67,successor_trigger=None,decode_method='34 original frame boundaries; existing decoder called 34 times at max_frames=1; original offsets restored; no decoder edit')
 with wave.open(io.BytesIO(raw['data/effect/0238.wav'])) as w:
  assert (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(44100,76255,2,2,'NONE')
  e['sound']=dict(id=238,loader_rows=[l for l in txt('Sound').splitlines() if l.split('\t')[-1]=='238'],rate=44100,frames=76255,channels=2,width=2,duration_ms=76255*1000/44100,requests_per_cast=2,request_at='each creation before first draw',pcm_sha256=sha(w.readframes(w.getnframes())))
 assert e['sound']['loader_rows']==['185\t238']
 a=parse_ina_bytes(raw['data/sprite/hg000.ina']);ac=next(x for x in a['actions'] if x['id']==3)
 assert len(ac['steps'])==20 and all(s['events']==[-1]*5 for s in ac['steps'])
 e['caster']=dict(type=0,action3=ac,step_ms=[duration_ms('player',i) for i in range(20)],total_ms=750,self_direction=0,uses_current_equipment_avatar=True,posture_requests_before_state3=[0,0],action_sound_events=[])
 p=PE(raw['MixMaster.exe']);tableva=0x41b028+29-2;j=p.read(tableva,1)[0]
 assert j==9 and p.u32(0x41affc+4*j)==0x41aed8
 assert p.call_target(0x41aee2)==p.call_target(0x41aef1)==0x437910
 assert p.read(0x41aee7,2)==bytes.fromhex('8bcd')
 assert p.u32(0x51c700+8)==0x436870 and p.u32(0x51c700+12)==0x436180
 routes={}
 for op,dest in [(0x45,0x4148a3),(0x66,0x414975),(0x99,0x414ba0)]:
  ix=p.read(0x415024+op,1)[0];assert p.u32(0x414e3c+4*ix)==dest
  routes[hex(op)]=dict(index=ix,table_byte_va=hex(0x415024+op),table_byte_hex=p.read(0x415024+op,1).hex(),pointer_va=hex(0x414e3c+4*ix),pointer_hex=p.read(0x414e3c+4*ix,4).hex(),route=hex(dest))
 e['dispatch']=dict(skill=29,skill_jump_byte_va=hex(tableva),skill_jump_byte_hex=p.read(tableva,1).hex(),skill_jump_index=j,entry='0x41aed8',create_calls=['0x41aee2','0x41aef1'],same_script_twice=True,level_scripts=[300,301],packet_routes=routes)
 lines=[]
 for l in asm.decode().splitlines():
  try:v=int(l[:8],16)
  except ValueError:continue
  lines.append((v,l))
 for old in ref['windows']:
  start,end=int(old['va'],16),int(old['end_exclusive'],16);b=p.read(start,end-start)
  assert sha(b)==old['sha256'] and b.hex()==old['hex']
  excerpt=[l for v,l in lines if start<=v<end];assert excerpt==old['disassembly']
  e['windows'].append(dict(label=old['label'].replace('28 double','29 double'),va=hex(start),end_exclusive=hex(end),file_offset=hex(p.offset(start)),hex=b.hex(),sha256=sha(b),disassembly=excerpt))
 trace=[];step=timer=0;done=deleted=False
 for tick in range(68):
  if tick:
   if done: deleted=True
   else:
    timer+=1
    if timer==2:
     timer=0;step+=1
     if step>=33:step=0;done=True
  trace.append(dict(tick=tick,step=step,completed=done,deleted=deleted))
 assert trace[64]['step']==trace[65]['step']==32 and trace[66]==dict(tick=66,step=0,completed=True,deleted=False) and trace[67]['deleted']
 e['synthetic_timing_trace']=trace
 e['limits']=['Static reconstruction, not Windows timing/audio playback or live service verification','Type0 owner self target result1 only; no other avatar types, pet or remote target claims','Shared handlers repinned against original PE; skill29 dispatcher independently indexed','No persistent status icon/aura assets researched; 45 state is independent of finite particles','Current service cost, effect id, duration, ownership and success receipts require separate verified service contract','Web receipt, dedupe, context and audio-lateness gates are product policy, not original request_id semantics']
 return e

def dump(e):return (json.dumps(e,ensure_ascii=False,indent=2)+'\n').encode()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');args=ap.parse_args();e=collect();b=dump(e)
 if args.write:
  assert OUT.is_dir() and not OUT.is_symlink();(OUT/'source.json').write_bytes(b)
  checks=dict(status='passed',original_files=len(INPUTS),bounded_pe_windows=len(e['windows']),frames=34,pixels=400376,instances=2,sound_requests=2,completion_tick=66,cleanup_tick=67,output_sha256={n:sha((OUT/n).read_bytes()) for n in ['probe.py','source.json','report.md']},reproduce='python3 -B /private/tmp/t977-exclusive/presentation/probe.py')
  (OUT/'checks.json').write_bytes(dump(checks))
 else:
  assert b==(OUT/'source.json').read_bytes(),'source reconstruction differs'
  checks=json.loads((OUT/'checks.json').read_text())
  for n,h in checks['output_sha256'].items():assert sha((OUT/n).read_bytes())==h,n
 print(json.dumps(dict(status='passed',source_sha256=sha(b),original_files=len(INPUTS),pe_windows=len(e['windows']),frames=34,pixels=400376,instances=2,sounds=2,completion_ms=1650,cleanup_ms=1675,sound_ms=e['sound']['duration_ms'])))
if __name__=='__main__':main()
