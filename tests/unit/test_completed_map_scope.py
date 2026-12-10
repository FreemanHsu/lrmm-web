"""Actual903 baseline and explicitly synthetic future003, without a var reference loader."""
from pathlib import Path
from copy import deepcopy
import gzip,importlib.util,json,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import completed_owner_pet_assets as m
import owner_pet_positive_assets as same
import owner_pet_asset_scope as scope
D=ROOT/'docs/evidence/t1582-normal-gate003'
def read(name):return gzip.decompress((D/('var__t1582-exit01__'+name+'.gz')).read_bytes()).decode()
REPORT=json.loads(read('report.json'));ROWS=[json.loads(q)for q in read('packets.ndjson').splitlines()]
LAST=next(q['state']for q in REPORT['steps']if q['step']=='root_failed_current')
prior=json.loads(gzip.decompress((ROOT/'docs/evidence/t1542-completed-position-actual01/artifacts/var__t1542-completed01__report.json.gz').read_bytes()))
RECEIPT=next(q['state']['world']['skill_operation']for q in prior['steps']if q['step']=='completed_before_close')
spec=importlib.util.spec_from_file_location('completed003_fixture',ROOT/'tests/unit/test_completed_member_move_reentry.py');fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
fixture.REPORT=REPORT;fixture.ROWS=ROWS;fixture.FRESH=LAST

def kwargs():return dict(previous=deepcopy(LAST),previous_rows=deepcopy(ROWS),tail_end_ms=REPORT['clock_end']['monotonic_ms'],previous_interval=dict(start=REPORT['clock_start']['utc'],end=REPORT['clock_end']['utc'],source='actual902_903_gate'),receipt=deepcopy(RECEIPT))
def future():return fixture.entry(LAST,epoch=9100,target=[25,184])

class CompletedMapScopeTests(unittest.TestCase):
 def test_actual003_and_unknown_maps(self):
  self.assertEqual(scope.scope(LAST),LAST['world'])
  for map_id in ('004','0030',3,None):
   s=deepcopy(LAST);s['world']['map']=map_id
   with self.subTest(map=map_id),self.assertRaises(AssertionError):scope.scope(s)
 def test_full_synthetic003_bridge_keeps_actual_remote_tail(self):
  kw=kwargs();f,rr,start,end=future();saved=deepcopy((kw,f,rr));obj=m.CompletedOwnerPetAssets(**kw)
  proof=obj.bridge(f,rr,current_start=start,current_fresh=end);obj.observe(f,rr,requests=fixture.auth(f['epoch']))
  self.assertTrue(proof['full_assets_verified']);self.assertFalse(proof['persistence_verified']);self.assertFalse(proof['vital_rollback_resolved'])
  self.assertEqual(proof['old_tail']['raw'],[ROWS[-1]]);self.assertEqual(proof['old_tail']['events'][0]['kind'],'remote_monster_entry');self.assertEqual((kw,f,rr),saved)
 def test_raw_map_and_inventory_changes_reject(self):
  f,rr,start,end=future();f['world']['map']='057'
  with self.assertRaisesRegex(AssertionError,'Original map'):scope.entry_proof(f,rr)
  f,rr,start,end=future();f['world']['inventory']['pocket']['1']['count']-=1
  with self.assertRaises(AssertionError):m.CompletedOwnerPetAssets(**kwargs()).bridge(f,rr,current_start=start,current_fresh=end)
 def test_default_cast_scope_and_completed_cast_are_closed(self):
  f,rr,_,_=future()
  with self.assertRaises(AssertionError):same.OwnerPetPositiveAssets(f,rr,skill=7,level=5)
  obj=same.OwnerPetPositiveAssets(f,rr,skill=7,level=5,completed=True);obj.cast={}
  with self.assertRaisesRegex(AssertionError,'Completed mode cannot'):obj.observe(f,rr)
 def test_actual905_known_remote_motion_tail_preserves_self_assets(self):
  d=ROOT/'docs/evidence/t1587-zero-attack-fresh-boundary'
  report=json.loads(gzip.decompress((d/'var__t1587-pair01__report.json.gz').read_bytes()))
  rows=[json.loads(q)for q in gzip.decompress((d/'var__t1587-pair01__packets.ndjson.gz').read_bytes()).splitlines()]
  last=next(q['state']for q in report['steps']if q['step']=='root_failed_current');saved=deepcopy((last,rows))
  proof=m._tail(last,rows,report['clock_end']['monotonic_ms'])
  self.assertEqual(proof['raw'],[rows[-1]]);self.assertEqual(proof['owner'],last['world']['player']);self.assertEqual(proof['pets'],last['world']['pets'])
  self.assertEqual(proof['remote_entities']['4:50']['target'],[26,197]);self.assertTrue(proof['remote_visibility_only']);self.assertFalse(proof['complete_public_snapshot_after_tail']);self.assertEqual((last,rows),saved)
  for bad in ('75'+rows[-1]['data'][2:],rows[-1]['data'][:-2]):
   mutated=deepcopy(rows);mutated[-1]['data']=bad
   with self.assertRaises(AssertionError):m._tail(last,mutated,report['clock_end']['monotonic_ms'])
 def test_current_context_and_nonvital_guards_remain(self):
  for k,v in [('ready',False),('connected',False),('epoch',True),('pending',{})]:
   s=deepcopy(LAST);s[k]=v
   with self.subTest(field=k),self.assertRaises(AssertionError):scope.scope(s)
  f,rr,start,end=future();f['world']['player']['gold']-=1
  with self.assertRaises(AssertionError):m.CompletedOwnerPetAssets(**kwargs()).bridge(f,rr,current_start=start,current_fresh=end)

if __name__=='__main__':unittest.main()
