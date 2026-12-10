"""AST and isolated snapshot method only; never imports root wrapper/attest."""
import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
P=Path(__file__).resolve().parent;ROOT=P.parents[1]
src=(ROOT/'var/t1433_single7.py').read_text();tree=ast.parse(src)
assert src==(P/'root-wrapper-reviewed.py').read_text()
method=next(n for n in ast.walk(tree)if isinstance(n,ast.FunctionDef)and n.name=='snapshot')
code=ast.get_source_segment(src,method)
assert code.index("AuthBase.snapshot(self,label+'_candidate_unvalidated',s)")<code.index('self.exact(s)')<code.index('proof=(allocation_proof')
assert 'COUNTER_EXTRA'in src and 'DYE_EXTRA'in src and "'tests/unit/test_single7_assets.py'"in src
assert 'Parent=old.build_session(runtime,lease);AuthBase=Parent.__bases__[0]'in src
assert 'return AuthBase.prewrite(self,path,body,s,dispatch=dispatch)'in src
assert 'self.exact(s);require' in src and "self.asset_gate(s,('dispatch_'if dispatch else'arm_')+path)" in src
assert "single7_server_effect_end_verified"in src and "5 in s['world']['skill_effects']['known_absent']"in src
assert 'continued=True;return route.continue_'in src and 'if not continued:self.allocate_before,self.cast_before=before'in src
class Recorder:
 @staticmethod
 def snapshot(o,label,state):o.saved.append((label,deepcopy(state)));return state
ns=dict(AuthBase=Recorder,deepcopy=deepcopy)
def require(ok,message):
 if not ok:raise AssertionError(message)
ns['require']=require
exec(compile(ast.Module(body=[method],type_ignores=[]),'isolated_snapshot','exec'),ns)
results=[]
for label in ('single7_allocation_result','single7_cast_result'):
 for failure in (True,False):
  body={'request_id':'pure-probe'};state={'epoch':100,'world':{'pure_probe':True}}
  own=SimpleNamespace(saved=[],state=lambda:state,exact=lambda s:None,allocate_before={},cast_before={},allocation_receipt=None if label.endswith('allocation_result')else{},cast_receipt=None,assets=SimpleNamespace(),report={'requests':[{'path':'/api/skills/allocate'if label.endswith('allocation_result')else'/api/skill/self-effect','body':body}]},rows=lambda:[],asset_gate=lambda s,l:None)
  def proof(*a):
   if failure:raise AssertionError('Synthetic proof failure')
   return {'receipt':'synthetic'}
  ns['allocation_proof']=ns['cast_proof']=proof
  if failure:
   try:ns['snapshot'](own,label,state)
   except AssertionError:pass
   else:raise AssertionError('Missing failure')
   assert [n for n,_ in own.saved]==[label+'_candidate_unvalidated']
  else:
   ns['snapshot'](own,label,state);assert [n for n,_ in own.saved]==[label+'_candidate_unvalidated',label]
  results.append(dict(label=label,proof_failure=failure,saved=[n for n,_ in own.saved]))
paths=['var/t1433_single7.py','var/t1422_learning.py','var/t1060_root_runner.py','tests/browser/live_owned_session.py']
(P/'root-checks.json').write_text(json.dumps(dict(status='finite_static_interfaces_and_snapshot_order_verified',wrapper_imported=False,actual_game_action=False,checks=results,sources={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}),indent=2)+'\n')
print(json.dumps(dict(snapshot_cases=len(results),status='passed',wrapper_imported=False)))
