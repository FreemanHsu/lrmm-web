#!/usr/bin/env python3
"""Bounded T920: default archive/synthetic; --sources rereads originals, stdout only.
No network, configuration, cache, credential, process control or game operations.
"""
import argparse, io, json, runpy, struct, sys, wave
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]
old=runpy.run_path(str(ROOT/'docs/evidence/t904-pet20-presentation/probe.py'))
CLIENT=old['CLIENT']; ASM=old['ASM']; SHA=old['SHA']; parse=old['parse_ina_bytes']; resolve=old['resolve']
SCRIPTS=['spl012','spl016','spl072','spl076']+[f'spl{x}' for x in range(200,206)]+['etcspl007']
EFFECTS=['ef160','ef161','ef170','ef171','ef070','ef080']+[f'ef{x:03}' for x in (61,62,63,71,72,73)]+['ef308']
ACTORS={327:'mh160',341:'mh180',2034:'mh735',2035:'mh731'}
SOUNDS=[92,93,98,189]
INPUTS=['MixMaster.exe','data/script/skillinfo.sct','data/script/monster.sct','data/script/Sound.sct']+[f'data/script/{n}.sct' for n in SCRIPTS]+[f'data/sprite/{n}.{e}' for n in EFFECTS+list(ACTORS.values()) for e in ('an','ina')]+[f'data/effect/{n:04}.wav' for n in SOUNDS]
WINDOWS=old['WINDOWS']+[
 ('pet21 level3/7 cosmetic random selection',0x4182a1,0x418370),
 ('pet15 slot1 active conditional',0x4183e4,0x418422),
 ('complete pet skill jump table',0x4184ac,0x4184d0),
 ('completed type1 successor dispatch',0x435f4e,0x435fa9),
 ('successor resolves objects and increments trigger',0x437ea0,0x438023),
 ('45 monster state bit only',0x40d4f3,0x40d54f),
 ('local CRT random function',0x4f88ab,0x4f88cd)]
DEPS=['docs/evidence/t904-pet20-presentation/probe.py','docs/evidence/t904-pet20-presentation/source.json','tools/ina.py','tools/research_inventory.py','tools/fireball_effect.py','gateway/protocol.py']

def collect():
 raw={n:(CLIENT/n).read_bytes() for n in INPUTS}
 assert SHA(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 asm=ASM.read_bytes();assert SHA(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 lines=[]
 for l in asm.decode().splitlines():
  try:a=int(l[:8],16)
  except ValueError:continue
  lines.append((a,l))
 out=dict(task='T920',baseline='58992a43',offline_only=True,live_verified=False,windows_playback_verified=False,client_root=str(CLIENT),asm_path=str(ASM),asm_sha256=SHA(asm),source_sha256={n:SHA(b) for n,b in raw.items()},dependencies_sha256={n:SHA((ROOT/n).read_bytes()) for n in DEPS},windows=[],scripts={},effects={},actors={},sounds={})
 for label,lo,hi in WINDOWS:
  b=old['virtual_read'](raw['MixMaster.exe'],lo,hi-lo)
  out['windows'].append(dict(label=label,va=hex(lo),end_exclusive=hex(hi),hex=b.hex(),sha256=SHA(b),disassembly=[l for a,l in lines if lo<=a<hi] if lo<0x500000 else []))
 def txt(n):return old['crypt'](raw[f'data/script/{n}.sct'],123,old['TABLE'][500]).decode('gb18030')
 out['skill_rows']=[l for l in txt('skillinfo').splitlines() if l.split('\t')[0] in ['15','21']]
 out['monster_rows']=[l for l in txt('monster').splitlines() if l.split('\t')[0] in list(map(str,ACTORS))]
 out['sound_rows']=[list(map(int,l.split())) for l in txt('Sound').splitlines() if len(l.split())==2 and int(l.split()[1]) in SOUNDS]
 for n in SCRIPTS:
  t=txt(n);nums=[list(map(int,l.split())) for l in t.splitlines()[1:13]]
  assert len(nums)==12 and all(len(row)==6 for row in nums)
  out['scripts'][n]=dict(plaintext=t,slots=[list(v) for v in zip(*nums)])
 for n in EFFECTS:
  ina=parse(raw[f'data/sprite/{n}.ina'])
  if n=='ef308':
   frames=old['ordinary'](raw[f'data/sprite/{n}.an']);stats=dict(format='ordinary-rgb555',pixels=sum(f['pixels'] for f in frames))
  else:
   an=old['decode_marked_an'](raw[f'data/sprite/{n}.an'],max_frames=26,max_pixels=1000000)
   frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in an['frames']]
   counts=Counter(p[2] for f in an['frames'] for p in f['pixels'])
   stats=dict(format='marked-rgb565',pixels=sum(counts.values()),keep_counts={str(k):v for k,v in sorted(counts.items())})
  out['effects'][n]=dict(ina=ina,frames=frames,**stats)
 for resource,n in ACTORS.items():
  ina=parse(raw[f'data/sprite/{n}.ina']);a=next(a for a in ina['actions'] if a['id']==3);layer=ina['enabled'].index(1)
  out['actors'][str(resource)]=dict(sprite=n,layer=layer,ina_header={k:v for k,v in ina.items() if k!='actions'},action3=a,resolved=[[list(resolve(ina,a,s,layer,d)) for s in a['steps']] for d in range(8)],ticks_per_step=2,total_ticks=2*len(a['steps']))
 for n in SOUNDS:
  with wave.open(io.BytesIO(raw[f'data/effect/{n:04}.wav'])) as w:
   pcm=w.readframes(w.getnframes());assert w.getcomptype()=='NONE' and len(pcm)==w.getnframes()*w.getnchannels()*w.getsampwidth()
   out['sounds'][str(n)]=dict(rate=w.getframerate(),frames=w.getnframes(),channels=w.getnchannels(),width=w.getsampwidth(),pcm_sha256=SHA(pcm))
 return out

def check(ref):
 for w in ref['windows']:
  b=bytes.fromhex(w['hex']);assert SHA(b)==w['sha256'] and len(b)==int(w['end_exclusive'],16)-int(w['va'],16)
 def read(a,n):
  w=next(w for w in ref['windows'] if int(w['va'],16)<=a and a+n<=int(w['end_exclusive'],16));o=a-int(w['va'],16);return bytes.fromhex(w['hex'])[o:o+n]
 def u32(a):return struct.unpack('<I',read(a,4))[0]
 assert u32(0x401514)==0x401488 and u32(0x401518)==0x4014ce
 assert u32(0x4184ac+4)==0x4183e4 and u32(0x4184ac+7*4)==0x4182a1
 assert read(0x41832e,6)==b'\x81\xc1'+struct.pack('<I',0x9876a8+203*0x278)
 assert read(0x418365,6)==b'\x81\xc1'+struct.pack('<I',0x9876a8+200*0x278)
 assert read(0x4183f9,10)==b'\xc7\x80'+struct.pack('<II',0x987714,0)
 assert read(0x418409,10)==b'\xc7\x80'+struct.pack('<II',0x987714,1)
 assert read(0x418430,5)==b'\xb9'+struct.pack('<I',0x984708+7*0x278)
 assert [r.split('\t')[3:10] for r in ref['skill_rows']]==[[str(i) for i in range(10,17)],[str(i) for i in range(70,77)]]
 expected={'spl012':[(0,1,0,92,160),(1,2,1,93,161)],'spl016':[(0,1,0,92,170),(1,2,1,93,171)],'spl072':[(0,1,0,98,70)],'spl076':[(0,1,0,98,80)],'etcspl007':[(0,1,0,0,308)]}
 expected.update({f'spl{x}':[(0,1,0,98,61+x-200)] for x in range(200,203)})
 expected.update({f'spl{x}':[(0,1,0,98,71+x-203)] for x in range(203,206)})
 for n,slots in expected.items():
  want=[[0]*12 for _ in range(6)]
  for idx,tr,act,snd,ef in slots:want[idx]=[1,tr,2,0,1,act,2,0,1,0,snd,ef]
  assert ref['scripts'][n]['slots']==want
 timelines={}
 for n,e in ref['effects'].items():
  action=1 if n in ['ef161','ef171'] else 0;a=next(a for a in e['ina']['actions'] if a['id']==action)
  assert e['ina']['enabled']==[1,0,0,0,0,0,0,0] and e['ina']['banks'][0]==0
  assert all(s['events']==[-1]*5 for s in a['steps']);visible=[]
  for idx,s in enumerate(a['steps']):
   f=s['layers'][0]['frame'];assert 0<=f<len(e['frames'])
   if s['layers'][0]['flags']&32 and e['frames'][f]['width'] and e['frames'][f]['height']:visible.append(idx)
  count=len(a['steps']);step=timer=0
  for tick in range(1,2*(count-1)+1):
   timer+=1
   if timer==2:timer=0;step+=1
   if step==count-1:step=0
  assert step==0
  timelines[n]=dict(action=action,step_count=count,frame_count=len(e['frames']),completion_tick=tick,first_visible_step=min(visible),first_visible_tick=2*min(visible))
 assert timelines['ef308']['first_visible_tick']==34
 assert timelines['ef161']['first_visible_tick']==22 and timelines['ef171']['first_visible_tick']==30
 for r,steps in [('327',10),('341',12),('2034',20),('2035',17)]:assert len(ref['actors'][r]['action3']['steps'])==steps
 assert [(j,s['events'][0]) for j,s in enumerate(ref['actors']['327']['action3']['steps']) if s['events'][0]!=-1]==[(6,189)]
 assert all(s['events'][0]==-1 for r in ['341','2034','2035'] for s in ref['actors'][r]['action3']['steps'])
 for snd in SOUNDS:assert any(row[1]==snd for row in ref['sound_rows'])
 cases={}
 for lv,first,follow,base,extra in [(3,'ef160','ef161','ef070',['ef071','ef072','ef073']),(7,'ef170','ef171','ef080',['ef061','ef062','ef063'])]:
  for result in [0,1,14]:
   cases[f'15/{lv}/{result}']=[] if result==0 else [first]+([follow] if result==1 else ['ef308'])
   cases[f'21/{lv}/{result}']=[] if result==0 else [base,{'choose_one':extra}]+(['ef308'] if result==14 else [])
 return dict(archive_checks='passed',synthetic_checks='passed',source_files=len(ref['source_sha256']),windows=len(ref['windows']),effect_timelines=timelines,result_resources=cases,live_verified=False,windows_playback_verified=False)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sources',action='store_true');args=p.parse_args()
 path=Path(__file__).with_name('source.json');ref=json.loads(path.read_text());out=check(ref)
 if args.sources:assert collect()==ref,'Original source collection differs from archive'
 out['source_checks']='passed' if args.sources else 'not_run';out['evidence_sha256']=SHA(path.read_bytes())
 print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
