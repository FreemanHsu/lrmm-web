"""Finite actual evidence + synthetic three-source budget bridge, no live IO."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'var/t1417'))
import partial_assets_budget_bridge as p
spec=importlib.util.spec_from_file_location('old1413_fixtures',ROOT/'var/t1413/check.py');fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
from pet_lifecycle import PetLifecycle
class Checks(unittest.TestCase):
 def test_existing_T616_direct_actual_byte61(self):
  proof=json.loads((ROOT/'docs/evidence/t616-root-verification-01.json').read_text());d=ROOT/'docs/evidence/t616-pet-preparation-actual01';raw=(d/'report.json').read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),proof['report_sha256']);r=json.loads(raw)
  a=next(v['state']for v in r['steps']if v['step']=='before_resync')['world']['pets']['0:0'];b=next(v['state']for v in r['steps']if v['step']=='before_owned_cleanup')['world']['pets']['0:0']
  self.assertEqual((a['origin']['storage'],b['origin']['storage'],a['budget'],b['budget'],bytes.fromhex(a['origin']['record_hex'])[61],bytes.fromhex(b['origin']['record_hex'])[61]),(1,0,3,0,3,0))
  self.assertEqual(proof['raw_record_differences'],[61,96,97]);self.assertEqual(proof['original_report_status'],'failed')
 def test_actual864_bridge_and_wrong_values(self):
  old=p.load_reference()['before']['world']['pets']['0:0'];r=json.loads((ROOT/'var/t1411-resume_pets01/report.json').read_text());new=next(v['state']for v in r['steps']if v['step']=='fresh_complete')['world']['pets']['0:0']
  e=p.inherited_budget_bridge(old,new);self.assertEqual((e['before'],e['after']),(3,0));self.assertIsNone(p.inherited_budget_bridge(new,new))
  for a,b in ((dict(old,budget=4),new),(old,dict(new,budget=1)),(new,dict(new,budget=3)),(dict(old,resource=208),dict(new,resource=208))):
   with self.assertRaises(AssertionError):p.inherited_budget_bridge(a,b)
 def test_original_three_active_mode_exact_bridge(self):
  _,before,rows=fixture.three();after,newrows=fixture.newentry(before,rows)
  for row in newrows:
   b=bytearray.fromhex(row['data'])
   if b[0]==0x67 and b[1]==0:b[62]=0;row['data']=b.hex()
  life=PetLifecycle(after['epoch'])
  for i,row in enumerate(p.base.preparation_frames(newrows,after['epoch'],after['world']['player']['entity_id']),1):life.apply(bytes.fromhex(row['data']),after['epoch'],i)
  after['world']['pets']=p.base._rows(life.snapshot()['records']);after['world']['pet_roster_revision']=life.snapshot()['revision']
  out=p.compare_entries(before,after,rows,newrows,intervals=fixture.WINDOWS)
  self.assertEqual([e['active_slot']for e in out['budget_bridges']],[0,1,2]);self.assertEqual(len(out['pet_vitals']),3)
  self.assertFalse(out['vital_rollback_resolved'])
 def test_next_baseline_not_rebound_to_original862(self):
  # Direct generic time gate: root, not this helper, binds the latest audited
  # report interval; fixed862 compare_partial_fresh remains separately pinned.
  current=dict(bridge_ms=2332229100.680041+10000)
  intervals=[dict(start='2026-12-10T12:42:08.156809+00:00',end='2026-12-10T12:42:15+00:00',source='actual864 reviewed online'),dict(start='2026-12-10T12:43:00+00:00',end='2026-12-10T12:43:05+00:00',source='synthetic next')]
  p._partial_time(current,intervals,p.interval_budget(intervals),dict(utc=intervals[1]['start'],monotonic_ms=current['bridge_ms']-5000),dict(utc=intervals[1]['end'],monotonic_ms=current['bridge_ms']))
if __name__=='__main__':unittest.main(verbosity=2)
