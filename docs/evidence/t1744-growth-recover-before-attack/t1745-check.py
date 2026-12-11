"""AST-only finite helper check: synthetic clocks/states, no browser/root import."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,json,hashlib
D=Path('var/t1745');src=(D/'flow-reviewed.py').read_text();tree=ast.parse(src)
def require(ok,msg):
 if not ok:raise AssertionError(msg)
ns={'deepcopy':deepcopy,'require':require}
node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='_recover_before_attack')
exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual helper AST>','exec'),ns)
def sample(hp=121,mp=60):return {'world':{'pets':{'0:0':{'hp':hp,'max_hp':196,'stats':[0]*10+[hp,mp,196,60]}}}}
def run(times,states,*,fail=False,extra_http=False):
 ticks=iter(times);current=[times[0]];actions=[];checks=[];records=[];ss=iter(states)
 def clock():current[0]=next(ticks);return current[0]
 def state():return next(ss)
 x=SimpleNamespace(report={'requests':[]},state=state,save=lambda:None,page=SimpleNamespace(wait_for_timeout=lambda ms:actions.append(('wait',ms))))
 def checked(stage,before,after):
  checks.append(stage)
  if extra_http:x.report['requests'].append({'synthetic':True})
  if fail:raise AssertionError('synthetic full proof rejection')
 out={}
 try:value=ns['_recover_before_attack'](x,SimpleNamespace(clock=clock),sample(),checked,lambda l,s:records.append(l),out);error=None
 except AssertionError as e:value=None;error=str(e)
 return dict(value=value,error=error,result=out,actions=actions,checks=checks,records=records,http_count=len(x.report['requests']),end=current[0])
results={}
r=run([0,0],[sample(196)]);assert r['value']is True and not r['actions'];results['already_full']=r
r=run([0,150001],[sample(196)]);assert r['value']is False and r['result']['passive_recovery_status']=='deadline_without_attack';results['late_ready_no_attack']=r
r=run([0,150000],[sample(196)]);assert r['value']is True;results['exact_inclusive_limit']=r
r=run([0,149500,150000],[sample(),sample()]);assert r['value']is False and r['actions']==[('wait',500)];results['not_full_timeout']=r
r=run([0],[sample()],fail=True);assert r['error']=='synthetic full proof rejection'and not r['actions'];results['proof_error_propagates']=r
r=run([0],[sample()],extra_http=True);assert r['error']=='Passive recovery must send zero HTTP intents';results['unexpected_request_rejected']=r
r=run([10,9],[sample()]);assert r['error']=='Passive recovery clock regressed';results['clock_regression']=r
r=run([450000,600001],[sample(196)]);assert r['value']is False
try:require(r['end']<570000,'Reserve final30seconds for normal cleanup')
except AssertionError as e:r['existing_root_recall_gate']=str(e)
else:raise AssertionError('Expected existing root prewrite rejection')
results['late_cycle_global_budget_boundary']=r
# New call remains behind fresh_scope validation forbidding recall_only+wounded.
run_node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run_growth_once')
assert "fresh_scope(initial,prepared_active=prepared_active,checkpoint=checkpoint,map_id=map_id,recall_only=recall_only,wounded023_growth=wounded023_growth)"in src
assert "ready_for_attack=(not wounded023_growth or _recover_before_attack"in src
assert "if not recall_only and ready_for_attack:"in src
exc=next(n for n in ast.walk(run_node)if isinstance(n,ast.ExceptHandler))
assert not any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='pet_action'for n in ast.walk(exc))
assert src.index('hooks.wait_idle()')>src.index('if not recall_only and ready_for_attack:')
result=dict(status='finite_ast_checks_passed',synthetic_only=True,source_sha256=hashlib.sha256(src.encode()).hexdigest(),helper_cases=results,default_and_recall_only_branch_static_verified=True,exception_has_no_business_cleanup=True,late_cycle_budget_risk_reproduced=True)
(D/'checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k!='helper_cases'},indent=2))
