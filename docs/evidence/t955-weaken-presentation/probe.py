import sys, json, hashlib, io, wave
from pathlib import Path
sys.dont_write_bytecode=True
REPO=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(REPO/'tools'),str(REPO/'gateway')]
from protocol import crypt,TABLE
from ina import parse_ina_bytes,resolve
from research_effect_timing import PE
from build_pet_target_assets import effect_pack,evidence
ROOT=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
ASM=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt')
sha=lambda b:hashlib.sha256(b).hexdigest()
e={'source_sha256':{},'scripts':{},'effects':{},'windows':[],'sounds':{}}
raw={}
def read(n):
 b=(ROOT/n).read_bytes();raw[n]=b;e['source_sha256'][n]=sha(b);return b
def sct(n):return crypt(read('data/script/'+n+'.sct'),123,TABLE[500]).decode('gb18030')
exe=read('MixMaster.exe');assert sha(exe)=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
asm=ASM.read_bytes();e['asm_sha256']=sha(asm);assert sha(asm)=='baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e'
p=PE(exe);lines=asm.decode().splitlines()
e['skill9_row']=next(l for l in sct('skillinfo').splitlines() if l.startswith('9\t'))
assert e['skill9_row'].split('\t')[3]=='180'
for n in ['spl180','spl061','spl185','etcspl007']:
 t=sct(n);slots=list(map(list,zip(*[list(map(int,r.split())) for r in t.splitlines()[1:13]])))
 e['scripts'][n]={'plaintext':t,'slots':slots}
assert e['scripts']['spl180']['slots']==e['scripts']['spl061']['slots']
j=p.read(0x41b028+9-2,1)[0];assert p.u32(0x41affc+4*j)==0x41adb7
assert (0x9a3f60-0x9876a8)//0x278==185
ref=evidence()
for n in ['ef090','ef091','ef308']:
 for ext in ['an','ina']:
  key=f'data/sprite/{n}.{ext}';read(key);assert e['source_sha256'][key]==ref['source_sha256'][key]
 pack=effect_pack(raw,n,ref['effects'][n])
 e['effects'][n]={k:v for k,v in pack.items() if k!='frames'}
 e['effects'][n]['frames']=[{k:v for k,v in f.items() if k!='pixels'} for f in pack['frames']]
 e['effects'][n]['pixel_count']=sum(len(f['pixels']) for f in pack['frames'])
 e['effects'][n]['original_frame_proofs']=ref['effects'][n]['frames']
sounds=sct('Sound').splitlines()
for id in [97,148]:
 key=f'data/effect/{id:04}.wav';b=read(key)
 with wave.open(io.BytesIO(b)) as w:e['sounds'][str(id)]={'channels':w.getnchannels(),'sample_rate':w.getframerate(),'sample_width':w.getsampwidth(),'frames':w.getnframes()}
 e['sounds'][str(id)]['loader_rows']=[l for l in sounds if l.split('\t')[-1]==str(id)]
row=next(l for l in sct('monster').splitlines() if l.startswith('1\t'));assert row.split('\t')[2]=='1'
a=parse_ina_bytes(read('data/sprite/mh001.ina'));ac=next(x for x in a['actions'] if x['id']==2)
e['target1']={'row':row,'header':{k:v for k,v in a.items() if k!='actions'},'action2':ac,'step_count':len(ac['steps']),'sound_events':[{'step':i,'events':s['events']} for i,s in enumerate(ac['steps']) if s['events']!=[-1]*5],'resolved':[[list(resolve(a,ac,s,0,d)) for s in ac['steps']] for d in range(8)]}
windows=[('99 owner result gate and call',0x404099,0x4041f8),('result gate',0x401470,0x401540),('owner level script lookup',0x41aab7,0x41aafa),('owner target direction dispatch',0x41abd0,0x41ac9a),('owner9 lv1 extra185',0x41adb7,0x41ade5),('creation result14 caster3',0x41aee7,0x41af1f),('skill jump tables',0x41affc,0x41b044),('active trigger gate',0x437990,0x4379ab),('effect sound attach',0x437a35,0x437b0d),('target list insertion',0x417af0,0x417b40),('posture',0x436531,0x436589),('target after body',0x4175b0,0x4175f2),('target timer cleanup',0x4177a0,0x417821),('finite timer',0x436180,0x4361e0),('completion successor',0x435ee0,0x435fa9),('45 monster flags only',0x40d4f3,0x40d54f),('target action timer',0x416b90,0x416c81)]
for name,start,end in windows:
 b=p.read(start,end-start)
 excerpt=[]
 for l in lines:
  try:addr=int(l[:8],16)
  except ValueError:continue
  if start<=addr<end:excerpt.append(l)
 e['windows'].append({'label':name,'va':hex(start),'end_exclusive':hex(end),'sha256':sha(b),'hex':b.hex(),'disassembly':excerpt})
e['reused_t904_evidence_sha256']=sha((REPO/'docs/evidence/t904-pet20-presentation/source.json').read_bytes())
e['actual07_review_sha256']=sha((REPO/'docs/evidence/t937-weaken-actual07/root-review.json').read_bytes())
out=Path('/tmp/t955/source.json');out.write_text(json.dumps(e,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'passed','source_sha256':e['source_sha256'],'source_json_sha256':sha(out.read_bytes()),'effects':{n:{'steps':len(v['steps']),'frames':len(v['frames']),'pixels':v['pixel_count']} for n,v in e['effects'].items()},'target1':{'steps':e['target1']['step_count'],'events':e['target1']['sound_events']},'sounds':e['sounds']},ensure_ascii=False))
