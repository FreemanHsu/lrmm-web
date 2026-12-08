"""Offline T819 only: pinned original windows and synthetic 5910/1/1 receipts."""
import sys, json, re, struct, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tools'),str(ROOT/'tests/unit'),str(ROOT/'gateway')]
from research_hp_item import virtual_read
from test_equipment_intent import Flow, row, delta, equip, unequip
from equipment_profiles import profile, hero_mask
from equipment_session import EquipmentSession
sha=lambda b:hashlib.sha256(b).hexdigest()
server=(ROOT/'var/research-sources/ZoneServer').read_bytes()
asm=(ROOT/'var/research-sources/ZoneServer.asm').read_bytes()
assert sha(server)=='5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb'
assert sha(asm)=='dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea'
windows=[]
for title,lo,hi in [('getopt',0x8064aa0,0x8064b31),('stats_index',0x806ae50,0x806ae6b),('index_init',0x806b304,0x806b32f),('refresh_option',0x80b233a,0x80b23c5),('equip_copy',0x80bcbd7,0x80bcc1f),('equip_order',0x80bcd0e,0x80bcdf8),('unequip',0x80b34d0,0x80b359f),('bc',0x809de5d,0x809dec7),('86_pickup_only',0x80bbe3d,0x80bbe7f)]:
 raw=virtual_read(server,lo,hi-lo)
 lines=[s for s in asm.decode().splitlines() if (m:=re.match(r'^\s*([0-9a-f]{7,8}):',s)) and lo<=int(m[1],16)<hi]
 windows.append(dict(name=title,start=hex(lo),end=hex(hi),hex=raw.hex(),sha256=sha(raw),asm=lines))
assert struct.unpack('<I',virtual_read(server,0x812a1cc,4))[0]==0x8064ac4
assert virtual_read(server,0x806b307,4).hex()=='c6421405'
item=row(11,5910,option=1,option_level=1,synergy=0,synergy_level=0)
inv={'pocket':{'11':item},'equipment':{}}
f=Flow(inventory=inv,pocket_slot=11)
bc=struct.pack('<BB14HHB',0xbc,3,*([100]*5+[101]+[100]*8),0,5)
packets=[delta(11),bc,equip(dict(item,slot=6))]
for b in packets:f.feed(b)
assert f.intent.public()['status']=='assets_confirmed' and f.intent.public()['stats_observed']
g=Flow(kind='unequip',inventory=f.inv,pocket_slot=None)
packets2=[delta(0,dict(item,slot=0)),bc,unequip()]
for b in packets2:g.feed(b)
assert g.intent.public()['status']=='assets_confirmed' and g.inv['pocket']['0']==dict(item,slot=0)
class P(EquipmentSession):
 def _equipment_profile(self,item):return profile(item)
p=P.__new__(P)
assert p._ordinary_profile(5910) and hero_mask(0)&(1<<23)
report=dict(server_sha256=sha(server),asm_sha256=sha(asm),windows=windows,option0_jump='0x8064ac4',option1_level1_stat_index=5,option1_level1_direct_value=1,hit_stat_index=7,hit_direct_value_for_option1=0,synthetic_equip=dict(packets=[b.hex() for b in packets],receipt=f.intent.public()),synthetic_unequip=dict(packets=[b.hex() for b in packets2],receipt=g.intent.public()),production_files={s:sha((ROOT/s).read_bytes()) for s in ['gateway/equipment_profiles.py','gateway/equipment_session.py','gateway/equipment_intent.py','web/equipment-ui.js']},live_verified=False)
print(json.dumps(report,ensure_ascii=False,indent=2))
