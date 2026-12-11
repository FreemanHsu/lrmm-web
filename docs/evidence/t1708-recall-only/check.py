"""T1708 synthetic023 recall-only integration; no actual reentry/recall claim."""
from pathlib import Path
import sys,importlib.util,inspect,struct,json,unittest,ast
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'tests/unit'),str(R/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
# Reuse frozen synthetic fixture and production lifecycle/owner seed. Not an auth proof.
fx=load('t1708_fixture_base',R/'var/t1635/fixture.py')
g=load('fireball_growth_assets',D/'fireball_growth_assets.py')
l=load('fireball_growth_motion_ledger',D/'fireball_growth_motion_ledger.py')
f=load('fireball_growth_once',D/'fireball_growth_once.py')
fx.growth=g;fx.ledger=l
source=inspect.getsource(fx.prepared_fixture)
source=source.replace("raw[1:3]=b'\\x00\\x00';", "raw[1:3]=b'\\x00\\x00';struct.pack_into('<H',raw,83,hp);")
source=source.replace('def prepared_fixture():','def prepared_fixture(hp=180):')
source=source.replace(' f.life=fixture.PetLifecycle', " f.s['world']['map']='023'\n for row in f.rows:\n  if row['data'].startswith('66'):\n   wire=bytearray.fromhex(row['data']);struct.pack_into('<H',wire,21,23);row['data']=wire.hex()\n f.life=fixture.PetLifecycle")
exec(compile(source,'synthetic023_prepared_fixture','exec'),fx.__dict__)

def setup(hp=180):
 fixture,entry=fx.prepared_fixture(hp)
 motion=l.MotionLedger(fixture.s,fixture.rows,fixture.events,prepared_active=True,map_id='023',recall_only=True)
 assets=g.GrowthAssets(fixture.s,fixture.rows,fixture.events,entry_check=entry,motion_check=motion.check,prepared_active=True,map_id='023',recall_only=True)
 return fixture,motion,assets

def recall(fixture,motion,assets,body):
 before=deepcopy(fixture.s)
 # Real two checks on same source, no synthetic ACK until after dispatch evidence.
 assets.prewrite('recall',before,body,fixture.rows,fixture.events)
 assets.prewrite('recall',before,body,fixture.rows,fixture.events)
 tracker=fx.PetRecall(body['request_id'],0,fixture.life);reply={**tracker.public(),'status':'pending'}
 p=before['world']['pets']['0:0'];raw=bytearray.fromhex(p['origin']['record_hex']);raw[:2]=b'\x01\x01'
 struct.pack_into('<14H',raw,62,*p['stats']);raw[100]=p['synergy']
 fixture.send(0x8c)
 for wire in (b'\x53\x00',b'\x8e\x00\x01'+bytes(12),b'\x67'+raw):status=fixture.add(wire,tracker)
 fixture.s['world']['pet_operation']={**tracker.public(),'status':status}
 motion.register('recall',before,body,reply,http_status=200)
 return reply

class Tests(unittest.TestCase):
 def test_real_modules_flow_recall_only_without_candidate_or_summon(self):
  fixture,motion,assets=setup();records=[];calls=[]
  class Page:
   def locator(self,selector):
    assert selector in ('#pet-recall-source','#pet-recall-preview')
    return SimpleNamespace(select_option=lambda v:calls.append(('select',v)),text_content=lambda:'当前首空口袋槽 1')
   def evaluate(self,*a):raise AssertionError('Recall-only must never inspect attack geometry')
  class Session:
   page=Page();report={'requests':[]}
   def state(self):return deepcopy(fixture.s)
   def save(self):pass
   def panel(self,p):assert p=='pets';calls.append(('panel',p))
   def click(self,selector,path,expected,**kw):
    assert selector=='#pet-recall-confirm' and path==f.RECALL
    body=dict(deepcopy(expected),request_id='synthetic-recall-only')
    reply=recall(fixture,motion,assets,body)
    self.report['requests'].append(dict(path=path,body=body,http_status=200))
    return reply
  x=Session()
  hooks=SimpleNamespace(check=lambda stage,b,a,body:assets.check(stage,b,a,body,fixture.rows,fixture.events),
    rows=lambda s:fixture.rows,events=lambda s:fixture.events,clock=lambda:fixture.t,wait_idle=lambda:calls.append(('idle',)),settle=lambda *a:(_ for _ in ()).throw(AssertionError('No settlement')))
  with patch.object(f,'ROOT_REVIEWED',True),patch.object(f.OwnedSession,'snapshot',lambda x,label,s:records.append((label,deepcopy(s)))):
   result=f.run_growth_once(x,hooks=hooks,enabled=True,prepared_active=True,map_id='023',recall_only=True)
  self.assertEqual([v['path']for v in x.report['requests']],[f.RECALL]);self.assertEqual(result['attack_count'],0)
  self.assertNotIn('summon',result);self.assertNotIn('attack',result);self.assertNotIn('candidate_geometry',result)
  self.assertIsNone(assets.summon);self.assertIsNone(assets.attack);self.assertEqual(set(motion._registered),{'recall'})
  self.assertEqual(fixture.s['world']['pets']['1:1']['hp'],180)
  self.assertEqual(result['status'],'business_segment_observed');self.assertFalse(result['persistence_verified'])
  self.assertTrue(any('ui_prepare' in name for name,_ in records))
 def test_natural_BD_and_stale_body_rejected_no_mask(self):
  fixture,motion,assets=setup();before=deepcopy(fixture.s)
  assets.check('fresh',before,before,None,fixture.rows,fixture.events)
  old=dict(epoch=before['epoch'],active_slot=0,expected_source=deepcopy(before['world']['pets']['0:0']))
  fixture.add(b'\xbd\x00\x0a\xb6\x00')
  proof=assets.check('recall_eligibility',before,fixture.s,None,fixture.rows,fixture.events)
  self.assertTrue(proof['full_assets_verified']);self.assertEqual(fixture.s['world']['pets']['0:0']['hp'],182)
  with self.assertRaisesRegex(AssertionError,'Current full pet prewrite'):assets.prewrite('recall',fixture.s,old,fixture.rows,fixture.events)
  self.assertEqual(motion._registered,{})
 def test_nonrecall_stages_register_and_actual_write_rejected(self):
  fixture,motion,assets=setup();s=deepcopy(fixture.s)
  for stage in ('before_summon','summon_prewrite','summon','before_attack','attack_prewrite','attack_observation','settled'):
   with self.subTest(stage=stage):
    with self.assertRaisesRegex(AssertionError,'Recall-only'):assets.check(stage,s,s,{},fixture.rows,fixture.events)
    with self.assertRaisesRegex(AssertionError,'Recall-only'):motion.check(stage,s,s,{},fixture.rows,fixture.events)
  for kind in ('summon','attack'):
   with self.assertRaisesRegex(AssertionError,'Recall-only'):motion.register(kind,s,{'epoch':s['epoch']},{},http_status=200)
   with self.assertRaisesRegex(AssertionError,'Recall-only'):assets.prewrite(kind,s,{},fixture.rows,fixture.events)
  fixture.send(0x7a)
  with self.assertRaises(AssertionError):assets.check('recall_eligibility',s,fixture.s,None,fixture.rows,fixture.events)
 def test_scope_closed_and_default_prepared023_still_rejected(self):
  fixture,_,_=setup();s=fixture.s
  for hp in (180,181,182):
   v=deepcopy(s);v['world']['pets']['0:0']['hp']=hp;v['world']['pets']['0:0']['stats'][10]=hp
   self.assertIs(f.fresh_scope(v,prepared_active=True,map_id='023',recall_only=True),v)
  for bad in (True,179,183,180.0):
   v=deepcopy(s);v['world']['pets']['0:0']['hp']=bad
   with self.assertRaises(AssertionError):f.fresh_scope(v,prepared_active=True,map_id='023',recall_only=True)
  for opts in ({'prepared_active':False,'map_id':'023','recall_only':True},{'prepared_active':True,'map_id':'003','recall_only':True},{'prepared_active':True,'map_id':'023','recall_only':1},{'prepared_active':True,'map_id':'023'}):
   with self.subTest(opts=opts):
    with self.assertRaises(AssertionError):f.fresh_scope(s,**opts)
    with self.assertRaises(AssertionError):g.GrowthAssets(s,fixture.rows,fixture.events,entry_check=lambda *a:None,motion_check=lambda *a:None,**opts)
  for field,value in [('level',21),('variant',1),('resource',209)]:
   v=deepcopy(s);v['world']['pets']['0:0'][field]=value
   with self.assertRaises(AssertionError):f.fresh_scope(v,prepared_active=True,map_id='023',recall_only=True)
 def test_health_inventory_and_complete_without_recall_fail(self):
  for mutation in ('gp','timer','pet','mp'):
   fixture,motion,assets=setup();before=deepcopy(fixture.s);after=deepcopy(before)
   if mutation=='gp':after['world']['player']['gold']+=1
   elif mutation=='timer':next(v for v in after['world']['inventory']['pocket'].values()if v['item']==8326)['duration']-=1
   elif mutation=='pet':after['world']['pets']['1:0']['hp']-=1
   else:after['world']['pets']['0:0']['stats'][11]-=1
   with self.assertRaises(AssertionError):assets.check('recall_eligibility',before,after,None,fixture.rows,fixture.events)
  fixture,motion,assets=setup()
  with self.assertRaises(AssertionError):assets.check('complete',fixture.s,fixture.s,None,fixture.rows,fixture.events)
  fixture.add(b'\xbd\x00\x0a\xb3\x00')
  with self.assertRaises(AssertionError):assets.check('recall_eligibility',assets.initial,fixture.s,None,fixture.rows,fixture.events)
 def test_old_real_archives_default_replay(self):
  import test_fireball_growth_actual_replay as replay
  replay.GrowthAssets=g.GrowthAssets;replay.MotionLedger=l.MotionLedger
  oldg=load('t1708_original_assets',R/'tests/browser/fireball_growth_assets.py')
  oldl=load('t1708_original_ledger',R/'tests/browser/fireball_growth_motion_ledger.py')
  for folder,prepared in [('t1641-normal-active-recall',True),('t1647-first-slot2-growth',False)]:
   replay.GrowthAssets=oldg.GrowthAssets;replay.MotionLedger=oldl.MotionLedger
   baseline=replay.replay(folder,prepared)
   replay.GrowthAssets=g.GrowthAssets;replay.MotionLedger=l.MotionLedger
   case=replay.replay(folder,prepared)
   self.assertTrue(all(p['full_assets_verified'] and p['motion']['full_motion_verified']for p in case.proofs))
   self.assertFalse(case.assets.recall_only);self.assertFalse(case.motion.recall_only)
   self.assertEqual(case.proofs,baseline.proofs)
   self.assertEqual(case.assets.reference,baseline.assets.reference)
if __name__=='__main__':unittest.main(verbosity=2)
