"""Historical fixture, synthetic transactions only. No external actions."""
import copy, hashlib, importlib.util, json, struct, sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web')
OUT=Path('/private/tmp/t1138-assets-review')
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from pet_view import PetView
from pet_equipment_intent import PetEquipmentIntent
from pet_equipment_profiles import PROFILE
spec=importlib.util.spec_from_file_location('reviewed_assets',ROOT/'var/t1137_root_assets.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
(OUT/'root_assets_revision02.py').write_bytes((ROOT/'var/t1137_root_assets.py').read_bytes())
r=json.loads((ROOT/'var/t1068-route02/report.json').read_text())
initial=copy.deepcopy(next(s['state'] for s in r['steps'] if s['step']=='entered_111'))
life=PetLifecycle(initial['epoch']);seq=0
for key,row in sorted(initial['world']['pets'].items(),key=lambda kv:kv[1]['generation']):
 seq+=1;life.apply(b'\x67'+bytes.fromhex(row['record_hex']),initial['epoch'],seq)
assert _rows(life.snapshot()['records'])==initial['world']['pets']
inv=copy.deepcopy(initial['world']['inventory']);gold=initial['world']['player']['gold']
p=initial['world']['pets']['1:5'];stats=list(p['stats']);stats[1]+=1
intent=PetEquipmentIntent('t1138_synthetic',5,0,23,life,expected_pet=p,expected_item=inv['pocket']['23'],inventory=inv,gold=gold,sequence=seq,entry_generation=initial['entry_generation'],profile_id=PROFILE)
for body in (bytes.fromhex('851700'),struct.pack('<BBBHI',0x4e,5,0,3709,36000),struct.pack('<BB14HB',0xbc,15,*stats,0)):
 before=copy.copy(life);oldinv=copy.deepcopy(inv);seq+=1
 if body[0]==0x85: del inv['pocket']['23']
 else:life.apply(body,initial['epoch'],seq)
 intent.observe(body,before,life,initial['epoch'],seq,inventory_before=oldinv,inventory_after=inv,gold_before=gold,gold_after=gold)
receipt=intent.public();assert receipt['status']=='confirmed'
current=copy.deepcopy(initial);current['bridge_ms']+=1000
current['world']['inventory']=inv;current['world']['pets']=_rows(life.snapshot()['records'])
recovered=copy.deepcopy(current);recovered['epoch']+=1;recovered['entry_generation']+=1;recovered['bridge_ms']+=1000
raw=bytearray.fromhex(p['record_hex']);struct.pack_into('<14H',raw,62,*stats);struct.pack_into('<HI',raw,102,3709,36000);raw[96:100]=b'\x00'*4
recovered['world']['pets']['1:5']=_rows({'1:5':dict(generation=6,projection=PetView.from_packet(b'\x67'+raw).public())})['1:5']
results=[]
def check(name,s,previous=current,rec=receipt,accept=False,base=initial):
 frozen=copy.deepcopy((base,previous,s,rec))
 try: evidence=m.asset_observation(base,previous,s,rec)
 except Exception as e:
  observed=False;detail=type(e).__name__+': '+str(e)
 else: observed=True;detail=evidence
 assert (base,previous,s,rec)==frozen, name+' mutated inputs'
 results.append(dict(name=name,expected_accept=accept,accepted=observed,passed=observed==accept,evidence=detail))
check('normal_three_actual_model_proofs',current,initial,accept=True)
check('synthetic_fresh67_after_equipment',recovered,accept=True)
for name,mutate in [('gold',lambda s:s['world']['player'].__setitem__('gold',gold-1)),('non_target',lambda s:s['world']['pets']['1:4']['stats'].__setitem__(1,777)),('bag_reappears',lambda s:s['world']['inventory']['pocket'].__setitem__('23',copy.deepcopy(initial['world']['inventory']['pocket']['23']))),('extra_item',lambda s:s['world']['inventory']['pocket'].__setitem__('79',copy.deepcopy(initial['world']['inventory']['pocket']['23'])))]:
 s=copy.deepcopy(current);mutate(s);check(name,s)
for offset in (0,1,30,61,90,91,92,95,101,108,119):
 s=copy.deepcopy(recovered);rr=bytearray.fromhex(s['world']['pets']['1:5']['record_hex']);rr[offset]^=1
 try:s['world']['pets']['1:5']=_rows({'1:5':dict(generation=6,projection=PetView.from_packet(b'\x67'+rr).public())})['1:5']
 except ValueError as e:results.append(dict(name=f'recovery_raw_{offset}',expected_accept=False,accepted=False,passed=True,evidence='parser rejected: '+str(e)));continue
 check(f'recovery_raw_{offset}',s)
for key,value in [('bag_slot',22),('source_generation',7),('equipment_slot',1),('pocket_slot',4)]:
 rec=copy.deepcopy(receipt);rec[key]=value;check('wrong_'+key,current,rec=rec)
s=copy.deepcopy(recovered);rr=bytearray.fromhex(s['world']['pets']['1:5']['record_hex']);rr[99]=123
s['world']['pets']['1:5']=_rows({'1:5':dict(generation=6,projection=PetView.from_packet(b'\x67'+rr).public())})['1:5'];check('recovery_packet_local99',s,accept=True)
s=copy.deepcopy(current);s['world']['inventory']['pocket']['0']['duration']-=1;check('known_nine_timer',s,accept=True)
# Explicit diagnostic, not an assertion that the contract permits arbitrary vital loss.
rec=copy.deepcopy(receipt);rec['observations']['stats']['stats'][10]-=1
s=copy.deepcopy(current);s['world']['pets']['1:5']=m.target_after(initial,rec)
check('diagnostic_matching_receipt_hp_loss',s,previous=initial,rec=rec,accept=True)
(OUT/'report02.json').write_text(json.dumps(dict(classification='historical_fixture_synthetic_transactions_not_live',fixture_step='entered_111',results=results),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(cases=len(results),failed=[x['name'] for x in results if not x['passed']],diagnostic_hp_loss=results[-1]),ensure_ascii=False))
assert all(x['passed'] for x in results)

normal=results[0]['evidence']['target']['observed_target_delta']
recovery=results[1]['evidence']['target']['observed_target_delta']
loss=results[-1]['evidence']['target']['observed_target_delta']
assert normal==recovery
assert normal['before_stats']==p['stats'] and normal['after_stats']==stats
assert normal['changed_stats']==[dict(index=1,before=p['stats'][1],after=stats[1])]
assert not normal['hp_decreased'] and not normal['mp_decreased']
assert loss['hp_decreased'] and not loss['mp_decreased']
assert loss['after_stats'][10]==p['stats'][10]-1
assert normal['source']=='actual_confirmed_pocket_BC'
assert normal['vital_rollback_resolved'] is False and normal['benefit_verified'] is False
normal['before_stats'][0]=1234
assert initial['world']['pets']['1:5']['stats'][0]!=1234
rec=copy.deepcopy(receipt);rec['observations']['stats']['stats'][11]-=1
s=copy.deepcopy(current);s['world']['pets']['1:5']=m.target_after(initial,rec)
evidence=m.asset_observation(initial,initial,s,rec)['target']['observed_target_delta']
assert evidence['mp_decreased'] and not evidence['hp_decreased']
assert evidence['after_stats'][11]==p['stats'][11]-1
print('Revision02: both-entry delta, HP/MP flags, full stats, unchanged evidence limits, detached report arrays passed')
