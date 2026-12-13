"""Two original generation profiles through existing production purchase API.
Synthetic9C/85/BE only; no actual purchase or serial persistence claim.
"""
import _paths
import copy, hashlib, json, struct, unittest, tempfile
from unittest.mock import patch
from pathlib import Path
import test_shop_purchase_session as old
from shop_purchase_profile import ordinary_purchase_profile
from shop_session import POLICY, shop_capabilities
ROOT=Path(__file__).resolve().parents[2]

class Evidence(unittest.TestCase):
 def test_every_generation_and_current_numeric_field_matches_archives(self):
  evidence=json.loads((ROOT/'docs/evidence/t798-enchant-shop-generation.json').read_text())
  observed=json.loads((ROOT/'docs/evidence/t792-enchant-config-01.json').read_text())
  checked=json.loads((ROOT/'docs/evidence/t792-config-root-verification.json').read_text())
  self.assertTrue(checked['all_values_equal'] and checked['console_logged_out'])
  self.assertEqual(hashlib.sha256((ROOT/'docs/evidence/t792-enchant-config-01.json').read_bytes()).hexdigest(),checked['original_report_sha256'])
  rows={r[observed['fields'].index('idx')]:dict(zip(observed['fields'],r))for r in observed['rows']}
  for item in (201,875):
   p=ordinary_purchase_profile(item);original=evidence['proposed_profiles'][str(item)]
   for field in ('configuration','type','raw_max_count','max_count','expected_new_fields','generation','profile_id'):self.assertEqual(p[field],original[field])
   for f,v in p['configuration'].items():self.assertEqual(v,rows[item][f])
   for path,key in [('docs/evidence/t798-enchant-shop-generation.json','generation_evidence_sha256'),(p['current_configuration_evidence'],'current_configuration_sha256')]:self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),p[key])
 def test_two_menu_entries_are_pinned_and_do_not_enable_other_merchants(self):
  e=json.loads((ROOT/'docs/evidence/t792-enchant-shop-config-01.json').read_text());self.assertTrue(e['complete'] and e['console_logged_out'])
  self.assertEqual(set(POLICY),{90,66,33,57,77,58,60,12,14,30,34,53,55,59,61,11,13,29,31,52,54});caps=shop_capabilities()
  for npc in (33,57):
   self.assertEqual((POLICY[npc]['map'],POLICY[npc]['menu_type'],POLICY[npc]['server_type']),('057',2,2))
   self.assertEqual(set(caps[str(npc)]['purchase_profiles'])&{'201','875','5910'},{'201','875'})
  self.assertIsNone(ordinary_purchase_profile(5910))

 def test_319_exact_original_current_configuration_and_profile_isolation(self):
  p=ordinary_purchase_profile(319)
  original=json.loads((ROOT/'docs/evidence/t822-option-upgrade-source.json').read_text())
  row=next(r['fields']for r in original['item_rows']if r['item']==319)
  observed=json.loads((ROOT/p['current_configuration_evidence']).read_text())
  current=dict(zip(observed['fields'],observed['rows'][0]))
  self.assertTrue(observed['complete'] and observed['console_logged_out'])
  for field,value in p['configuration'].items():
   self.assertEqual(value,int(row[field]));self.assertEqual(value,current[field])
  self.assertEqual(hashlib.sha256((ROOT/p['current_configuration_evidence']).read_bytes()).hexdigest(),p['current_configuration_sha256'])
  self.assertEqual((p['item'],p['max_count'],p['generation']),(319,999,'ordinary-zero-v1'))
  self.assertEqual(p['configuration']['equip_type'],2)
  self.assertEqual(ordinary_purchase_profile(311)['configuration']['equip_type'],1)
  self.assertEqual(shop_capabilities()['77']['purchase_profiles']['319']['profile_id'],'ordinary-319-v1')

 def test_311_original_current_configuration_and_zero_generation_evidence(self):
  p=ordinary_purchase_profile(311)
  original=json.loads((ROOT/'docs/evidence/t804-random-enchant-source.json').read_text())
  observed=json.loads((ROOT/p['current_configuration_evidence']).read_text())
  self.assertTrue(observed['complete'] and observed['console_logged_out'])
  row=dict(zip(observed['fields'],observed['rows'][0]))
  self.assertEqual(p['configuration'],original['material_configuration'])
  for field,value in p['configuration'].items():self.assertEqual(row[field],value)
  self.assertEqual((p['item'],p['max_count'],p['generation']),(311,999,'ordinary-zero-v1'))
  for path,key in [(p['current_configuration_evidence'],'current_configuration_sha256'),('docs/evidence/t804-zero-price-source.json','generation_evidence_sha256')]:
   self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),p[key])
  self.assertEqual((POLICY[77]['map'],POLICY[77]['menu_type'],POLICY[77]['server_type']),('057',2,2))
  self.assertEqual(shop_capabilities()['77']['purchase_profiles']['311']['profile_id'],'ordinary-311-v1')

class Production(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):await old.ShopPurchaseIntegration.asyncSetUp(self)
 async def asyncTearDown(self):await old.ShopPurchaseIntegration.asyncTearDown(self)
 async def run_purchase(self,item,npc):
  self.b.world['map']='057';self.b.world['entities']['5:7']['resource']=npc
  self.b.world['player']['gold']=10000000
  self.b.reset_shop_entry();self.b.shop_session.request('selected',7,npc)
  # Deliberately a nonstatic quote: fresh9C, not original price, drives debit.
  await self.b.on_packet(b'\x9c\x07\0\x64\1'+struct.pack('<BII',2,item,731),100)
  obj=copy.deepcopy(self.obj);obj.update(expected_resource=npc,revision=1,expected=dict(kind=2,resource=item,base_price=731,tax_ratio=100,quantity=1,total=731,profile_id=f'ordinary-{item}-v1'))
  result=await self.b.api_post('/api/shop/buy',obj)
  self.assertEqual(result['status'],'pending');self.assertEqual(self.sent,[bytes.fromhex('9d076401000100')])
  self.assertEqual(self.b.world['player']['gold'],10000000)
  await self.b.on_packet(bytes([0x85,0,1])+struct.pack('<HHBBIBB',item,1,0,0,0,0,0),101)
  self.assertEqual(self.b.world['shop_operation']['status'],'pending')
  await self.b.on_packet(struct.pack('<BI',0xbe,10000000-731),102)
  op=self.b.world['shop_operation'];self.assertEqual(op['status'],'confirmed');self.assertTrue(op['inventory_observed'] and op['gold_observed'])
  self.assertEqual(self.b.world['inventory']['pocket']['0']['item'],item)
 async def test_201_nonstack_fresh_quote_and_both_receipts(self):await self.run_purchase(201,33)
 async def test_875_material_fresh_quote_and_both_receipts(self):await self.run_purchase(875,57)
 async def test_311_actual_provider_positive_fresh_quote(self):await self.run_purchase(311,77)
 async def test_319_actual_provider_positive_fresh_quote(self):await self.run_purchase(319,77)

 async def test_current_non_auth_catalog_is_captured_for_price_proof(self):
  self.b.world['map']='057';self.b.world['entities']['5:7']['resource']=77
  self.b.reset_shop_entry();self.b.shop_session.request('catalog-proof',7,77)
  packet=b'\x9c\x07\0\x64\1'+struct.pack('<BII',2,311,0)
  with tempfile.TemporaryDirectory() as folder, patch('standalone.RUNTIME',Path(folder)):
   self.b.capture_packets=True
   try:await self.b.on_packet(packet,100)
   finally:self.b.capture_packets=False
   rows=[json.loads(line)for line in (Path(folder)/'transition-packets.ndjson').read_text().splitlines()]
   self.assertEqual(rows,[dict(epoch=1,received_ms=100,data=packet.hex())])
  self.assertEqual(self.b.shop_session.view()['catalog']['items'][0]['base_price'],0)

if __name__=='__main__':unittest.main()
