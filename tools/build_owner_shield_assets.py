"""Pinned owner7/lv1 original pack; no shared decoder cap change."""
from pathlib import Path
import argparse,hashlib,io,json,struct,wave,sys,os,tempfile
from ina import parse_ina_bytes,duration_ms
from fireball_effect import decode_marked_an
ROOT=Path(__file__).resolve().parents[1]
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'gateway'))
from protocol import crypt,TABLE
PROFILE='owner7lv1-spl160-ef180-single-v1'
PINS={'MixMaster.exe': '666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a', 'data/sprite/ef180.ina': '3d223f8a773e8728410244ce7adaa97ffe8e00161819e24b8fb888cb183fb4ed', 'data/sprite/ef180.an': 'be11fafca47c8c51ef1178f96934fc791c7aa916c66cf371b2d9e2ea6715ad38', 'data/effect/0096.wav': '14a9338fde3a586fc30687ccbb6e6063ef1899c56d3d253139ee8475d5bdb10a', 'data/sprite/hg000.ina': '74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a', 'data/script/skillinfo.sct': 'ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899', 'data/script/spl160.sct': '3c73c573382dde1a740a18d65137a1f363da0edc75907c957674f6aa6018c55c', 'data/script/Sound.sct': '8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872'}
EVIDENCE='21c1f8348d884cb20a51db0a803c908f2815057d78bc5603893bac7686dfaae5'
def require(x,m):
 if not x:raise ValueError(m)
def build_pack(client_root):
 sources={}
 for name,pin in PINS.items():
  b=(Path(client_root)/name).read_bytes();require(hashlib.sha256(b).hexdigest()==pin,'Source SHA differs: '+name);sources[name]=b
 def text(n):return crypt(sources['data/script/'+n+'.sct'],123,TABLE[500]).decode('gb18030')
 require([s.split('\t')[2:8]for s in text('skillinfo').splitlines()if s.startswith('7\t')]==[['5','160','161','162','163','164']],'Skill7 levels')
 slots=list(map(list,zip(*[list(map(int,s.split()))for s in text('spl160').splitlines()[1:13]])))
 require(slots==[[1,1,2,0,1,0,2,0,1,0,96,180]]+[[0]*12 for _ in range(5)],'Single original slot')
 ina=parse_ina_bytes(sources['data/sprite/ef180.ina']);action=ina['actions'][0]
 require(ina['directions']==1 and ina['names'][0]=='ef180'and ina['enabled']==[1]+[0]*7 and len(ina['actions'])==1 and action['id']==0 and len(action['steps'])==30,'Complete INA')
 for i,s in enumerate(action['steps']):
  require(s['events']==[-1]*5,'No INA event')
  require(all(l['order']==[j]and l['rotation']==0 and l['raw_aux']==[0]*3 and l['flags']==(32 if j==0 else 0)and l['frame']==(i if j==0 else -1)for j,l in enumerate(s['layers'])),'Exact single layer')
 raw=sources['data/sprite/ef180.an'];require(struct.unpack_from('<I',raw)[0]==30,'Exact AN count');pos=4;frames=[]
 for i in range(30):
  require(pos+14<=len(raw)and struct.unpack_from('<H',raw,pos)[0]==0x7531,'Frame header')
  end=pos+14+struct.unpack_from('<I',raw,pos+10)[0];require(pos+16<=end<=len(raw),'Frame boundary')
  f=decode_marked_an(struct.pack('<I',1)+raw[pos:end],max_frames=1,max_pixels=159674)['frames'][0]
  frames.append({k:f[k]for k in ('x','y','width','height','pixels')});pos=end
 require(pos==len(raw)and sum(len(f['pixels'])for f in frames)==159674,'Exact EOF/pixels')
 actor=parse_ina_bytes(sources['data/sprite/hg000.ina']);steps=next(a['steps']for a in actor['actions']if a['id']==3)
 require(len(steps)==20 and all(s['events']==[-1]*5 for s in steps),'Original type0 action3')
 wav=sources['data/effect/0096.wav']
 with wave.open(io.BytesIO(wav))as w:require((w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes(),w.getcomptype())==(2,2,22050,27917,'NONE'),'Original96 PCM')
 pack=dict(schema_version=1,profile=PROFILE,tick_ms=25,evidence_sha256=EVIDENCE,source_sha256=dict(PINS),creation_count=1,
  caster=dict(type=0,action=3,direction=0,step_ms=[duration_ms('player',i)for i in range(20)]),
  effect=dict(resource='ef180',an_resource='ef180',script='spl160',format='marked_rgb565',active=1,trigger=1,attach=2,**{'pass':1},action=0,direction=0,posture=1,motion=0,ticks_per_step=2,completion_step=29,creation_sound=96,offset=[0,0],steps=[dict(frame=i,flags=32,visible=True)for i in range(30)],frames=frames),
  sound=dict(id=96,file='0096.wav',sha256=PINS['data/effect/0096.wav'],sample_rate=22050,channels=2,sample_width=2,sample_frames=27917))
 return pack,wav
def javascript(pack):
 return '(function(root){const p='+json.dumps(pack,separators=(',',':'))+';root.OWNER_SHIELD_ASSETS=p;if(typeof module==="object"&&module.exports)module.exports=p;})(typeof window==="object"?window:globalThis);\n'
def build(client_root,output):
 source=Path(client_root).resolve();requested=Path(output);require(not requested.is_symlink(),'Output must not be a symlink');out=requested.resolve()
 require(out==ROOT/'web/owner-shield' or out.is_relative_to(ROOT/'var/t1452'),'Output must be web/owner-shield or isolated var/t1452')
 require(out==ROOT/'web/owner-shield' or not out.exists(),'Fresh isolated output only')
 require(not out.is_relative_to(source)and not source.is_relative_to(out),'No source overlap')
 for name in ('owner-shield-assets.js','0096.wav'):
  p=out/name;require(not p.is_symlink()and(not p.exists()or p.is_file()),'Unsafe output file')
 pack,wav=build_pack(source);out.mkdir(parents=True,exist_ok=True);staged=[]
 try:
  for name,data in (('0096.wav',wav),('owner-shield-assets.js',javascript(pack).encode())):
   fd,temporary=tempfile.mkstemp(prefix='.'+name+'.',dir=out);os.close(fd);p=Path(temporary);staged.append((p,out/name));p.write_bytes(data)
  for p,destination in staged:os.replace(p,destination)
 finally:
  for p,_ in staged:p.unlink(missing_ok=True)
 return pack
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--client-root',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();build(a.client_root,a.output_dir)
