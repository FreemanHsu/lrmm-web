from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,json,sys,hashlib,importlib.util,datetime as dt
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1768_root','var/t1768/growth_root.py');r.reference=module('t1768_ref',r.REFERENCE);continued=r.reference.zero.verify(r.reference.REFERENCE);r.predecessor_offline(continued['terminal'])
for key,value in (('epoch',973),('pending',{}),('ready',True)):
 bad=deepcopy(continued['terminal']);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
from test_slot2_completed_growth_reference import future
ref=r.reference.REFERENCE.load_reference();s,rows,clocks=future(ref);base=dt.datetime.fromisoformat(continued['clock_end']['utc'])+dt.timedelta(minutes=1);clocks['current_start']['utc']=base.isoformat();clocks['current_fresh']['utc']=(base+dt.timedelta(seconds=10)).isoformat()
proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['zero_business_continuation_epoch']==974 and proof['expected_saved_cell']==[196,135]
a=ast.parse((R/'var/t1767/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','current_growth_targets','attest','safe_failure','sources','growth_hooks','build_session','approach_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
new=deepcopy(fn(b,'main'))
for n in ast.walk(new):
 if isinstance(n,ast.keyword)and n.arg=='tool':assert n.value.value=='T1768';n.value.value='T1767'
assert ast.dump(fn(a,'main'))==ast.dump(new)
new=deepcopy(fn(b,'run_growth'));changed=0
for n in ast.walk(new):
 if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='wait'and n.args and isinstance(n.args[0],ast.Lambda):
  lam=n.args[0]
  if isinstance(lam.body,ast.Call)and isinstance(lam.body.func,ast.Name)and lam.body.func.id=='aligned_fresh':n.args[0]=ast.Name(id='complete',ctx=ast.Load());changed+=1
assert changed==1 and ast.dump(fn(a,'run_growth'))==ast.dump(new)
assert r.CANDIDATE_MAX_DISTANCE==16 and r.PET_APPROACH_HINT==module('t1767_old','var/t1767/growth_root.py').PET_APPROACH_HINT
actual=r.reference.zero.fixed(r.reference.zero.FILES['report']);raw=[json.loads(q)for q in r.reference.zero.fixed_bytes(r.reference.zero.FILES['raw']).splitlines()];failed=next(q['state']for q in actual['steps']if q['step']=='fresh_entry_candidate_unvalidated');later=next(q['state']for q in actual['steps']if q['step']=='root_failed_current');frozen=deepcopy((failed,later,raw));cases=[]
def fixture(rows):
 waits=[];x=SimpleNamespace(report={},rows=lambda:rows,save=lambda:None,page=SimpleNamespace(wait_for_timeout=lambda ms:waits.append(ms)))
 return x,waits
x,waits=fixture(raw);assert r.aligned_fresh(x,failed)is False and r.aligned_fresh(x,later)is True and len(x.report['fresh_read_boundaries'])==1 and waits==[25,25];cases.append('actual974 rejected12_of13 then actual15_of15 accepted')
x,waits=fixture(raw);incomplete=deepcopy(failed);incomplete['ready']=False;assert r.aligned_fresh(x,incomplete)is False and not waits and not x.report;cases.append('incomplete zero reads or records')
x,waits=fixture([q for q in raw if not q['data'].startswith('66')])
try:r.aligned_fresh(x,later)
except AssertionError as error:assert str(error)not in('Exact current visibility generation','Actual lifecycle prefix differs from frozen current pets; no write')
else:raise AssertionError('Unrelated missing66 swallowed')
assert not x.report;cases.append('malformed original66 propagates')
x,waits=fixture(raw)
for _ in range(19):assert r.aligned_fresh(x,failed)is False
try:r.aligned_fresh(x,failed)
except AssertionError as error:assert str(error)=='Fresh projection never aligned within bounded read-only wait'
else:raise AssertionError('Unbounded readiness accepted')
assert len(x.report['fresh_read_boundaries'])==20;cases.append('twentieth failed actual candidate stops')
assert (failed,later,raw)==frozen
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==2 and r.ROOT_REVIEWED is False
assert r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_zero_business974_continuation_and_bounded_readiness_reviewed',actual_future=False,source_count=len(source),opaque_count=2,unchanged_functions=unchanged,actual_historical_readiness_cases=cases,previous_online=974,previous_offline=975,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1768/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
