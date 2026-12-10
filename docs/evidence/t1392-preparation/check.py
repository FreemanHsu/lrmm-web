"""T1392 repository/archive/cache-only check. No client sources/config/SQL/network."""
from pathlib import Path
import gzip,hashlib,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'gateway'))
from shop import shop_catalog
from dye_profiles import ordinary_dye
from shop_purchase_profile import ordinary_purchase_profile
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original_path=ROOT/'docs/evidence/t783-dye-item-source.json';original=json.loads(original_path.read_text())
row,=[r for r in original['rows'] if r['item']==808]
fields=[c['name'] for c in json.loads((ROOT/'docs/evidence/t1367-preparation/schema.json').read_text())['columns']]
values=[int(row['item_row'][k]) for k in fields[:22]]
assert values==[808,2,200]+[0]*19
assert row['effect_row'][0]=='808' and list(map(int,row['effect_row'][2:5]))==[5,200,22176]
expected=[values+[1,1,5,200,22176]]
query=(ROOT/'docs/evidence/t1367-preparation/query.sql').read_text().strip()
assert query.count('807')==3
query=query.replace('807','808')
assert query.endswith('LIMIT 2;') and query.count('808')==3
(OUT/'query.sql').write_text(query+'\n')
(OUT/'expected.json').write_text(json.dumps(dict(scope='proposed_not_queried',fields=fields,rows=expected),indent=2)+'\n')
report_path=ROOT/'docs/evidence/t1377-actual01/report.json.gz';report=json.loads(gzip.decompress(report_path.read_bytes()));assert report['status']=='failed'
s,=[x['state'] for x in report['steps'] if x['step']=='dye807_before_buy']
raw_path=ROOT/'docs/evidence/t1377-actual01/packets.ndjson';raw=[json.loads(v) for v in raw_path.read_text().splitlines()]
found=[(i+1,r) for i,r in enumerate(raw) if r.get('data','').startswith('9c')]
assert len(found)==1
line,rx=found[0];catalog=shop_catalog(bytes.fromhex(rx['data']));actual=s['shop_session']['catalog']
assert rx['epoch']==s['epoch']==853 and rx['received_ms']<=s['bridge_ms'] and s['packet_counts']['zone:receive:156']==1
assert all(actual[k]==catalog[k] for k in catalog) and actual['resource']==66
sales=[q for q in catalog['items'] if q['resource']==808]
assert sales==[dict(slot=2,kind=2,resource=808,base_price=100),dict(slot=15,kind=2,resource=808,base_price=100)]
assert catalog['npc']==2 and catalog['mode']==0 and catalog['tax_ratio']==100 and len(catalog['items'])==21
manifest_path=ROOT/'assets-manifest.json';manifest=json.loads(manifest_path.read_text())['files']
index_path=ROOT/'web/avatar-assets.js';js=index_path.read_text();assert js.startswith('window.LRMM_AVATARS=')
index=json.loads(js[len('window.LRMM_AVATARS='):].strip().removesuffix(';'))
caches={}
for color in (23017,22176):
 key=f'0:0:0:{color}';pack=index[key]
 assert pack['supported'] is True and pack['render_profile']=='hair-layer4-v2' and pack['color']==color and pack['character_type']==0
 assert pack['equipment']['weapon']['item']==pack['equipment']['armor']['item']==0
 folder=Path(pack['atlas']).parent;entries={}
 for filename in ('avatar.json','atlas.png','contact-sheet.png'):
  rel=str(folder/filename);p=ROOT/'web'/rel;b=p.read_bytes();wanted=manifest[rel]
  assert len(b)==wanted['bytes'] and sha(p)==wanted['sha256']
  entries[rel]=dict(bytes=len(b),sha256=sha(p))
  if filename.endswith('.png'):assert b.startswith(b'\x89PNG\r\n\x1a\n');entries[rel]['png_size']=list(struct.unpack('>II',b[16:24]))
 meta=json.loads((ROOT/'web'/folder/'avatar.json').read_text())
 assert all(meta[k]==v for k,v in pack.items() if k!='clips')
 projected=[dict(action=c['action'],direction=c['direction'],duration_ms=c['duration_ms'],steps=[dict(tile=s['tile'],ms=s['ms']) for s in c['steps']]) for c in meta['clips']]
 assert projected==pack['clips']
 caches[key]=dict(profile=pack['render_profile'],clip_count=len(pack['clips']),files=entries)
record=dict(slot=13,item=808,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert ordinary_dye(record,13)['color']==22176 and ordinary_purchase_profile(808) is None
r=dict(status='finite808_prerequisites_checked_no_query_or_game',original=dict(evidence=str(original_path.relative_to(ROOT)),sha256=sha(original_path),item_offset=row['item_offset'],effect_offset=row['effect_offset'],full_item_fields=row['item_row'],effect_row=row['effect_row'],item_hex_sha256=hashlib.sha256(bytes.fromhex(row['item_hex'])).hexdigest(),effect_hex_sha256=hashlib.sha256(bytes.fromhex(row['effect_hex'])).hexdigest(),source_sha256=original['source_sha256']),historical_catalog=dict(report_sha256=sha(report_path),raw_sha256=sha(raw_path),line=line,epoch=rx['epoch'],received_ms=rx['received_ms'],raw_body_sha256=hashlib.sha256(bytes.fromhex(rx['data'])).hexdigest(),npc_entity=catalog['npc'],resource=66,mode=0,tax_ratio=100,item_count=len(catalog['items']),rows808=sales,future_fresh_verified=False),cache=caches,index_sha256=sha(index_path),manifest_sha256=sha(manifest_path),current_full22_808_verified_here=False,ordinary_purchase808_enabled=False,dye808_existing=True,proposed_query_sha256=hashlib.sha256(query.encode()).hexdigest())
(OUT/'checks.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:r[k] for k in ('status','historical_catalog','cache','proposed_query_sha256')},ensure_ascii=False,indent=2))
