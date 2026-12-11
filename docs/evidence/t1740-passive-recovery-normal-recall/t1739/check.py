"""Extract only passive-loop AST into synthetic memory harness; never import wrapper."""
import ast,hashlib,json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
p=R/'var/t1740/growth_root.py';t=ast.parse(p.read_text());run=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='run_growth')
a=next(i for i,n in enumerate(run.body)if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='wait_start'for v in n.targets))
z=next(i for i,n in enumerate(run.body)if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Subscript)and isinstance(n.targets[0].slice,ast.Constant)and n.targets[0].slice.value=='growth_cycles')
body=deepcopy(run.body[a:z]);code=compile(ast.fix_missing_locations(ast.Module(body=body,type_ignores=[])),str(p)+':passive_AST','exec')
def require(v,msg):
 if not v:raise AssertionError(msg)
def sample(hp,mp,*,valid=True):return {'world':{'pets':{'0:0':{'hp':hp,'max_hp':196,'stats':[0]*10+[hp,mp,196,60]}}},'valid':valid}
results=[]
def case(name,states,times,error=None):
 class X:
  def __init__(self):self.report={};self.n=-1;self.checked=[];self.snaps=[];self.waits=[];self.clockvalue=0;self.assets=SimpleNamespace(observe=self.observe)
  def state(self):self.n+=1;self.clockvalue=times[self.n];return states[self.n]
  def rows(self):return ('original_placeholder_readonly',)
  def observe(self,s,rows):self.checked.append(deepcopy(s));require(s['valid'],'synthetic raw validation rejection');return {'full_assets_verified':True}
  def save(self):pass
  def snapshot(self,label,s):self.snaps.append((label,deepcopy(s)))
  def wait_for_timeout(self,ms):self.waits.append(ms)
 x=X();ns=dict(x=x,p=x,cross=SimpleNamespace(clock=lambda:{'monotonic_ms':x.clockvalue}),deepcopy=deepcopy,require=require)
 caught=None
 try:exec(code,ns)
 except AssertionError as exc:caught=str(exc)
 assert (caught is None) if error is None else caught==error,(name,caught)
 assert len(x.checked)==x.n+1 and not any(k in x.report for k in ('growth_cycles','requests'))
 if error is None:assert len(x.snaps)==1 and x.report['passive_recovery_elapsed_ms']==times[-1]
 else:assert not x.snaps
 results.append(dict(name=name,status='pass',synthetic=True,observations=len(x.checked),error=caught,waits=x.waits))
case('ready immediately',[sample(100,60)],[0])
case('half HP insufficient and MP not full; genuine next samples',[sample(98,60),sample(100,59),sample(100,60)],[0,1000,2000])
case('ready exact inclusive120s',[sample(100,60)],[120000])
case('late ready must reject before readiness',[sample(100,60)],[120001],'Bounded passive recovery expired; no business')
case('not ready at120s stops no wait',[sample(99,59)],[120000],'Bounded passive recovery not ready; no business')
case('invalid snapshot rejects even if ready',[sample(100,60,valid=False)],[0],'synthetic raw validation rejection')
# Scope and inherited cleanup verified through structural comparisons, not mocks.
old=ast.parse((R/'var/t1736/growth_root.py').read_text())
func=lambda tree,name:next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==name)
assert ast.dump(func(old,'build_session'))!=ast.dump(func(t,'build_session'))
newbuild=deepcopy(func(t,'build_session'));oldbuild=func(old,'build_session')
for n in ast.walk(newbuild):
 if isinstance(n,ast.Constant)and n.value==150000:n.value=30000
 if isinstance(n,ast.Constant)and n.value=='Recall must start within150seconds; reserve150seconds for response and owned cleanup':n.value='Recall must start within30seconds; reserve150seconds for response and owned cleanup'
assert ast.dump(newbuild,include_attributes=False)==ast.dump(oldbuild,include_attributes=False),'build_session differs beyond150s prewrite'
for name in ['safe_events','safe_failure']:
 assert ast.dump(func(old,name),include_attributes=False)==ast.dump(func(t,name),include_attributes=False),name
caps=lambda tree:ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='CAPS'for v in n.targets)))
assert caps(t)==caps(old) and caps(t)['/api/pets/recall']==1
main=func(t,'main');prior=func(old,'main')
tr=lambda f:next(n for n in ast.walk(f)if isinstance(n,ast.Try)and any(isinstance(q,ast.Expr)and isinstance(q.value,ast.Call)and isinstance(q.value.func,ast.Name)and q.value.func.id=='run_growth' for q in n.body))
# Final cleanup block changes only180000->300000; no imported close/main run.
x=deepcopy(tr(main));y=tr(prior)
for n in ast.walk(x):
 if isinstance(n,ast.Constant)and n.value==300000:n.value=180000
assert ast.dump(x,include_attributes=False)==ast.dump(y,include_attributes=False),'cleanup differs beyond final report budget'
check=next(n for n in ast.walk(func(t,'growth_hooks'))if isinstance(n,ast.FunctionDef)and n.name=='check')
limits=[n.value for n in ast.walk(check.body[0])if isinstance(n,ast.Constant)and type(n.value)is int]
result=dict(passive_cases=results,scope_and_cleanup_checks='pass',growth_callback_ms=limits,source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),wrapper_imported=False,auth_network_or_browser_used=False)
(O/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
