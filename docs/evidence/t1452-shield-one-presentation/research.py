"""Bounded skill7lv1 original-source check. Reads only named nonsecret resources."""
from pathlib import Path
import sys,json,hashlib,struct,io,wave
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')];sys.dont_write_bytecode=True
from research_inventory import virtual_read
from ina import parse_ina_bytes
from fireball_effect import decode_marked_an
from protocol import crypt,TABLE
r=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端');out=ROOT/'var/t1452';d={};h={}
def read(n):
 b=(r/n).read_bytes();h[n]=hashlib.sha256(b).hexdigest();return b
exe=read('MixMaster.exe');assert h['MixMaster.exe']=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a'
index=virtual_read(exe,0x41b02d,1);target=virtual_read(exe,0x41affc+index[0]*4,4)
d['dispatch']={'skill':7,'index_va':'0x41b02d','index_hex':index.hex(),'target_table_va':hex(0x41affc+index[0]*4),'target_hex':target.hex(),'target_va':hex(struct.unpack('<I',target)[0])}
ina=parse_ina_bytes(read('data/sprite/ef180.ina'));steps=ina['actions'][0]['steps'];d['ina']=ina
resource=ina['names'][0];raw_an=read('data/sprite/'+resource+'.an')
assert struct.unpack_from('<I',raw_an)[0]==30
frames=[];pos=4
for index in range(30):
 assert pos+14<=len(raw_an) and struct.unpack_from('<H',raw_an,pos)[0]==0x7531
 end=pos+14+struct.unpack_from('<I',raw_an,pos+10)[0];assert pos+16<=end<=len(raw_an)
 frame=decode_marked_an(struct.pack('<I',1)+raw_an[pos:end],max_frames=1,max_pixels=1000000)['frames'][0]
 frame.update(index=index,source_offset=pos,next_offset=end);frames.append(frame);pos=end
assert pos==len(raw_an)
an={'frames':frames}
d['an']={'frames':len(an['frames']),'pixels':sum(len(f['pixels'])for f in an['frames']),'frame_metadata':[{k:v for k,v in f.items()if k not in ('pixels','record_stream')}for f in an['frames']]}
with wave.open(io.BytesIO(read('data/effect/0096.wav')))as w:d['sound']={'channels':w.getnchannels(),'width':w.getsampwidth(),'rate':w.getframerate(),'frames':w.getnframes()}
actor=parse_ina_bytes(read('data/sprite/hg000.ina'));d['actor']={'action3':next(a for a in actor['actions']if a['id']==3),'step_ms':[50,25]*10}
for name in ('skillinfo','spl160','Sound'):
 b=read('data/script/'+name+'.sct');text=crypt(b,123,TABLE[500]).decode('gb18030');d[name]=text if name=='spl160'else [s for s in text.splitlines()if (s.startswith('7\t')if name=='skillinfo'else s.split('\t')[-1]=='96')]
legacy=json.loads((ROOT/'docs/evidence/t447-evasion-presentation.json').read_text());anchors=[]
for a in legacy['anchors']:
 b=bytes.fromhex(a['hex']);assert virtual_read(exe,int(a['va'],16),len(b))==b;assert hashlib.sha256(b).hexdigest()==a['sha256'];anchors.append(a)
d['reused_anchors']=anchors;d['source_sha256']=h
(out/'resource-evidence.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'dispatch':d['dispatch'],'effect':{'ina_name':resource,'directions':ina['directions'],'steps':len(steps),'frames':[s['layers'][0]['frame']for s in steps],'an_frames':d['an']['frames'],'pixels':d['an']['pixels']},'sound':d['sound'],'anchors_verified':len(anchors)},ensure_ascii=False))
