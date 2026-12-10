"""Bounded synthesis-material source extraction, no live/config credentials IO."""
import hashlib,json,re,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_hp_item import RawExt,ROOT_IMAGE,SCT,TABLE_HASHES,crypt,TABLE
from research_inventory import CLIENT,CLIENT_ASM,SERVER,SERVER_ASM,HASHES,virtual_read
from research_ordinary_consumables import matching_rows,SCT_HASH
h=lambda b:hashlib.sha256(b).hexdigest()
paths=dict(client=CLIENT,client_asm=CLIENT_ASM,server=ROOT/'var/research-sources/ZoneServer',server_asm=ROOT/'var/research-sources/ZoneServer.asm')
b={k:p.read_bytes() for k,p in paths.items()}
assert all(h(b[k])==v for k,v in HASHES.items())
prior=ROOT/'docs/evidence/t646-pet-synthesis-contract.json'; archive=json.loads(prior.read_text());windows=[]
for i in (3,4,9,10,11,12,13,14,15,16):
 w=archive['windows'][i];raw=virtual_read(b[w['source']],int(w['start'],16),int(w['end'],16)-int(w['start'],16));assert raw.hex()==w['hex'] and h(raw)==w['sha256'];windows.append(dict(t646_index=i,**w))
for label,lo,hi in [('client_material_assignment',0x49f4d0,0x49f523),('client_material_requirements',0x49f5e0,0x49f66f),('client_material_drop',0x4a0830,0x4a09c8),('client_C2_revalidate',0x404280,0x40439e)]:
 lines=[l for l in b['client_asm'].decode().splitlines() if (m:=re.match(r'^([0-9a-f]{8}) ',l)) and lo<=int(m[1],16)<hi]
 raw=virtual_read(b['client'],lo,hi-lo);windows.append(dict(source='client',label=label,start=hex(lo),end=hex(hi),hex=raw.hex(),sha256=h(raw),assembly='\n'.join(lines)))
jumps=[]
for addr in (0x812e100,0x812e124):
 raw=virtual_read(b['server'],addr,36);jumps.append(dict(address=hex(addr),hex=raw.hex(),sha256=h(raw),targets=[hex(v) for v in struct.unpack('<9I',raw)]))
fs=RawExt(ROOT_IMAGE)
try: tables={name:fs.static_table(name) for name in TABLE_HASHES}
finally:fs.f.close()
assert all(h(tables[k])==v for k,v in TABLE_HASHES.items())
fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);fields=[x.decode() for x in fields[fields.index(b'idx'):][:50]]
items=[]
for item in (8114,3315):
 rows=matching_rows(tables['s_item.MYD'],item,50);effects=matching_rows(tables['s_ItemEffectiveData.MYD'],item,6)
 assert len(rows)==1 and effects
 at,row,raw=rows[0];items.append(dict(item=item,offset=at,fields=dict(zip(fields,row)),hex=raw,effects=[dict(offset=at,values=row,hex=raw) for at,row,raw in effects]))
sct=SCT.read_bytes();assert h(sct)==SCT_HASH
client_rows=[r for l in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines() if (r:=l.split('\t')) and r[0] in ('8114','3315')]
result=dict(task='T1155',kind='original_static_not_deployment_or_live',sources={str(paths[k]):h(v) for k,v in b.items()},prior_evidence_sha256=h(prior.read_bytes()),windows=windows,dispatch=jumps,static_table_sha256=TABLE_HASHES,client_catalog_sha256=h(sct),item_rows=items,client_rows=client_rows)
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':'pass','windows':len(windows),'jump_tables':len(jumps),'static_candidate_rows':items},ensure_ascii=False,indent=2))
