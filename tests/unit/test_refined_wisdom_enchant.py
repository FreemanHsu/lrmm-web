"""T1333 real model/Standalone with synthetic packet and transport fixtures only."""
import _paths
from copy import deepcopy
import hashlib,itertools,json,struct,unittest
from pathlib import Path
from enchant_profiles import enchant_capability,enchant_capabilities,enchant_target,ordinary_record
from enchant_purchase_profiles import profiles
from equipment_enchant import EquipmentEnchant,enchant_result
from shop_purchase_profile import ordinary_purchase_profile
from shop_purchase import OrdinaryPurchase,purchase_quote
from test_equipment_enchant import record
import test_equipment_enchant_session as original
import test_refined_evasion_enchant as evasion


def make(count=1,target=201):
 m,t=record(881,17,count),record(target,3)
 return EquipmentEnchant('wisdom-offline',17,m,3,t),{'17':m,'3':t}


def observe(intent,pocket,event):
 if event=='result':return intent.observe_result(pocket,enchant_result(bytes.fromhex('c4010003')))
 slot=17 if event=='material'else 3;after=intent.public()['expected_after'][event]
 if after is None:pocket.pop(str(slot),None)
 else:pocket[str(slot)]=after
 return intent.observe(pocket,slot)


class WisdomModelTests(unittest.TestCase):
 def test_exact_profile_boundaries_and_both_targets(self):
  expected=dict(profile_id='refined-wisdom-stone-881-v1',material_item=881,target_items=[201,5910],quantity=1,option=64,option_level=1,random=False)
  self.assertEqual(enchant_capability(881),expected)
  self.assertEqual([p['material_item']for p in enchant_capabilities()['profiles']],[875,311,319,876,877,878,879,880,881])
  p=enchant_capability(881);p['target_items'].clear();self.assertEqual(enchant_capability(881),expected)
  for bad in (True,881.0,'881',882):
   with self.assertRaises(ValueError):enchant_capability(bad)
  for patch in ({'count':0},{'count':1000},{'count':True},{'duration':1},{'option':1},{'option_level':1},{'synergy':1},{'synergy_level':1}):
   with self.subTest(patch=patch),self.assertRaises(ValueError):EquipmentEnchant('bad',17,dict(record(881,17),**patch),3,record(201,3))
  for target in (170,881,202):
   self.assertFalse(enchant_target(record(target,3),3,881))
   with self.assertRaises(ValueError):make(target=target)
  for target,count in itertools.product((201,5910),(1,2,999)):
   with self.subTest(target=target,count=count):
    intent,pocket=make(count,target)
    self.assertEqual(intent.public()['expected_after']['target'],dict(record(target,3),option=64,option_level=1))
    for i,event in enumerate(('material','result','target')):self.assertEqual(observe(intent,pocket,event),'confirmed'if i==2 else None)
    self.assertEqual(pocket.get('17'),record(881,17,count-1)if count>1 else None)
    frozen=intent.public()
    for event in ('result','target','material'):self.assertEqual(observe(intent,pocket,event),'confirmed')
    self.assertEqual(intent.public(),frozen)

 def test_wrong_options_random_results_partial_and_full_snapshot_do_not_confirm(self):
  for code in (2,3,4):
   intent,pocket=make();self.assertEqual(intent.observe_result(pocket,enchant_result(bytes((0xc4,code,0)))),'conflict')
   for event in ('material','result','target'):self.assertEqual(observe(intent,pocket,event),'conflict')
  for option in (1,2,4,8,16,32):
   intent,pocket=make();pocket['3']=dict(pocket['3'],option=option,option_level=1)
   self.assertEqual(intent.observe(pocket,3),'conflict')
  for missing in ('material','result','target'):
   intent,pocket=make(2)
   for event in ('material','result','target'):
    if event!=missing:self.assertIsNone(observe(intent,pocket,event))
   expected=intent.public()['expected_after'];before=intent.public()['observed']
   self.assertEqual(intent.observe({'17':expected['material'],'3':expected['target']},full=True),'unconfirmed')
   self.assertEqual(intent.public()['observed'],before);self.assertEqual(observe(intent,pocket,missing),'unconfirmed')
  for partial in (False,True):
   intent,pocket=make()
   if partial:observe(intent,pocket,'material')
   self.assertEqual(intent.observe_result(pocket,enchant_result(b'\xc4\0\0')),'conflict'if partial else'rejected')

 def test_new_provider_complete_current_provenance_and22_projection(self):
  root=Path(__file__).resolve().parents[2];p=ordinary_purchase_profile(881)
  self.assertEqual(p['profile_id'],'ordinary-881-v1');self.assertEqual(p['source_item_offset'],112547)
  self.assertEqual(p['current_configuration_sha256'],'b44cbf36fab6d0e983317ff9c6b2ed5d68cef7c8ee2303fe035f3dee715bf80a')
  current_path=root/p['current_configuration_evidence'];self.assertEqual(hashlib.sha256(current_path.read_bytes()).hexdigest(),p['current_configuration_sha256'])
  current=json.loads(current_path.read_text())
  self.assertTrue(all(current[k]is True for k in ('complete','configuration_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged')))
  source_path=root/p['evidence'][0];self.assertEqual(hashlib.sha256(source_path.read_bytes()).hexdigest(),p['evidence_sha'])
  source=json.loads(source_path.read_text());rows={r[0]:r for r in current['rows']}
  self.assertEqual(set(rows),{201,881,5910})
  target_path=root/'docs/evidence/t1182-evasion-source/source-evidence.json'
  target_sha='5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1'
  self.assertEqual(hashlib.sha256(target_path.read_bytes()).hexdigest(),target_sha)
  self.assertEqual(source['inherited_windows_source']['sha256'],target_sha)
  originals={r['item']:r for r in source['original_targets']};originals[881]=source['item_row']
  for target in (r for r in json.loads(target_path.read_text())['item_rows'] if r['item'] in (201,5910)):
   original=originals[target['item']]
   self.assertEqual({k:original[k] for k in ('item','offset','fields')},{k:target[k] for k in ('item','offset','fields')})
   self.assertEqual(original['raw_hex'],target['row_hex'])
  for item in (201,881,5910):
   self.assertEqual(rows[item],[int(originals[item]['fields'][f])for f in current['fields'][:49]]+[1,1,3,1,6])
  self.assertEqual(len(source['effect_rows']),1)
  self.assertEqual(source['effect_rows'][0]['values'][2:5],['3','1','6'])
  row=source['item_row']
  self.assertEqual(p['configuration'],{k:int(row['fields'][k])for k in p['configuration']});self.assertEqual(len(p['configuration']),22)
  self.assertEqual(p['source_version'],source['sources']['server']['sha256']);self.assertEqual(p['source_table_sha256'],source['tables']['s_item.MYD'])
  self.assertEqual(hashlib.sha256((root/p['evidence'][1]).read_bytes()).hexdigest(),p['generation_evidence_sha256'])
  self.assertEqual((p['type'],p['max_count'],p['duration'],p['restrict_type']),(4,999,0,326))
  self.assertEqual(p['expected_new_fields'],dict(option=0,option_level=0,duration=0,synergy=0,synergy_level=0))
  p['configuration']['idx']=0;self.assertEqual(ordinary_purchase_profile(881)['configuration']['idx'],881)
  for bad in (True,881.0,'881',882):self.assertIsNone(ordinary_purchase_profile(bad))

 def test_old_eight_profiles_and_existing_purchase_objects_unchanged(self):
  def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  self.assertEqual(digest({'profiles':enchant_capabilities()['profiles'][:8]}),'d30ede2ce1b226ce033d8b20fd5f718d10e9a939f3ce5c227e6e99a110192d39')
  self.assertEqual(digest({k:v for k,v in profiles().items()if k!='881'}),'7cc6774c93214430af40a853ec2cf9dd3effcd29208b6081a65557be9f6fb994')
  self.assertEqual(enchant_capability(),enchant_capability(875))

 def test_ordinary_purchase_stack_empty_slot_and_invalid_fields(self):
  profile=ordinary_purchase_profile(881)
  for bad in (0,-1,True,100.0):
   with self.assertRaises(ValueError):purchase_quote(profile,1,bad,1000)
  for count,target_slot in ((998,2),(999,1)):
   before={'0':dict(record(201,0),option=4,option_level=1),'2':record(881,2,count)}
   use=OrdinaryPurchase('buy-wisdom',before,1000,10,profile=profile,quantity=1,unit_price=100)
   after=deepcopy(before);after[str(target_slot)]=record(881,target_slot,999 if target_slot==2 else 1)
   self.assertIsNone(use.observe_inventory(after,target_slot,11));self.assertEqual(use.observe_gold(900,12),'confirmed')
   self.assertEqual(use.public()['slot'],target_slot)
  for patch in ({'duration':1},{'option':1},{'option_level':1},{'synergy':1},{'synergy_level':1},{'count':True},{'extra':0}):
   with self.assertRaises(ValueError):OrdinaryPurchase('bad',{'2':dict(record(881,2),**patch)},1000,10,profile=profile,quantity=1,unit_price=100)


class WisdomSessionTests(evasion.RefinedEvasionSessionTests):
 async def asyncSetUp(self):
  await super().asyncSetUp();self.material['item']=881;self.obj['expected_material']=deepcopy(self.material)
  self.b.world['inventory']['pocket']['18']=deepcopy(self.material)
 async def receipt(self,kind):
  if kind=='target':await self.b.on_packet(self.update(19,dict(self.target,option=64,option_level=1)),100)
  else:await original.EquipmentEnchantSessionTests.receipt(self,kind)
 async def test_matching_full_68_cannot_supply_missing_ack(self):
  for present in (('material','target'),('result',)):
   await self.fresh();await self.use()
   for kind in present:await self.receipt(kind)
   self.b.world['initial_sections']={};records=[dict(self.material,count=1),dict(self.target,option=64,option_level=1)]
   packet=b'\x68\x02'+b''.join(bytes([r['slot']])+self.update(r['slot'],r)[3:]for r in records)+b'\x00'
   await self.b.on_packet(packet,103)
   self.assertEqual(self.result()['status'],'unconfirmed');self.assertTrue(self.aborted)
   self.assertEqual(self.sent,[bytes.fromhex('c3001312')])


class WisdomPurchaseSessionTests(evasion.EvasionPurchaseSessionTests):
 async def asyncSetUp(self):
  await super().asyncSetUp()
  self.b.shop_session.catalog['items'][0]['resource']=881
  self.obj['expected'].update(resource=881,profile_id='ordinary-881-v1')
 async def item(self):await self.b.on_packet(bytes([0x85,1,1])+struct.pack('<HHBBIBB',881,1,0,0,0,0,0),101)
 async def test_real_dispatch_two_receipts_and_unique_send(self):
  self.assertEqual((await self.buy())['status'],'pending');await self.item();self.assertEqual(self.operation()['status'],'pending')
  await self.gold();self.assertEqual((await self.buy())['status'],'confirmed')
  self.assertEqual(self.sent,[bytes.fromhex('9d076401000100')])
  self.assertEqual(self.b.world['inventory']['pocket'],{'0':record(201,0),'1':record(881,1)})
 async def test_zero_or_changed_quote_strict_types_send_nothing(self):
  for patch in ({'resource':882},{'quantity':True},{'total':100.0},{'base_price':0},{'profile_id':'ordinary-875-v1'}):
   with self.assertRaises(ValueError):await self.buy(dict(self.obj,expected=dict(self.obj['expected'],**patch)))
  self.assertEqual(self.sent,[])

if __name__=='__main__':unittest.main()
