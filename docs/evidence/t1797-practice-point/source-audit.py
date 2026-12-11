"""Fixed offline197 spawn row and023 original region rectangles; read-only sources."""
from pathlib import Path
import hashlib
import json
import struct
import sys

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[3]; OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_quest_entry import RawExt,IMAGE,member,row,PINS
f=RawExt(IMAGE)
try: mob=row(member(f,'s_mob.MYD'),20048,61,56)
finally:f.f.close()
assert mob['end_exclusive']==20182 and mob['fields'][1]=='23' and mob['fields'][7]=='4' and mob['fields'][14]=='197'
p=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map/023.xmp');raw=p.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest()
data=json.loads((ROOT/'web/maps/023/world.json').read_text());metadata=data['region_metadata'];assert sha(raw)==metadata['source_sha256']['map/023.xmp']
at=metadata['tail']['offset'];tail=raw[at:];assert sha(tail)==metadata['tail']['sha256'] and tail[0]==14
regions=[]
for i in range(tail[0]):
 offset=at+1+10*i;label,xmin,xmax,ymin,ymax=struct.unpack_from('<5h',raw,offset)
 if label==4:regions.append(dict(offset=offset,label=label,xmin=xmin,xmax=xmax,ymin=ymin,ymax=ymax,hex=raw[offset:offset+10].hex()))
assert [{k:v for k,v in r.items() if k not in ['offset','hex']} for r in regions]==[r for r in metadata['ordered_regions'] if r['label']==4]
history=[]
for name in ['approach02','combat02b','loot02a','level02']:
 p=ROOT/'var/daily-loop'/name/'state.json';s=json.loads(p.read_text());w=s['world'];assert s['epoch']==1006 and s['map']=='023'
 history.append(dict(source=str(p.relative_to(ROOT)),sha256=sha(p.read_bytes()),epoch=s['epoch'],
  owner_motion=[dict(C=u['cell'],T=u['target']) for u in s['latest'] if u['slot']==0],
  monster197=[{k:e.get(k) for k in ['resource','cell','hp','status']} for e in w['entities'].values() if e.get('kind')==4 and e.get('resource')==197],
  ordinary357_5917=[{k:d.get(k) for k in ['kind','item','count','cell']} for d in w['drops'].values() if d.get('kind')==0 and d.get('item') in [357,5917]]))
result=dict(scope='original fixed spawn row and original XMP rectangles; historical observations only, never current target identities',
 original_image=str(IMAGE),mob_table_sha256=PINS['s_mob.MYD'],mob197=mob,map023=dict(path=str(p),sha256=sha(raw),region4=regions),
 candidates=[dict(name='south',anchor=[203,149],radius=2,bounds=[201,205,147,151]),dict(name='north',anchor=[208,92],radius=2,bounds=[206,210,90,94])],history=history)
result['map023']['path']='/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map/023.xmp'
(OUT/'source-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'region4':regions,'candidates':result['candidates']},ensure_ascii=False))
