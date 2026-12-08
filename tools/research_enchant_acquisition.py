"""Bounded static875/5910/201/101 shop sources; not live stock or purchase approval."""
import hashlib,json,struct
from research_hp_item import RawExt,ROOT_IMAGE
from research_basic_shop import static_member,lp_fields
from research_ordinary_consumables import matching_rows
import re

PINNED={'s_npc_sale.MYD':'21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc','s_npc.MYD':'8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed','s_item.MYD':'73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348','s_item.frm':'33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b'}

def investigate():
 fs=RawExt(ROOT_IMAGE)
 try:tables={name:static_member(fs,name)for name in ('s_npc_sale.MYD','s_npc.MYD','s_item.MYD','s_item.frm')}
 finally:fs.f.close()
 assert all(hashlib.sha256(b).hexdigest()==PINNED[n]for n,b in tables.items()),'Original static source changed'
 data=tables['s_npc_sale.MYD'];assert len(data)%10==0
 rows=[]
 for offset in range(0,len(data),10):
  marker,npc,kind,item,ratio=struct.unpack_from('<BHBIH',data,offset)
  if marker==255 and item in (875,5910,201,101):rows.append(dict(offset=offset,npc=npc,kind=kind,item=item,buy_ratio=ratio,hex=data[offset:offset+10].hex()))
 npcs={}
 for npc in sorted({r['npc']for r in rows}):
  values=[r for r in matching_rows(tables['s_npc.MYD'],npc,10) if all(v.isdecimal() for v in r[1][2:])]
  assert len(values)==1,'NPC row not unique'
  npcs[str(npc)]=[dict(offset=at,values=lp_fields(bytes.fromhex(raw),10),hex=raw)for at,value,raw in values]
 fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);start=fields.index(b'idx');fields=[f.decode()for f in fields[start:start+50]]
 targets=[]
 for item in (101,201,5910,875):
  candidates=[r for r in matching_rows(tables['s_item.MYD'],item,50)if all(v.isdecimal()for i,v in enumerate(r[1])if i!=1)]
  assert len(candidates)==1
  at,values,raw=candidates[0];targets.append(dict(offset=at,fields=dict(zip(fields,values)),hex=raw))
 return dict(item_rows=targets,source_sha256={n:hashlib.sha256(b).hexdigest()for n,b in tables.items()},sale_rows=rows,npc_rows=npcs,limits=['Static original shop placement only; root must verify current deployment and fresh9C before purchase.','Only875/5910/201/101; no SQL, accounts, game operations or generated resources.'])
if __name__=='__main__':print(json.dumps(investigate(),ensure_ascii=False,indent=2))
