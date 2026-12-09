#!/usr/bin/env python3
"""T957 bounded offline reconstruction; only --write writes this /tmp directory.
No game/network/configuration/cache/credential/service operations.
Default rereads exact original inputs, compares source.json, verifies manifest.
"""
import argparse, hashlib, io, json, sys, wave
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode = True
REPO = Path('/Users/jun/Repos/lrmm-web')
OUT = Path('/tmp/t957-bind-presentation')
CLIENT = Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM = Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sys.path[:0] = [str(REPO/'tools'), str(REPO/'gateway')]
from protocol import crypt, TABLE
from ina import parse_ina_bytes, duration_ms, resolve
from fireball_effect import decode_marked_an
from research_effect_timing import PE
sha = lambda b: hashlib.sha256(b).hexdigest()
SCRIPTS = ['spl190','spl200','spl201','spl202']
EFFECTS = ['ef060','ef061','ef062','ef063']
INPUTS = ['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct'] + [f'data/script/{n}.sct' for n in SCRIPTS] + [f'data/sprite/{n}.{ext}' for n in EFFECTS for ext in ('an','ina')] + ['data/effect/0098.wav','data/sprite/hg000.ina']
DEPS = ['tools/ina.py','tools/fireball_effect.py','tools/research_effect_timing.py','gateway/protocol.py',
        'docs/evidence/t949-bind-configuration/profiles.json','docs/evidence/t955-weaken-presentation/source.json',
        'docs/evidence/t920-pet15-21-presentation/source.json','docs/tasks/T719-pet-heal-presentation-contract.md',
        'docs/tasks/T735-fireball-visual-contract.md']
T956 = Path('/Users/jun/.codex/worktrees/t956/lrmm-web/docs/tasks/T956-owner-weaken-presentation.md')
WINDOWS = [
 ('99 local owner level/result gate',0x404099,0x4041f8),('result gate',0x401470,0x401540),
 ('owner skill/level script lookup',0x41aab7,0x41aafa),('target direction and skill dispatch',0x41abd0,0x41ac9d),
 ('skill10 level1 route',0x41ace7,0x41ad06),('skill10 level1 base and random extra',0x41ad80,0x41adb7),
 ('final create and caster state3',0x41aee7,0x41af1f),('skill10 jump table',0x41affc,0x41b044),
 ('CRT cosmetic random',0x4f88ab,0x4f88ce),('active trigger/attach sound/list',0x437990,0x437b0d),
 ('effect constructor config',0x435c70,0x435e00),('posture death guard',0x436531,0x436589),
 ('target list tail insertion',0x417af0,0x417b40),('target body and after-body pass',0x4175b0,0x417630),
 ('target timer/cleanup',0x4177a0,0x417821),('finite timer',0x436180,0x4361dd),
 ('completion and potential successor',0x435ee0,0x435fa9),('successor trigger lookup',0x437ff3,0x438023),
 ('45 monster flags only',0x40d4f3,0x40d54f),('player alternating timer and action event',0x4187d4,0x418869),
 ('INA visibility flags',0x45b95b,0x45b972),('global sound request',0x4218e0,0x421901),
 ('mixer track selection/start',0x453f60,0x45403b),('25ms clock',0x42f608,0x42f614)]

def collect():
 raw={n:(CLIENT/n).read_bytes() for n in INPUTS}
 assert sha(raw['MixMaster.exe'])=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 asm=ASM.read_bytes();assert sha(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 oldraw=(REPO/'docs/evidence/t920-pet15-21-presentation/source.json').read_bytes()
 assert sha(oldraw)=='c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b'
 old=json.loads(oldraw)
 assert sha((REPO/'docs/evidence/t955-weaken-presentation/source.json').read_bytes())=='9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad'
 out=dict(task='T957',baseline='a6aea1ff',scope='owner_bind skill10 level1 normal99 result1; static originals only',
   offline_only=True,live_cast_verified=False,windows_playback_verified=False,client_root=str(CLIENT),asm_path=str(ASM),
   asm_sha256=sha(asm),source_sha256={n:sha(b) for n,b in raw.items()},
   dependencies_sha256={n:sha((REPO/n).read_bytes()) for n in DEPS},t956_task_sha256=sha(T956.read_bytes()),
   scripts={},effects={},sounds={},windows=[])
 def txt(n):return crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
 row=next(l for l in txt('skillinfo').splitlines() if l.startswith('10\t'))
 assert row.split('\t')[3]=='190';out['skill10_row']=row
 for n,res in zip(SCRIPTS,[60,61,62,63]):
  t=txt(n);rows=[list(map(int,l.split())) for l in t.splitlines()[1:13]]
  assert len(rows)==12 and all(len(r)==6 for r in rows)
  slots=list(map(list,zip(*rows)))
  assert slots==[[1,1,2,0,1,0,2,0,1,0,98,res]]+[[0]*12 for _ in range(5)]
  out['scripts'][n]=dict(plaintext=t,slots=slots)
  if n!='spl190':assert out['scripts'][n]==old['scripts'][n]
 expected_pixels=[113758,43805,44930,47749]
 for n,count,pixels in zip(EFFECTS,[24,13,13,13],expected_pixels):
  ina=parse_ina_bytes(raw[f'data/sprite/{n}.ina'])
  decoded=decode_marked_an(raw[f'data/sprite/{n}.an'],max_frames=count,max_pixels=pixels)
  fs=decoded['frames'];assert len(fs)==count and sum(len(f['pixels']) for f in fs)==pixels
  assert ina['directions']==1 and ina['enabled']==[1]+[0]*7 and ina['banks'][0]==0
  assert len(ina['actions'])==1;action=ina['actions'][0];assert action['id']==0 and len(action['steps'])==48
  assert action['direction_offsets']==[0]
  steps=[]
  for s in action['steps']:
   assert s['events']==[-1]*5
   for j,l in enumerate(s['layers']):
    assert l['order']==[j] and l['rotation']==0 and l['raw_aux']==[0]*3
    if j:assert l['flags']==0 and l['frame']==-1
   l=s['layers'][0];assert resolve(ina,action,s,0,0)==(l['frame'],False)
   steps.append(dict(frame=l['frame'],flags=l['flags'],visible=(l['flags']&0xf0)>0x10))
  expected=([[i//2,32] for i in range(48)] if n=='ef060' else
    [[0,0]]*19+[[0,31],[0,63],[0,32]]+[[i,32] for i in range(1,13) for _ in range(2)]+[[12,32]]*2)
  assert [[s['frame'],s['flags']] for s in steps]==expected
  counts=Counter(p[2] for f in fs for p in f['pixels'])
  out['effects'][n]=dict(ina=ina,format='marked-rgb565',frames=[{k:v for k,v in f.items() if k not in ('pixels','record_stream')} for f in fs],
    pixels=pixels,keep_counts={str(k):v for k,v in sorted(counts.items())},
    overflow_pixels_on_white=sum(any(((c>>sh)&31)+31*k//30>31 for sh in [10,5,0]) for f in fs for _,_,k,c in f['pixels']),
    steps=steps,completion_step=47,completion_tick=94,nominal_completion_ms=2350,
    first_visible_step=next(i for i,s in enumerate(steps) if s['visible']),
    script=SCRIPTS[EFFECTS.index(n)],creation_sound=98,active=1,trigger=1,attach=2,draw_pass=1,action=0,
    motion=0,posture=1,direction=0,offset=[0,0],ticks_per_step=2,successor_trigger=None)
  if n!='ef060':
   for key in ['ina','format','frames','pixels','keep_counts']:assert out['effects'][n][key]==old['effects'][n][key]
   for ext in ('an','ina'):assert out['source_sha256'][f'data/sprite/{n}.{ext}']==old['source_sha256'][f'data/sprite/{n}.{ext}']
 with wave.open(io.BytesIO(raw['data/effect/0098.wav'])) as w:
  assert (w.getframerate(),w.getnframes(),w.getnchannels(),w.getsampwidth(),w.getcomptype())==(22050,37703,2,2,'NONE')
  pcm=w.readframes(w.getnframes())
  out['sounds']['98']=dict(rate=w.getframerate(),frames=w.getnframes(),channels=w.getnchannels(),width=w.getsampwidth(),pcm_sha256=sha(pcm))
 assert out['sounds']['98']==old['sounds']['98']
 out['sound_loader_rows']=[l for l in txt('Sound').splitlines() if l.split('\t')[-1]=='98'];assert out['sound_loader_rows']==['87\t98']
 a=parse_ina_bytes(raw['data/sprite/hg000.ina']);ac=next(x for x in a['actions'] if x['id']==3)
 assert len(ac['steps'])==20 and all(s['events']==[-1]*5 for s in ac['steps'])
 out['caster']=dict(type=0,resource='hg000',header={k:v for k,v in a.items() if k!='actions'},action3=ac,
   step_ms=[duration_ms('player',i) for i in range(20)],total_ms=750,
   direction_grid_dy_positive_to_negative=[[0,1,2],[7,0,3],[6,5,4]],uses_current_equipment_avatar=True,sound_events=[])
 assert sum(out['caster']['step_ms'])==750
 p=PE(raw['MixMaster.exe']);j=p.read(0x41b028+10-2,1)[0];assert j==5 and p.u32(0x41affc+4*j)==0x41ace7
 assert p.call_target(0x41ad8a)==0x437910 and p.call_target(0x41ad97)==0x4f88ab and p.call_target(0x41aef1)==0x437910
 assert p.read(0x41ad9d,5)==bytes.fromhex('b903000000') and p.read(0x41adac,6)==bytes.fromhex('81c168649a00')
 assert (0x9a6468-0x9876a8)//0x278==200 and (0x9a6468-0x9876a8)%0x278==0
 out['dispatch']=dict(jump_index=j,entry='0x41ace7',base_script=190,random_function='0x4f88ab',random_return_range=[0,32767],
  random_divisor=3,random_base='0x9a6468',script_table_base='0x9876a8',script_stride=632,
  selected_scripts=[200,201,202],creation_order=['spl190','one of spl200/spl201/spl202'],creation_sound_requests=[98,98],
  selection_frozen_per_event=True,not_exact_equal_probability=True)
 lines=[]
 for l in asm.decode().splitlines():
  try:v=int(l[:8],16)
  except ValueError:continue
  lines.append((v,l))
 for label,start,end in WINDOWS:
  b=p.read(start,end-start)
  out['windows'].append(dict(label=label,va=hex(start),end_exclusive=hex(end),sha256=sha(b),hex=b.hex(),disassembly=[l for v,l in lines if start<=v<end]))
 # Finite stage model: last index completes and resets; it is not a full 48*50ms loop.
 for effect in out['effects'].values():
  step=timer=0;first=None
  for tick in range(95):
   if effect['steps'][step]['visible'] and first is None:first=tick
   if tick==94:break
   timer+=1
   if timer==2:
    timer=0;step+=1
    if step>=47:step=0
  assert first==(0 if effect['script']=='spl190' else 40) and step==0
 return out

def dump(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write',action='store_true');args=parser.parse_args()
 e=collect();b=dump(e)
 if args.write:
  assert OUT.is_dir() and not OUT.is_symlink()
  (OUT/'source.json').write_bytes(b)
  manifest=dict(task='T957',baseline='a6aea1ff',output_sha256={n:sha((OUT/n).read_bytes()) for n in ['report.md','source.json','probe.py']},
    source_sha256=e['source_sha256'],asm_sha256=e['asm_sha256'],dependencies_sha256=e['dependencies_sha256'],t956_task_sha256=e['t956_task_sha256'],
    reproducible_command='python3 -B /tmp/t957-bind-presentation/probe.py',manifest_excludes_own_hash=True)
  (OUT/'manifest.json').write_bytes(dump(manifest))
 else:
  assert b==(OUT/'source.json').read_bytes(),'Rebuilt source differs'
  manifest=json.loads((OUT/'manifest.json').read_bytes())
  for n,digest in manifest['output_sha256'].items():assert sha((OUT/n).read_bytes())==digest,n
  assert manifest['source_sha256']==e['source_sha256'] and manifest['dependencies_sha256']==e['dependencies_sha256']
 print(json.dumps(dict(status='passed',mode='write' if args.write else 'rebuild-and-manifest-check',original_files=len(INPUTS),pe_windows=len(WINDOWS),
   source_json_sha256=sha(b),frames=sum(len(x['frames']) for x in e['effects'].values()),pixels=sum(x['pixels'] for x in e['effects'].values()),
   effect_summary={n:dict(frames=len(x['frames']),pixels=x['pixels'],first_visible_tick=x['first_visible_step']*2,completion_tick=x['completion_tick']) for n,x in e['effects'].items()}),ensure_ascii=False))
if __name__=='__main__':main()
