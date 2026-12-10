"""Offline predecessor and frozen helper checks. Never imports candidate wrapper."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys,unittest
R=Path(__file__).resolve().parents[2];P=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('t1489_predecessor',P/'predecessor.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
reference=m.load_reference()
class Checks(unittest.TestCase):
 def test_actual882_constructor_unmodified_and_tail_separate(self):
  r=reference['report'];c=reference['constructor'];last=next(x['state']for x in r['steps']if x['step']=='root_failed_current')
  self.assertEqual(c['previous'],last);self.assertEqual(c['previous']['world']['pets']['0:0']['stats'][10],13196)
  self.assertEqual(reference['tail']['pets']['0:0']['stats'][10],13206);self.assertEqual(len(c['previous_rows']),70)
  self.assertEqual(c['receipt']['epoch'],880);self.assertEqual(c['previous']['epoch'],882);self.assertEqual(c['previous']['world']['player']['stats'][11],915)
  self.assertEqual(c['tail_end_ms'],r['clock_end']['monotonic_ms']);self.assertEqual(c['previous_interval']['start'],r['observed_start_utc']);self.assertEqual(c['previous_interval']['end'],r['observed_end_utc'])
  self.assertFalse(reference['retained_owner_mp_gap']['full_cross_entry_assets_verified']);self.assertFalse(reference['retained_owner_mp_gap']['original880_cast_replay_permitted'])
 def test_bound_inputs_reject_semantic_substitution(self):
  original=m.read
  for name,path,change in [('rewritten_status','var/t1484-completed01/report.json',lambda d:d.update(status='passed')),('unreleased','var/t1484-lease01.json',lambda d:d.update(status='active')),('cross_entry_claim','var/t1486/audit.json',lambda d:d.update(full_cross_entry_assets_verified=True)),('altered_tail','var/t1484-completed01/root-audit.json',lambda d:d['tail']['owner']['stats'].__setitem__(11,900))]:
   def reader(p,path=path,change=change):
    d=original(p)
    if p==path:change(d)
    return d
   m.read=reader
   try:
    with self.subTest(case=name),self.assertRaises(AssertionError):m.load_reference()
   finally:m.read=original
  old=m.EVIDENCE_SHA;m.EVIDENCE_SHA=dict(old,**{'var/t1486/audit.json':'0'*64})
  try:
   with self.assertRaises(AssertionError):m.load_reference()
  finally:m.EVIDENCE_SHA=old
 def test_unchanged_helper_new66_915_passes_wrong899_rejects(self):
  sp=importlib.util.spec_from_file_location('t1489_fixture',R/'var/t1482/check.py');f=importlib.util.module_from_spec(sp);sp.loader.exec_module(f)
  c=deepcopy(reference['constructor']);old=deepcopy(c['previous']);old['world']['player']=deepcopy(reference['tail']['owner']);old['world']['pets']=deepcopy(reference['tail']['pets'])
  start=c['tail_end_ms']+60000
  good,rows=f.newentry(old,start,epoch=900,loss=1,wall_decrement=60)
  obj=f.m.CompletedOwnerPetAssets(**deepcopy(c));before=deepcopy((c,good,rows))
  proof=obj.bridge(good,rows,current_start=f.pair(start),current_fresh=f.pair(good['bridge_ms']+1))
  self.assertTrue(proof['full_assets_verified']);self.assertEqual((c,good,rows),before)
  badold=deepcopy(old);badold['world']['player']['stats'][11]=899
  bad,badrows=f.newentry(badold,start,epoch=900,loss=1,wall_decrement=60)
  with self.assertRaisesRegex(AssertionError,'New66 owner differs'):f.m.CompletedOwnerPetAssets(**deepcopy(c)).bridge(bad,badrows,current_start=f.pair(start),current_fresh=f.pair(bad['bridge_ms']+1))
 def test_wrapper_critical_methods_are_unchanged(self):
  original=ast.parse((R/'var/t1484_completed.py').read_text());candidate=ast.parse((P/'completed_wrapper.py').read_text())
  for name in ('state','prewrite','run_completed'):
   nodes=[next(n for n in ast.walk(t)if isinstance(n,ast.FunctionDef)and n.name==name)for t in(original,candidate)]
   self.assertEqual(ast.dump(nodes[0],include_attributes=False),ast.dump(nodes[1],include_attributes=False),name)
  self.assertEqual(hashlib.sha256((R/'var/t1482/completed_assets.py').read_bytes()).hexdigest(),'38713403ba07662f7d4a879b10941c1d0ef6baa897412d5c357d1199bef0df56')
if __name__=='__main__':unittest.main(verbosity=2)
