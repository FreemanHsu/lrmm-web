"""Offline exact8114 and seven already-owned candidate table rows; no gameplay."""
import json,re,sys,hashlib,struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1209';sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES
from research_ordinary_consumables import matching_rows
fs=RawExt(ROOT_IMAGE)
try:tabs={n:fs.static_table(n)for n in TABLE_HASHES}
finally:fs.f.close()
assert all(hashlib.sha256(tabs[k]).hexdigest()==v for k,v in TABLE_HASHES.items())
f=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tabs['s_item.frm']);fields=[x.decode()for x in f[f.index(b'idx'):][:50]]
rows=[]
for item in (8114,4515,3746,1027,1018,1332,107,6162):
 found=matching_rows(tabs['s_item.MYD'],item,50);assert len(found)==1
 at,row,raw=found[0];effects=matching_rows(tabs['s_ItemEffectiveData.MYD'],item,6)
 rows.append(dict(item=item,offset=at,fields=dict(zip(fields,row)),effects=[dict(offset=o,values=v,hex=h)for o,v,h in effects],hex=raw))
(OUT/'candidate-rows.json').write_text(json.dumps(dict(table_sha256=TABLE_HASHES,rows=rows),ensure_ascii=False,indent=2)+'\n')
for r in rows:print(r['item'],r['fields']['name'],{k:v for k,v in r['fields'].items()if v!='0'and k!='name'},'effects', [e['values'][2:5]for e in r['effects']])
