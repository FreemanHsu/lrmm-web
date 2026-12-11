"""Original actual942 read-only replay + finite synthetic BC gate counterexamples."""
from pathlib import Path
from copy import deepcopy
import ast,hashlib,importlib.util,json,sys,unittest
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
candidate=load('t1715_candidate',D/'fireball_growth_assets.py')
original=load('t1715_executed',D/'fireball_growth_assets.executed.py')
base=load('t1715_bridge',R/'var/t1707/reentry_assets.py')
continuation=load('t1715_entry_after',R/'var/t1713/entry_after_fresh.py')
import fireball_growth_motion_ledger as ledger
from pet_control import parse_pet_control
r=json.loads((R/'var/t1711-growth01/report.json').read_text())
rows=[json.loads(x)for x in (R/'var/t1711-growth01/packets.ndjson').read_text().splitlines()]
events=json.loads((R/'var/t1711-growth01/growth-safe-events.json').read_text())
states={x['step']:x['state']for x in r['steps']}
fresh=states['fresh_entry'];initial=states['growth_cycle_0_fresh_candidate_unvalidated'];after=states['growth_cycle_0_recall_candidate_unvalidated'];last=states['root_failed_current_candidate_unvalidated']
operation=r['growth_cycles'][0]['recall'];body=operation['body']
request=next(q for q in r['requests']if q['path']=='/api/pets/recall');dispatch=r['dispatch_business'][0]
assert request['body']==body==dispatch['body'] and request['http_status']==200
assert r['status']=='failed' and r['failure']['message']=='Recall-only active208 changes require natural BD'
assert hashlib.sha256((R/'var/t1711-growth01/packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']

def replay(module):
 bridge=base.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
 entry=continuation.entry_after_fresh(fresh,rows,initial,rows)
 motion=ledger.MotionLedger(initial,rows,events,prepared_active=True,map_id='023',recall_only=True)
 def entry_check(s,rs):
  assert candidate.equal(s,initial)and candidate.equal(rs,rows)
  return continuation.entry_after_fresh(fresh,rows,s,rs)
 assets=module.GrowthAssets(initial,rows,events,entry_check=entry_check,motion_check=motion.check,prepared_active=True,map_id='023',recall_only=True)
 proofs=[]
 for stage,state,prior in [('fresh',initial,initial),('recall_eligibility',states['local_recall_idle_candidate'],initial),('recall_eligibility',states['growth_cycle_0_before_recall_observation_candidate_unvalidated'],initial),('before_recall',operation['before'],operation['before'])]:
  wanted={k:v for k,v in body.items()if k!='request_id'} if stage=='before_recall' else None
  proofs.append(assets.check(stage,prior,state,wanted,rows,events))
 for item in r['business_prewrite_checks']:
  proofs.append(assets.prewrite('recall',item['before'],item['body'],rows,events))
 motion.register('recall',dispatch['before'],body,operation['reply'],http_status=request['http_status'])
 proofs.append(assets.check('recall',operation['before'],after,body,rows,events))
 proofs.append(assets.check('complete',initial,last,None,rows,events))
 return assets,motion,dict(actual=True,corrected_helper_only=True,original_run_status=r['status'],bridge=bridge,entry=entry,proofs=proofs,recall=assets.recall,
  tail=[q for q in rows if q['received_ms']>last['bridge_ms']],final=last,original_report_rewritten=False,persistence_verified=False)

# Extract exact candidate branch, not a rewritten parallel BC classifier.
node=next(n for n in ast.walk(ast.parse((D/'fireball_growth_assets.py').read_text()))if isinstance(n,ast.If)and ast.unparse(n.test)=='self.recall_only' and any(isinstance(q,ast.Name)and q.id=='recall_bc_count'for q in ast.walk(n)))
fn=ast.FunctionDef(name='gate',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=x)for x in ('self','logical','recall')],kwonlyargs=[],kw_defaults=[],defaults=[]),body=node.body,decorator_list=[])
ns=dict(require=candidate.require,equal=candidate.equal,parse_pet_control=parse_pet_control)
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'exact candidate recall-only gate','exec'),ns)
class Tests(unittest.TestCase):
 def test_original_actual_failure_retained(self):
  with self.assertRaisesRegex(AssertionError,'Recall-only active208 changes require natural BD'):replay(original)
  (D/'original-reproduction.json').write_text(json.dumps(dict(original_status=r['status'],error=r['failure']['message'],actual_recall_http=200,recall_replayed=False,report_sha256=hashlib.sha256((R/'var/t1711-growth01/report.json').read_bytes()).hexdigest()),indent=2)+'\n')
 def test_actual_corrected_fullchain(self):
  a,m,p=replay(candidate)
  self.assertTrue(all(q['full_assets_verified'] and q['motion']['full_motion_verified']for q in p['proofs']))
  self.assertEqual(set(m._registered),{'recall'});self.assertIsNone(a.summon);self.assertIsNone(a.attack)
  self.assertEqual(a.recall['proof']['receipt']['status'],'confirmed')
  self.assertEqual(last['world']['pets']['1:1']['hp'],182);self.assertEqual(last['world']['pets']['1:1']['experience'],'75069')
  self.assertEqual(set(last['world']['pets']),{f'1:{i}'for i in range(6)})
  # Full proof for pre-change stages remains byte-equivalent to actual recorded results.
  self.assertEqual(p['proofs'][:4],[q['proof']for q in r['root_growth_checks']])
  (D/'actual-corrected-proof.json').write_text(json.dumps(p,indent=2)+'\n')
 def test_default_actual_proofs_unchanged(self):
  sys.path.insert(0,str(R/'tests/unit'))
  import test_fireball_growth_actual_replay as old
  for folder,prepared in [('t1641-normal-active-recall',True),('t1647-first-slot2-growth',False)]:
   old.GrowthAssets=original.GrowthAssets;baseline=old.replay(folder,prepared)
   old.GrowthAssets=candidate.GrowthAssets;changed=old.replay(folder,prepared)
   self.assertEqual(baseline.proofs,changed.proofs)
 def test_exact_gate_rejects_unbound_duplicate_changed_and_outside_BC(self):
  a,m,p=replay(candidate);frame=deepcopy(a.recall['proof']['raw']);bc=next(q for q in frame if q['data'].startswith('bc00'))
  values=parse_pet_control(bytes.fromhex(bc['data']));self.assertEqual(list(values['stats']),body['expected_source']['stats']);self.assertEqual(values['synergy'],body['expected_source']['synergy'])
  logical=candidate.c.logical_rows(candidate.c.prefix(last,rows));ns['gate'](a,logical,a.recall)
  cases=[]
  for kind in ('unbound','duplicate','stat','synergy','before','after','after_removal'):
   proof=deepcopy(a.recall);ls=deepcopy(logical);target=next(q for q in ls if q==bc);rawtarget=next(q for q in proof['proof']['raw']if q==bc)
   if kind=='unbound':proof=None
   elif kind=='duplicate':
    added=deepcopy(bc);added['received_ms']+=.001;ls.insert(ls.index(target)+1,added);proof['proof']['raw'].insert(proof['proof']['raw'].index(rawtarget)+1,deepcopy(added))
   elif kind in ('stat','synergy'):
    b=bytearray.fromhex(bc['data']);b[2 if kind=='stat'else 30]^=1;target['data']=rawtarget['data']=b.hex()
   elif kind in ('before','after'):
    t=proof['before']['bridge_ms'] if kind=='before'else proof['after']['bridge_ms']+.001;target['received_ms']=rawtarget['received_ms']=t
   else:
    proof['proof']['raw'].remove(rawtarget);i=next(i for i,q in enumerate(proof['proof']['raw'])if q['data']=='5300');proof['proof']['raw'].insert(i+1,rawtarget)
   with self.subTest(kind=kind):
    with self.assertRaises(AssertionError):ns['gate'](a,ls,proof)
   cases.append(kind)
  (D/'gate-negatives.json').write_text(json.dumps(dict(synthetic_mutations_of_actual_gate_inputs=True,cases=cases,actual_bc=bc,full14stats=list(values['stats']),synergy=values['synergy']),indent=2)+'\n')
if __name__=='__main__':unittest.main(verbosity=2)
