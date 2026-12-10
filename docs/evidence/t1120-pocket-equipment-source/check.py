#!/usr/bin/env python3
"""T1120 bounded read-only native/source verification. No native execution/network/SQL."""
import sys, hashlib, json, re, struct
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'gateway')]
from research_inventory import virtual_read,HASHES,CLIENT,CLIENT_ASM
from research_hp_item import RawExt,ROOT_IMAGE,TABLE_HASHES,SCT,crypt,TABLE
from research_ordinary_consumables import matching_rows
h=lambda b:hashlib.sha256(b).hexdigest()
paths={'client':CLIENT,'client_asm':CLIENT_ASM,'server':ROOT/'var/research-sources/ZoneServer','server_asm':ROOT/'var/research-sources/ZoneServer.asm'}
blobs={k:p.read_bytes() for k,p in paths.items()}
for k,v in HASHES.items():assert h(blobs[k])==v,k
windows={'client':[(0x4815c3,0x4816cf),(0x4816fd,0x48178d),(0x402b80,0x402df8)],'server':[(0x80886e0,0x808870e),(0x80dc3a0,0x80dc55b),(0x80a73d0,0x80a75cc),(0x8094570,0x809470b),(0x8091be0,0x8091bf8),(0x8092c90,0x8092d87),(0x80ab0d0,0x80ab3bb),(0x8093e90,0x8093f9b),(0x80aae30,0x80ab0ce),(0x8093d10,0x8093dda)]}
anchors=[]
for k,ranges in windows.items():
 lines=blobs[k+'_asm'].decode().splitlines()
 for lo,hi in ranges:
  asm=[x for x in lines if (m:=re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',x)) and lo<=int(m[1],16)<hi]
  assert asm
  raw=virtual_read(blobs[k],lo,hi-lo)
  anchors.append({'source':k,'start':hex(lo),'end_exclusive':hex(hi),'sha256':h(raw),'bytes_hex':raw.hex(),'assembly':asm})
server_dispatch={hex(o):hex(struct.unpack('<I',virtual_read(blobs['server'],0x812cdd8+(o-0x3f)*4,4))[0]) for o in (0x4d,0x4f)}
assert server_dispatch=={'0x4d':'0x80886e0','0x4f':'0x80886f7'}
client_dispatch={hex(o):hex(struct.unpack('<I',virtual_read(blobs['client'],0x414e3c+4*virtual_read(blobs['client'],0x415024+o,1)[0],4))[0]) for o in (0x4b,0x4c,0x4e)}
assert client_dispatch=={'0x4b':'0x4148b2','0x4c':'0x4148d0','0x4e':'0x4148c1'}
f=RawExt(ROOT_IMAGE)
try: tables={n:f.static_table(n) for n in ('s_item.frm','s_item.MYD')}
finally:f.f.close()
for n,b in tables.items(): assert h(b)==TABLE_HASHES[n]
fields=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',tables['s_item.frm']);i=fields.index(b'idx');fields=[x.decode() for x in fields[i:i+50]]
rows=matching_rows(tables['s_item.MYD'],3709,50);assert len(rows)==1
at,values,raw=rows[0];record=dict(zip(fields,values));assert at==203298
assert {k:record[k] for k in ('type','require_level','require_type','equip_part0')}=={'type':'7','require_level':'0','require_type':'0','equip_part0':'1'}
sct=SCT.read_bytes();assert h(sct)=='57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323'
cat=[r.split('\t') for r in crypt(sct,123,TABLE[500]).decode('gb18030').splitlines() if r.split('\t')[0]=='3709'];assert len(cat)==1
files=['docs/FEATURES.md','docs/CONTRACTS.md','docs/research/skill-basics.md','docs/tasks/T273-pet-equipment-count.md','gateway/pet_view.py','gateway/pet_control.py','gateway/pet_lifecycle.py','gateway/owner_pet_session.py','gateway/standalone.py','gateway/equipment_session.py','var/t1068-route02/report.json','var/t1103-actual01/report.json']
source_hashes={str(paths[k]):h(b) for k,b in blobs.items()};source_hashes.update({str(ROOT/p):h((ROOT/p).read_bytes()) for p in files});source_hashes[str(SCT)]=h(sct)
result={'kind':'static_readiness_only_no_live','source_hashes':source_hashes,'server_dispatch':server_dispatch,'client_dispatch':client_dispatch,'windows':anchors,'item3709':{'kind':'old_static_mirror_not_current_config','offset':at,'row_sha256':h(bytes.fromhex(raw)),'fields':record,'client_row':cat[0],'table_hashes':{n:h(b) for n,b in tables.items()}},'synthetic_not_sent':{'equip_body_hex':'4f050017','equip_result_hex':(bytes([0x4e,5,0])+struct.pack('<HI',3709,36000)).hex(),'failure_hex':'4b0102','not_implemented_unequip_hex':'4d0500'}}
(OUT/'source-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'result':'PASS','bounded_windows':len(anchors),'sources':len(source_hashes),'server_dispatch':server_dispatch,'client_dispatch':client_dispatch,'static_item3709':record,'evidence_sha256':h((OUT/'source-evidence.json').read_bytes())},ensure_ascii=False,indent=2))
