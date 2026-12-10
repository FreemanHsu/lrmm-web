"""Exact acquisition exclusion and consumption window; original sources only."""
import sys,json,struct,hashlib,re
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from research_option_upgrade import member,PINS
from research_hp_item import RawExt,ROOT_IMAGE
from research_inventory import virtual_read,HASHES
h=lambda b:hashlib.sha256(b).hexdigest()
fs=RawExt(ROOT_IMAGE)
try:b=member(fs,'s_npc_sale.MYD')
finally:fs.f.close()
assert len(b)%10==0
sales=[]
for at in range(0,len(b),10):
 marker,npc,kind,item,ratio=struct.unpack_from('<BHBIH',b,at)
 if marker==255 and item in (8114,3315):sales.append(dict(offset=at,npc=npc,kind=kind,item=item,ratio=ratio))
server=(ROOT/'var/research-sources/ZoneServer').read_bytes();asm=(ROOT/'var/research-sources/ZoneServer.asm').read_bytes()
assert h(server)==HASHES['server'] and h(asm)==HASHES['server_asm']
lo,hi=0x80a7240,0x80a7331;raw=virtual_read(server,lo,hi-lo)
lines=[l for l in asm.decode().splitlines() if (m:=re.match(r'^\s*([a-f0-9]+):',l)) and lo<=int(m[1],16)<hi]
result=dict(kind='static_only_no_current_shop_claim',sale_sha256=h(b),sale_table_bytes=len(b),selected_items=[8114,3315],matching_sales=sales,script_source=dict(path='/private/tmp/lrmm-pets.a88Xku/script',lua_files=0,conclusion='prior_extraction_empty_not_evidence_of_absent_rewards'),remove_window=dict(start=hex(lo),end=hex(hi),hex=raw.hex(),sha256=h(raw),assembly='\n'.join(lines)))
(OUT/'supplement.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='pass',selected_sale_matches=len(sales),script_rewards='not_investigated_missing_extracted_sources',consumption_window_sha256=h(raw))))
inputs=['docs/FEATURES.md','docs/CONTRACTS.md','docs/tasks/T646-pet-synthesis-contract.md','docs/evidence/t646-pet-synthesis-contract.json','tools/research_starter_grant.py','docs/evidence/t228-starter-manifest-01.json','docs/evidence/t229-starter-derived-manifest-01.json']+[str(p.relative_to(ROOT)) for p in (ROOT/'gateway').glob('pet_synthesis*.py')]+['web/pet-synthesis-ui.js']
(OUT/'input-sha256.json').write_text(json.dumps({f:h((ROOT/f).read_bytes()) for f in inputs},indent=2)+'\n')
