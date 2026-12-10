"""T1323: fixed881 original static table/window review; no SQL/network or credentials."""
from pathlib import Path
import sys,json,re,struct,hashlib
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1323';sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES,digest,SCT,crypt,TABLE,virtual_read
from research_ordinary_consumables import matching_rows,SCT_HASH
from research_option_upgrade import member
prior_path=ROOT/'docs/evidence/t1307-next-mechanism/evidence.json';prior_bytes=prior_path.read_bytes()
assert digest(prior_bytes)=='61ae180adbb1ca3a8ba3f3d6dbc0336debc237992cdd659a4d0fd9539b1f83b5';prior=json.loads(prior_bytes)
fs=RawExt(ROOT_IMAGE)
try:
 tables={k:fs.static_table(k) for k in TABLE_HASHES}
 sales=member(fs,'s_npc_sale.MYD')
finally:fs.f.close()
assert {k:digest(v) for k,v in tables.items()}==TABLE_HASHES
assert digest(sales)==prior['tables']['s_npc_sale.MYD']
fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);fields=[v.decode() for v in fields[fields.index(b'idx'):][:50]]
found=matching_rows(tables['s_item.MYD'],881,50)
found=[r for r in found if all(re.fullmatch(r'-?[0-9]+',v) for i,v in enumerate(r[1]) if i!=1)]
assert len(found)==1
at,values,raw=found[0];item=dict(offset=at,fields=dict(zip(fields,values)),numeric_fields={k:int(v) for k,v in zip(fields,values) if k!='name'},row_hex=raw)
assert len(item['numeric_fields'])==49
effects=matching_rows(tables['s_ItemEffectiveData.MYD'],881,6);assert len(effects)==1
effects=[dict(offset=o,values=v,row_hex=h) for o,v,h in effects]
sct=SCT.read_bytes();assert digest(sct)==SCT_HASH
rows=[r.split('\t') for r in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()];client=[r for r in rows if r and r[0]=='881'];assert len(client)==1
sale_rows=[]
assert len(sales)%10==0
for off in range(0,len(sales),10):
 marker,npc,kind,resource,ratio=struct.unpack_from('<BHBIH',sales,off)
 if marker==255 and resource==881:sale_rows.append(dict(offset=off,npc=npc,kind=kind,item=resource,buy_ratio=ratio,raw_hex=sales[off:off+10].hex()))
# Reuse exact pinned windows; no disassembly or surrounding-branch scan.
blobs={}
for key in ('client','server'):
 src=prior['sources'][key];blobs[key]=Path(src['path']).read_bytes();assert digest(blobs[key])==src['sha256']
windows=[]
for w in prior['original_windows_reverified']:
 data=virtual_read(blobs[w['source']],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16));assert digest(data)==w['bytes_sha256']
 windows.append(w)
generation=prior['ordinary_generation'];assert digest(Path(generation['path']).read_bytes())==generation['sha256']
for w in generation['windows_reverified']:
 data=virtual_read(blobs['server'],int(w['start'],16),int(w['end_exclusive'],16)-int(w['start'],16));assert digest(data)==w['bytes_sha256']
assert digest(Path(prior['inherited_windows_source']['path']).read_bytes())==prior['inherited_windows_source']['sha256']
target_source=json.loads(Path(prior['inherited_windows_source']['path']).read_text())
targets=[]
for target in (201,5910):
 matches=matching_rows(tables['s_item.MYD'],target,50)
 matches=[r for r in matches if all(re.fullmatch(r'-?[0-9]+',v) for i,v in enumerate(r[1]) if i!=1)]
 assert len(matches)==1
 off,vals,hexrow=matches[0];record=dict(item=target,offset=off,fields=dict(zip(fields,vals)),raw_hex=hexrow)
 old=next(r for r in target_source['item_rows'] if r['item']==target)
 assert record['fields']==old['fields'] and record['offset']==old['offset']
 targets.append(record)

rpath=Path(prior['historical_catalog']['path']);rb=rpath.read_bytes();assert digest(rb)==prior['historical_catalog']['sha256'];r=json.loads(rb);hits=[]
for i,step in enumerate(r['steps']):
 c=step.get('state',{}).get('shop_session',{}).get('catalog')
 if c:
  for row in c.get('items',[]):
   if row['resource']==881:hits.append(dict(step_index=i,step=step['step'],catalog={k:v for k,v in c.items() if k!='items'},item=row))
sys.path.insert(0,str(ROOT/'gateway'))
from enchant_profiles import enchant_capabilities,enchant_capability
from shop_purchase_profile import ordinary_purchase_profile
try:cap=enchant_capability(881)
except ValueError:cap=None
result=dict(task='T1323',kind='original_static_and_historical_catalog_only_not_current',candidate_item=881,original_targets=targets,source_image=str(ROOT_IMAGE),original_table_path='/var/lib/mysql/S_Data/',tables={**TABLE_HASHES,'s_npc_sale.MYD':digest(sales)},sources={k:prior['sources'][k] for k in ('client','server')},item_row=item,effect_rows=effects,client_catalog=dict(path=str(SCT),sha256=SCT_HASH,row=client[0]),sale_rows=sale_rows,historical_catalog=dict(path=str(rpath),sha256=digest(rb),entries=hits),inherited_evidence=dict(path=str(prior_path),sha256=digest(prior_bytes)),inherited_windows_source=prior['inherited_windows_source'],original_windows_reverified=windows,ordinary_generation=generation,comparison_to880={k:[prior['item_row']['fields'][k],v] for k,v in item['fields'].items() if prior['item_row']['fields'][k]!=v},current_product=dict(capabilities=enchant_capabilities(),item881_capability=cap,ordinary881_purchase=ordinary_purchase_profile(881)),current_deployment_881_verified=False,current_fresh_catalog_verified=False,no_live_action=True)
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('item_row','effect_rows','client_catalog','sale_rows','historical_catalog','comparison_to880')},ensure_ascii=False,indent=2))
print('windows',len(windows),len(generation['windows_reverified']))
