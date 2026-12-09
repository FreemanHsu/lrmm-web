#!/usr/bin/env python3
"""T1008 finite offline source reconstruction. No game execution or networking.
Default verifies fixed evidence; --write writes only sibling source.json.
"""
import argparse,hashlib,io,json,struct,sys,wave
from pathlib import Path
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
REPO=OUT.parents[1]
ROOT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sys.path[:0]=[str(REPO/'tools'),str(REPO/'gateway')]
from protocol import crypt,TABLE
from ina import parse_ina_bytes,FormatError,duration_ms
from fireball_effect import decode_marked_an
from build_pet_target_assets import decode_ordinary_an
from research_effect_timing import PE
sha=lambda b:hashlib.sha256(b).hexdigest()
INPUTS=['MixMaster.exe','data/script/skillinfo.sct','data/script/Sound.sct','data/script/spl262.sct','data/script/etcspl007.sct','data/sprite/ef253.ina','data/sprite/ef552.an','data/sprite/ef553.an','data/sprite/hg000.ina','data/effect/0234.wav','data/sprite/ef308.ina','data/sprite/ef308.an']
DEPS=['gateway/protocol.py','tools/ina.py','tools/fireball_effect.py','tools/build_pet_target_assets.py','tools/research_effect_timing.py']
REFS=['docs/evidence/t999-owner-cleanse-contract/source.json','docs/evidence/t993-snatcher-presentation/source.json','docs/evidence/t977-haste-presentation/source.json']
# Only bounded, relevant windows; existing assembly is evidence, not executed.
WINDOWS=[('99 dispatch and level',0x404090,0x4041f8),('result gate',0x401470,0x401540),('9A decode and owner presentation',0x40f4b0,0x40f613),('25 script lookup',0x41aab7,0x41aafa),('own pet target resolve',0x41ab7d,0x41abd5),('owner target resolve and direction',0x41abd5,0x41ac9d),('25 double create state3 and local poison flag',0x41aed8,0x41af92),('skill jump table data',0x41affc,0x41b044),('skillinfo mapping loader',0x424c58,0x424ded),('script array loader',0x424ac8,0x424b09),('script loader format exclusions',0x436b50,0x436d35),('script header loader',0x436d35,0x436e6a),('script six slots loader',0x436e6a,0x4374e4),('default slot offsets',0x435c00,0x435c70),('create attach sound owner pet lists',0x437910,0x437b1e),('effect config direction0',0x435c70,0x435e0d),('attached location and posture',0x436330,0x436589),('owner tail insertion',0x41a760,0x41a7c6),('pet tail insertion',0x417af0,0x417b40),('owner pass1 draw',0x419b00,0x419b40),('owner after body update entry',0x41a250,0x41a2ad),('pet pass1 draw',0x4175b0,0x4175f2),('pet after body call',0x417620,0x41763b),('owner cleanup',0x419880,0x419991),('pet cleanup',0x4177a0,0x417821),('follow target motion0',0x436870,0x436913),('timer dispatch',0x4369dd,0x4369fc),('effect vtable',0x51c700,0x51c718),('finite timer',0x436180,0x4361dd),('completion',0x435ee0,0x435fa9),('successor trigger',0x437ff3,0x43801e),('type0 alternating action timer',0x4187d4,0x4188ab),('sound mixer switch volume',0x4218e0,0x421901),('clock25ms',0x42f608,0x42f614),('self direction0',0x4483b0,0x448409),('45 flags only',0x40d4c0,0x40d69c),('INA loader names',0x45b38a,0x45b3d6),('INA loader actions and fread',0x45b3d6,0x45b63c),('INA enabled AN lookup',0x45b677,0x45b6ab),('AN filename',0x45aa43,0x45aa68),('AN filename literal',0x51d234,0x51d23c),('INA draw order visibility frames',0x45b870,0x45bac5),('marked RGB565 conversion',0x454d40,0x454e06),('marked arithmetic',0x4561b0,0x45627e),('local flag rendering consumer',0x451340,0x45148f)]
def collect():
 pins=json.loads((OUT/'pins.json').read_text());raw={n:(ROOT/n).read_bytes() for n in INPUTS};ab=ASM.read_bytes()
 actual={'sources':{n:sha(b) for n,b in raw.items()},'asm':sha(ab),'dependencies':{n:sha((REPO/n).read_bytes()) for n in DEPS},'references':{n:sha((REPO/n).read_bytes()) for n in REFS}}
 assert actual==pins,'Pinned source drift'
 assert actual['sources']['MixMaster.exe']=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
 assert actual['asm']=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
 p=PE(raw['MixMaster.exe']); e={'task':'T1008','baseline':'d858e51e','offline_only':True,'windows_verified':False,'client_root':str(ROOT),'asm_path':str(ASM),'pins':actual,'windows':[]}
 lines=[(i+1,int(l[:8],16),l) for i,l in enumerate(ab.decode().splitlines())]
 for label,a,b in WINDOWS:
  d=p.read(a,b-a);e['windows'].append(dict(label=label,va=hex(a),end_exclusive=hex(b),file_offset=hex(p.offset(a)),hex=d.hex(),sha256=sha(d),disassembly=[dict(line=i,text=l) for i,v,l in lines if a<=v<b]))
 def txt(n):return crypt(raw[f'data/script/{n}.sct'],123,TABLE[500]).decode('gb18030')
 e['skill25_row']=next(l for l in txt('skillinfo').splitlines() if l.startswith('25\t'))
 assert list(map(int,e['skill25_row'].split('\t')[2:10]))==[3,260,261,262,-1,-1,-1,-1]
 e['scripts']={}
 for n in ['spl262','etcspl007']:
  t=txt(n);slots=list(map(list,zip(*[list(map(int,l.split())) for l in t.splitlines()[1:13]])))
  assert slots==[[1,1,2,0,1,0,2,0,1,0,234 if n=='spl262' else 0,253 if n=='spl262' else 308]]+[[0]*12 for _ in range(5)]
  e['scripts'][n]=dict(plaintext=t,slots=slots,plaintext_sha256=sha(t.encode('gb18030')))
 assert p.read(0x41b03f,1)==b'\x09' and p.u32(0x41b020)==0x41aed8
 assert p.call_target(0x41aee2)==p.call_target(0x41aef1)==0x437910
 e['dispatch']=dict(skill25_byte_va='0x41b03f',index=9,pointer_va='0x41b020',entry='0x41aed8',creation_calls=['0x41aee2','0x41aef1'],normal_instance_count=2,creation_sound_requests=[234,234],accepted_results=[1,14],result14_extra='type2 etcspl007 / ef308, no extra creation sound',result0='message0x90; no cast state or effect from this entry',result_table={str(i):hex(p.u32(0x401514+4*i)) for i in range(11)},self='owner list41a760',ownpet='pet list417af0',effect10_required=False)
 e['an']={}
 for n in ['ef552','ef553']:
  d=raw[f'data/sprite/{n}.an'];count=struct.unpack_from('<I',d)[0];assert count==34;pos=4;fs=[]
  for i in range(count):
   assert struct.unpack_from('<H',d,pos)[0]==0x7531
   size=struct.unpack_from('<I',d,pos+10)[0];end=pos+14+size
   f=decode_marked_an(struct.pack('<I',1)+d[pos:end],max_frames=1,max_pixels=1000000)['frames'][0]
   f.update(index=i,source_offset=pos,next_offset=end)
   fs.append({**{k:v for k,v in f.items() if k not in ('pixels','record_stream')},'pixel_count':len(f['pixels'])});pos=end
  assert pos==len(d)
  e['an'][n]=dict(format='marked_rgb565',frames=fs,pixels=sum(f['pixel_count'] for f in fs))
 b=raw['data/sprite/ef253.ina'];assert len(b)==2555
 enabled=list(b[4:12]);names=[b[12+50*i:62+50*i].split(b'\0')[0].decode('cp949',errors='replace') for i in range(8)]
 h=struct.unpack_from('<8I2I8I',b,412);a=struct.unpack_from('<IIi',b,484)
 assert enabled==[1,1,0,0,0,0,0,0] and names[:2]==['ef552','ef553'] and a==(0,34,0)
 assert h==(34,34,0,0,0,0,0,0,1,1,0,0,0,0,0,0,0,0)
 try:parse_ina_bytes(b)
 except FormatError as err:strict_error=str(err)
 else:raise AssertionError('Expected incomplete source')
 steps=[]
 for i in range(28):
  off=496+74*i;ev=list(struct.unpack_from('<5h',b,off));layers=[]
  assert ev==[-1]*5
  for l in range(2):
   lo=off+10+8*l;r=struct.unpack_from('<bhbbbbB',b,lo);assert r==(l,i,0,0,0,0,32)
   layers.append(dict(layer=l,offset=lo,hex=b[lo:lo+8].hex(),order=r[0],frame=r[1],rotation=r[2],raw_aux=list(r[3:6]),flags=r[6]))
  steps.append(dict(step=i,offset=off,events=ev,layers=layers))
 e['ina253']=dict(actual_bytes=2555,declared_bytes=496+34*74,missing_bytes=457,header_hex=b[:496].hex(),enabled=enabled,names=names,strides=list(h[:8]),directions=1,banks=list(h[10:]),action=0,declared_steps=34,strict_error=strict_error,complete_steps=27,complete_enabled_steps=28,missing_enabled_steps=list(range(28,34)),missing_start='step27/layer6 rotation+three aux+flags absent (5B), layer7 absent (8B); steps28..33 entirely absent (444B)',steps=steps,tail_offset=2494,tail_hex=b[2494:].hex(),projection='Evidence only; NOT a complete INA nor a renderable replacement; no padding or guessed frames')
 # Complete result14 resource is independent of incomplete main source.
 b=raw['data/sprite/ef308.ina'];ina=parse_ina_bytes(b);fs=decode_ordinary_an(raw['data/sprite/ef308.an'])
 e['result14_extra']=dict(ina=ina,frames=[{**{k:v for k,v in f.items() if k not in ('pixels','record_stream')},'pixel_count':len(f['pixels'])} for f in fs],completion_ms=1450,cleanup_ms=1475,first_nonempty_ms=850)
 assert len(ina['actions'][0]['steps'])==30 and len(fs)==9
 caster=next(a for a in parse_ina_bytes(raw['data/sprite/hg000.ina'])['actions'] if a['id']==3)
 assert len(caster['steps'])==20 and all(s['events']==[-1]*5 for s in caster['steps'])
 e['caster_type0']=dict(action=caster,step_ms=[duration_ms('player',i) for i in range(20)],nominal_ms=750,self_direction=0,ownpet_direction='4483b0(cells delta)',equipment_preserved=True)
 with wave.open(io.BytesIO(raw['data/effect/0234.wav'])) as w:
  assert (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())==(44100,2,2,84031)
  e['sound234']=dict(sample_rate=w.getframerate(),channels=w.getnchannels(),sample_width=w.getsampwidth(),frames=w.getnframes(),duration_ms=w.getnframes()*1000/w.getframerate(),pcm_sha256=sha(w.readframes(w.getnframes())),loader_rows=[l for l in txt('Sound').splitlines() if l.split('\t')[-1]=='234'])
 e['timing']=dict(tick_ms=25,ticks_per_step=2,conditional_header_completion_tick=66,conditional_header_completion_ms=1650,conditional_header_cleanup_tick=67,conditional_header_cleanup_ms=1675,condition='Only if original loader instantiates declared34 steps despite truncated file; not runtime/full visual proof',source_backed_enabled_steps='0..27; nominal tick0..55 (0..1375ms); step28 begins1400ms but has no source records',successor_trigger=None)
 e['limits']=['Original ef253 INA lacks enabled final6 steps; no complete animation implementation authorized','No Windows run, EOF loader memory behavior, actual mixer/phase or interruption verification','No actual pet species/action2 timing or event sound derivation; no replacement by mh001','99/9A overlap/dedup and real network order not tested','45 effect10 UI flags do not gate/replay/stop these finite instances; effect8/15 expiry causality remains T999','No backend, UI, cache or public source changes']
 e['disassembly_caveat']='40f4b0 starts PE83ec188b4c241c5357; existing linear ASM initially misaligned until40f4b7; jump tables are data.'
 return e

def dump(v):return (json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');args=ap.parse_args();assert OUT.name=='t1008' and OUT.parent.name=='var' and not OUT.is_symlink()
 e=collect();b=dump(e)
 if args.write:(OUT/'source.json').write_bytes(b)
 else:assert b==(OUT/'source.json').read_bytes(),'Evidence reconstruction changed'
 print(json.dumps(dict(status='passed',sources=len(INPUTS),windows=len(WINDOWS),source_sha256=sha(b),strict_ina_rejection=e['ina253']['strict_error'],missing_enabled_steps=e['ina253']['missing_enabled_steps'],an_pixels={n:x['pixels'] for n,x in e['an'].items()},sound234_ms=e['sound234']['duration_ms'])))
if __name__=='__main__':main()
