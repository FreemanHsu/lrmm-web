"""T1157 finite original876 row/window audit; no network or database access."""
import sys,json,re,struct,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
MAIN=Path('/Users/jun/Repos/lrmm-web')
sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES,digest,SCT,crypt,TABLE,CLIENT,CLIENT_ASM,HASHES,virtual_read
from research_ordinary_consumables import matching_rows,SCT_HASH
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':MAIN/'var/research-sources/ZoneServer','server_asm':MAIN/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()}
assert {k:digest(v) for k,v in blobs.items()}==HASHES
ext=RawExt(ROOT_IMAGE)
try:tables={k:ext.static_table(k) for k in TABLE_HASHES}
finally:ext.f.close()
assert {k:digest(v) for k,v in tables.items()}==TABLE_HASHES
sct=SCT.read_bytes();assert digest(sct)==SCT_HASH
catalog=[r.split('\t') for r in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines()]
fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);n=fields.index(b'idx');fields=[k.decode() for k in fields[n:n+50]]
rows=[]
for item in (876,201,5910,170,875):
 found=matching_rows(tables['s_item.MYD'],item,50);client=[r for r in catalog if r and r[0]==str(item)]
 # Byte matches may land inside another row; require all 49 numeric schema fields.
 found=[r for r in found if all(re.fullmatch(r'-?[0-9]+',v) for i,v in enumerate(r[1]) if i!=1)]
 assert len(found)==len(client)==1
 at,values,raw=found[0];rows.append(dict(item=item,offset=at,fields=dict(zip(fields,values)),row_hex=raw,client_sct=client[0]))
effects=matching_rows(tables['s_ItemEffectiveData.MYD'],876,6);assert len(effects)==1
prior=json.loads((ROOT/'docs/evidence/t790-equipment-upgrade-source.json').read_text())
windows=[]
for w in prior['windows']:
 source=w['source'];lo=int(w['start'],16);hi=int(w['end_exclusive'],16);data=virtual_read(blobs[source],lo,hi-lo)
 assert digest(data)==w['bytes_sha256']
 windows.append(dict(w,bytes_hex=data.hex()))
evidence=dict(task='T1157',kind='original_static_only_not_current_deployment',sources={k:dict(path=str(paths[k]),sha256=digest(v)) for k,v in blobs.items()},tables=TABLE_HASHES,client_catalog_sha256=SCT_HASH,item_rows=rows,effect876=dict(offset=effects[0][0],row=effects[0][1],row_hex=effects[0][2]),reused_t790_windows=windows,prior_evidence_sha256=digest((ROOT/'docs/evidence/t790-equipment-upgrade-source.json').read_bytes()))
print(json.dumps(evidence,ensure_ascii=False,indent=2))
