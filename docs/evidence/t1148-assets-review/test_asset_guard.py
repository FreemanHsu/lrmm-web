"""Historical789 full snapshot + real model synthetic85/BC/4C/BC. No live actions."""
import sys,struct,json,copy,unittest,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser'),str(Path(__file__).parent)]
import asset_guard as guard
from pet_unequip_intent import PetUnequipIntent
from pet_equipment_profiles import PROFILE
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from gameplay import inventory_delta
from pet_view import PetView

REPORT=json.loads((ROOT/'var/t1137-actual01/report.json').read_text())
HISTORICAL=next(x['state'] for x in REPORT['steps'] if x['step']=='pet_equipment_recovered')
KNOWN=REPORT['pet_equipment_proof']['receipt']

def public_life(state):
 life=PetLifecycle(state['epoch'])
 for i,p in enumerate(sorted(state['world']['pets'].values(),key=lambda p:p['generation']),1):
  life.apply(b'\x67'+bytes.fromhex(p['record_hex']),state['epoch'],i)
 assert _rows(life.snapshot()['records'])==state['world']['pets']
 return life

def fixture(aux=0,duration=None,changed_stats=False):
 initial=copy.deepcopy(HISTORICAL);initial['epoch']=800;initial['entry_generation']=20
 initial['pet_unequip_capabilities']={'items':{'3709':dict(item=3709,profile_id=PROFILE,source_count=1,duration_type=1)}}
 if duration is not None:
  p=initial['world']['pets']['1:5'];raw=bytearray.fromhex(p['record_hex']);struct.pack_into('<I',raw,104,duration)
  pv=PetView.from_packet(b'\x67'+raw);initial['world']['pets']['1:5']=_rows({'1:5':dict(generation=p['generation'],projection=pv.public())})['1:5']
 life=public_life(initial);inv=copy.deepcopy(initial['world']['inventory']);gold=initial['world']['player']['gold']
 bag=next(i for i in range(80) if str(i) not in inv['pocket']);pet=initial['world']['pets']['1:5']
 tracker=PetUnequipIntent('synthetic_t1148',5,0,life,expected_pet=pet,expected_bag_slot=bag,inventory=inv,gold=gold,sequence=20,entry_generation=20,profile_id=PROFILE)
 returned=dict(slot=bag,item=3709,count=1,option=aux,option_level=0,duration=pet['equipment_durations'][0],synergy=0,synergy_level=0)
 b=pet['stats'].copy();a=b.copy()
 if changed_stats:b[3]+=2;b[10]-=3;a=b.copy();a[11]-=2
 packets=[bytes([0x85,bag,1])+struct.pack('<HHBBIBB',*(returned[k] for k in ('item','count','option','option_level','duration','synergy','synergy_level'))),
          struct.pack('<BB14HB',0xbc,15,*b,3 if changed_stats else pet['synergy']),bytes([0x4c,1,5,0,0]),
          struct.pack('<BB14HB',0xbc,15,*a,4 if changed_stats else pet['synergy'])]
 samples=[];receipts=[]
 for seq,packet in enumerate(packets,21):
  before=copy.copy(life);oldinv=copy.deepcopy(inv)
  if packet[0]==0x85:
   slot,row=inventory_delta(packet);inv['pocket'][str(slot)]=row
  else:life.apply(packet,800,seq)
  tracker.observe(packet,before,life,800,seq,inventory_before=oldinv,inventory_after=inv,gold_before=gold,gold_after=gold)
  s=copy.deepcopy(initial);s['bridge_ms']+=seq-20;s['world']['pets']=_rows(life.snapshot()['records']);s['world']['inventory']=copy.deepcopy(inv);s['world']['pet_roster_revision']=life.snapshot()['revision']
  s['pet_unequip_operation']=tracker.public();samples.append(s);receipts.append(tracker.public())
 assert receipts[-1]['status']=='confirmed'
 return initial,samples[-1],receipts[-1],samples,receipts

def reentry(initial,done,mutate=None):
 s=copy.deepcopy(done);s['epoch']=801;s['entry_generation']=21;s['bridge_ms']+=1000
 life=PetLifecycle(801)
 for seq,(key,p) in enumerate(sorted(done['world']['pets'].items(),key=lambda kv:kv[1]['generation']),1):
  raw=bytearray.fromhex(p['record_hex'])
  if key=='1:5':
   struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy']
   struct.pack_into('<HI',raw,102,p['equipment_items'][0],p['equipment_durations'][0])
  if mutate:mutate(key,raw)
  life.apply(b'\x67'+raw,801,seq)
 s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
 return s

class Checks(unittest.TestCase):
 def setUp(self):self.initial,self.done,self.receipt,self.samples,self.receipts=fixture()
 def check(self,prev=None,state=None,receipt='default',initial=None,known=None):
  return guard.asset_observation(self.initial if initial is None else initial,self.initial if prev is None else prev,self.done if state is None else state,self.receipt if receipt=='default' else receipt,known_equip_receipt=KNOWN if known is None else known)
 def reject(self,**kw):
  with self.assertRaises((AssertionError,ValueError,KeyError,TypeError)):self.check(**kw)
 def test_01_fresh_then_full_real_model_four_stage(self):
  a=self.check(state=self.initial,receipt=None);self.assertIsNone(a.get('target'))
  a=self.check();self.assertEqual(a['target']['sequences'],[21,22,23,24]);self.assertEqual(a['target']['actual_return']['slot'],self.receipt['expected_bag_slot']);self.assertNotEqual(self.receipt['expected_bag_slot'],23)
  self.assertEqual(a['target']['vitals']['stats_before_removal'],a['target']['vitals']['final_stats']);self.assertFalse(a['vital_rollback_resolved'])
  self.assertEqual(a['target']['stats_before_removal']['equipment_items'][0],3709);self.assertEqual(a['target']['removal_projection']['equipment_items'][0],0)
 def test_02_previous_may_be_completed_then_recovery_and_repeated_current(self):
  self.check(prev=self.done);fresh=reentry(self.initial,self.done);self.check(prev=self.done,state=fresh);self.check(prev=fresh,state=fresh)
 def test_03_actual_nonzero_aux_accepted_by_product_but_refused_first_run_anchor(self):
  i,d,r,*_=fixture(aux=7);self.assertEqual(r['observations']['inventory']['item']['option'],7);self.reject(initial=i,state=d,prev=i,receipt=r)
 def test_04_extra_bag_or_nonreturned_item_mutation_rejected(self):
  for extra in (True,False):
   d=copy.deepcopy(self.done)
   if extra:d['world']['inventory']['pocket']['79']=dict(self.receipt['observations']['inventory']['item'],slot=79)
   else:d['world']['inventory']['pocket']['0']['count']+=1
   self.reject(state=d)
 def test_05_return_all_eight_fields_and_first_free_are_exact(self):
  for field,value in [('slot',79),('item',3708),('count',2),('duration',35999),('option',1),('option_level',1),('synergy',1),('synergy_level',1)]:
   d=copy.deepcopy(self.done);d['world']['inventory']['pocket'][str(self.receipt['expected_bag_slot'])][field]=value;self.reject(state=d)
  r=copy.deepcopy(self.receipt);r['expected_bag_slot']=23;self.reject(receipt=r)
 def test_06_complete_target_projection_cannot_be_invented_or_rebased(self):
  for field,value in [('generation',999),('projection_revision',99),('provenance','packet'),('raw_hash','f'*64)]:
   d=copy.deepcopy(self.done);d['world']['pets']['1:5'][field]=value;self.reject(state=d)
  d=copy.deepcopy(self.done);d['world']['pets']['1:5']['equipment_items'][1]=3709;self.reject(state=d)
 def test_07_other_pets_gold_tasks_skills_and_sp_remain_protected(self):
  for mutate in [lambda d:d['world']['pets']['1:4']['stats'].__setitem__(3,1),lambda d:d['world']['player'].__setitem__('gold',1),lambda d:d['world']['quests'].__setitem__('1',3),lambda d:d['world'].__setitem__('skill_points',{}),lambda d:d['world'].__setitem__('skills',{})]:
   d=copy.deepcopy(self.done);mutate(d);self.reject(state=d)
 def test_08_previous_hidden_economic_change_cannot_be_reversed_away(self):
  previous=copy.deepcopy(self.initial);previous['world']['player']['gold']-=1;self.reject(prev=previous)
  previous=copy.deepcopy(self.done);previous['world']['player']['gold']-=1;self.reject(prev=previous)
 def test_09_nine_exact_monotone_timers_with_cumulative_bound(self):
  d=copy.deepcopy(self.done);d['bridge_ms']=self.initial['bridge_ms']+6000
  for (g,slot),item in guard.TIMERS.items():self.assertEqual(d['world']['inventory'][g][slot]['item'],item);d['world']['inventory'][g][slot]['duration']-=5
  self.assertEqual(len(self.check(state=d)['timers']),9)
  for delta in (1,-12):
   bad=copy.deepcopy(d);bad['world']['inventory']['pocket']['0']['duration']=self.initial['world']['inventory']['pocket']['0']['duration']+delta;self.reject(state=bad)
  bad=copy.deepcopy(d);bad['world']['inventory']['pocket'][str(self.receipt['expected_bag_slot'])]['duration']-=1;self.reject(state=bad)
 def test_10_recovery_new67_allows_only_proven_fields_and_packetlocal(self):
  valid=reentry(self.initial,self.done,lambda key,raw:raw.__setitem__(96,raw[96]^1) if key=='1:5' else None)
  a=self.check(state=valid);self.assertIn(96,a['target']['changed_offsets']);self.assertFalse(a['target']['complete_persistence_verified'])
  for offset in (1,30,33,62,92,100,108):
   bad=reentry(self.initial,self.done,lambda key,raw:raw.__setitem__(offset,raw[offset]^1) if key=='1:5' else None);self.reject(state=bad)
 def test_11_new67_non_target_byte92_change_is_not_timer_exception(self):
  bad=reentry(self.initial,self.done,lambda key,raw:raw.__setitem__(92,raw[92]^1) if key=='1:4' else None);self.reject(state=bad)
 def test_12_same_entry_recovery_target_generation_or_packetlocal_change_rejected(self):
  prev=reentry(self.initial,self.done);bad=copy.deepcopy(prev);bad['world']['pets']['1:5']['generation']+=1;self.reject(prev=prev,state=bad)
  bad=reentry(self.initial,self.done,lambda key,raw:raw.__setitem__(96,raw[96]^1) if key=='1:5' else None);self.reject(prev=prev,state=bad)
 def test_13_partial_missing_second_BC_rejected_no_normalization(self):
  for receipt,state in zip(self.receipts[:-1],self.samples[:-1]):self.reject(state=state,receipt=receipt)
  for n in range(3):self.reject(state=self.samples[n],receipt=None)
 def test_14_real_observed_stats_deltas_are_reported_not_hidden_as_debt_fix(self):
  i,d,r,*_=fixture(changed_stats=True);a=self.check(initial=i,prev=i,state=d,receipt=r);v=a['target']['vitals'];self.assertTrue(v['transitions'][0]['hp_decreased']);self.assertTrue(v['transitions'][1]['mp_decreased']);self.assertFalse(v['vital_rollback_resolved']);self.check(initial=i,prev=d,state=reentry(i,d),receipt=r)
 def test_15_fresh_duration_is_not_overwritten_with_historical36000(self):
  i,d,r,*_=fixture(duration=12345);a=self.check(initial=i,prev=i,state=d,receipt=r);self.assertEqual(a['target']['actual_return']['duration'],12345)
 def test_16_fresh_scope_active_target_source_and_unknown_cap_rejected(self):
  for mutate in [lambda i:i['world']['player'].__setitem__('name','other'),lambda i:i['world'].__setitem__('map','057'),lambda i:i['world']['pets'].__setitem__('0:0',copy.deepcopy(i['world']['pets']['1:0'])),lambda i:i['world']['pets']['1:5'].__setitem__('resource',999),lambda i:i.__setitem__('pet_unequip_capabilities',{'items':{}})]:
   i=copy.deepcopy(self.initial);mutate(i);self.reject(initial=i,prev=i,state=i,receipt=None)
 def test_17_all_input_snapshots_and_receipt_are_unchanged(self):
  initial,done,receipt,known=map(copy.deepcopy,(self.initial,self.done,self.receipt,KNOWN));self.check(prev=self.done);self.check(state=reentry(self.initial,self.done));self.assertEqual((self.initial,self.done,self.receipt,KNOWN),(initial,done,receipt,known))
 def test_18_duplicate_equal_BC_sequence_is_not_two_proofs(self):
  r=copy.deepcopy(self.receipt);r['observations']['stats_after']['sequence']=r['observations']['stats_before']['sequence'];self.reject(receipt=r)
 def test_19_sameepoch_newentry_and_backwards_epoch_are_rejected(self):
  for epoch,entry in [(799,19),(800,21),(801,20)]:
   d=copy.deepcopy(self.done);d['epoch']=epoch;d['entry_generation']=entry;self.reject(state=d)

if __name__=='__main__':unittest.main(verbosity=2)
