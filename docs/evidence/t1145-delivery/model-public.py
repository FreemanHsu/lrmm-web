"""Read-only T1143 real public snapshots; all packets are offline synthetic fixtures."""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/.codex/worktrees/t1143/lrmm-web')
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
import test_pet_unequip_intent as t
rows=[]
def run(name,prefix=0,body=None,finish=False,aux=False,success=False,new67=False,new68=False):
 x=t.PetUnequipIntentTests();x.setUp();ops=[x.intent.public()]
 for packet in (x.return_packet(option=255,option_level=37,synergy=18,synergy_level=255) if aux else x.return_packet(),t.pocket_stats(),t.REMOVE)[:prefix]:
  x.observe(packet);ops.append(x.intent.public())
 if success:x.observe(t.pocket_stats());ops.append(x.intent.public())
 if body is not None:x.observe(body(x) if callable(body) else body);ops.append(x.intent.public())
 if new67:x.observe(x.source_packet);ops.append(x.intent.public())
 if new68:x.observe(t.equip_tests.inventory_packet(x.inventory));ops.append(x.intent.public())
 if finish:x.intent.finish();ops.append(x.intent.public())
 rows.append(dict(name=name,operations=ops))
run('complete_same_value_two_BC',3,success=True)
run('complete_nonzero_actual_aux',3,success=True,aux=True)
for n in range(4):
 run('partial_finish_'+str(n),n,finish=True)
 for op in ('67','68'):run('new_'+op+'_cut_'+str(n),n,new67=op=='67',new68=op=='68')
for kind,code in [(2,2),(2,255),(2,1),(2,0),(1,2),(255,255)]:run('rejection_%s_%s'%(kind,code),body=bytes([0x4b,kind,code]))
for n in (1,2,3):
 for kind,code in [(2,2),(2,255),(2,1),(1,1)]:run('partial_rejection_%s_%s_%s'%(n,kind,code),n,body=bytes([0x4b,kind,code]))
for n,packet in [(0,t.REMOVE),(0,t.pocket_stats()),(1,t.REMOVE),(2,t.pocket_stats()),(3,t.REMOVE)]:run('wrong_order_'+str(n)+'_'+packet.hex(),n,body=packet)
for field,value in [('slot',2),('item',3708),('count',2),('duration',35999)]:run('wrong_return_'+field,body=lambda x,field=field,value=value:x.return_packet(**{field:value}))
paths=['gateway/pet_unequip_intent.py','gateway/pet_equipment.py','tests/unit/test_pet_unequip_intent.py']
print(json.dumps(dict(kind='actual_model_public_from_synthetic_offline_packets',sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},cases=rows),ensure_ascii=False,indent=2))
