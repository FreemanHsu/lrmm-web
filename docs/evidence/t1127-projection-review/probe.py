"""Read-only actual projection/OwnerPetSession probes; synthetic event stream."""
import sys,json,copy,hashlib,struct,re
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/unit'),str(ROOT/'tools')]
from test_owner_pet_session import FakeBridge
from test_pet_lifecycle import packet
from test_pet_equipment_projection import ORIGIN,EQUIP,TIMER,pocket_stats
from research_inventory import virtual_read
files=['gateway/pet_view.py','gateway/pet_lifecycle.py','gateway/owner_pet_session.py','gateway/pet_equipment.py','tests/unit/test_pet_equipment_projection.py','docs/tasks/T1126-pet-equipment-projection.md']
h=lambda b:hashlib.sha256(b).hexdigest()
source={p:h((ROOT/p).read_bytes()) for p in files}
results=[]
# Passive active expiry emits complete BC before4C; no laterBC in this source chain.
b=FakeBridge();b.receive(packet(0,2));b.finish()
bc=struct.pack('<BB14HB',0xbc,2,*range(200,214),5)
b.receive(bc);prior=copy.deepcopy(b.world['pets']['0:2']);motion=copy.deepcopy(b.latest);snap=copy.deepcopy(b.pet_snapshot.records)
b.receive(bytes.fromhex('4c00020202'));removed=copy.deepcopy(b.world['pets']['0:2'])
assert removed['equipment_items'][2]==removed['equipment_durations'][2]==0
assert removed['stats']==prior['stats'] and removed['origin']==prior['origin'] and removed['generation']==prior['generation']
assert b.latest==motion and b.pet_snapshot.records==snap
results.append(dict(check='original_active_expiry_BC_then4C',status='pass' if removed['stats_current'] else 'blocker',before_stats_current=prior['stats_current'],after_stats_current=removed['stats_current'],expected_stats_current=True,owner_event_stats_current=b.events[-1]['pets']['0:2']['stats_current'],original_origin_unchanged=True))
b.receive(struct.pack('<BBBH',0xbd,2,11,212))
results.append(dict(check='later_BD_preserves_received_currentness',stats_current=b.world['pets']['0:2']['stats_current']))
# No current source / retired source: rejected atomically without successful event.
b.receive(bytes.fromhex('5302'));before=b.state()
try:b.receive(bytes.fromhex('4c00020102'));raise AssertionError('retired accepted')
except ValueError:pass
assert before==b.state();results.append(dict(check='retired4C_atomic_no_event',status='pass'))
# Uncertain equipment stats are never made current by timer or unrelated notice.
p=FakeBridge();p.receive(b'\x67'+ORIGIN);p.finish();p.receive(EQUIP);p.receive(TIMER)
assert p.world['pets']['1:0']['stats_current'] is False
pre=p.state();p.receive(bytes.fromhex('4b0102'))
assert p.world['pets']==pre['world']['pets'] and p.events[-1]['type']=='pet_notice'
assert len(p.events)==len(pre['events'])+1
old=copy.deepcopy(p.events);p.receive(pocket_stats());assert p.world['pets']['1:0']['stats_current']
assert p.events[:-1]==old
# Public arrays cannot mutate internal view, prior emitted event or immutable67.
public=p.owner_pets.snapshot();public['records']['1:0']['projection']['view']['equipment_items'][0]=0
assert p.owner_pets.snapshot()['records']['1:0']['projection']['view']['equipment_items'][0]==3709
results.append(dict(check='timer_notice_BC_and_public_immutability',status='pass'))
# Removal cannot promote missing full BC stats to current.
uncertain=FakeBridge();uncertain.receive(b'\x67'+ORIGIN);uncertain.finish();uncertain.receive(EQUIP)
uncertain.receive(bytes.fromhex('4c01000002'))
assert uncertain.world['pets']['1:0']['stats_current'] is False
assert uncertain.world['pets']['1:0']['equipment_items']==[0,0,0]
results.append(dict(check='removal_without_BC_keeps_false',status='pass'))
# Invalid opened-capacity target must not emit success or update owner/lifecycle.
before=p.state()
try:p.receive(bytes.fromhex('4e00017d0ea08c0000'));raise AssertionError('closed slot accepted')
except ValueError:pass
assert p.state()==before;results.append(dict(check='invalid_owner_adapter_atomic_no_event',status='pass'))
archive=json.loads((ROOT/'docs/evidence/t1120-pocket-equipment-source/source-evidence.json').read_text())
server=ROOT/'var/research-sources/ZoneServer';asm=ROOT/'var/research-sources/ZoneServer.asm'
raw=server.read_bytes();assembly=asm.read_bytes()
assert h(raw)==archive['source_hashes'][str(server)]
assert h(assembly)==archive['source_hashes'][str(asm)]
windows=[];lines=assembly.decode().splitlines()
for lo,hi in [(0x80aae30,0x80ab0ce),(0x80ab23b,0x80ab290),(0x80ab3c0,0x80ab534),(0x80ab540,0x80ab61c)]:
 data=virtual_read(raw,lo,hi-lo)
 text=[line for line in lines if (m:=re.match(r'^\s*([0-9a-fA-F]{7,8})(?::| )',line)) and lo<=int(m[1],16)<hi]
 windows.append(dict(start=hex(lo),end_exclusive=hex(hi),bytes_hex=data.hex(),sha256=h(data),assembly=text))
client=next(w for w in archive['windows'] if w['start']=='0x402b80')
assert h(bytes.fromhex(client['bytes_hex']))==client['sha256']
source_after={p:h((ROOT/p).read_bytes()) for p in files};assert source==source_after,'Concurrent source change; rerun against reviewed revision'
result=dict(status='blocked' if any(r.get('status')=='blocker' for r in results) else 'passed',source_sha256=source,results=results,limitations='Synthetic events only; no new live equipment/persistence observation')
(OUT/'probe-result02.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'source-windows02.json').write_text(json.dumps(dict(server_sha256=h(raw),server_asm_sha256=h(assembly),windows=windows,archived_client_window=client),indent=2)+'\n')
print(json.dumps(result,indent=2))
