from pathlib import Path
from types import SimpleNamespace
from copy import deepcopy
import ast,json,hashlib
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1712';p=R/'var/t1711/growth_root.py';source=p.read_bytes();t=ast.parse(source)
(O/'root-zero-navigation-read.py').write_bytes(source)
def require(v,m):
 if not v:raise AssertionError(m)
def const(name):return next(ast.literal_eval(n.value)for n in t.body if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id==name for x in n.targets))
fn=next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='safe_events');assert 'nav_events' not in ast.unparse(fn)
journal=O/'empty-synthetic-events.ndjson';journal.write_text('')
ns=dict(ROOT=R,require=require,json=json,hashlib=hashlib,m=SimpleNamespace(complete_offset=lambda p:p.stat().st_size),SAFE_EVENTS=const('SAFE_EVENTS'),CONTEXT_EVENTS=const('CONTEXT_EVENTS'),ENTRY_ONLY_EVENTS=const('ENTRY_ONLY_EVENTS'),route=SimpleNamespace(c=SimpleNamespace(prefix=lambda s,r:r,logical_rows=lambda r:r)))
exec(compile(ast.Module(body=[fn],type_ignores=[]),'root-safe-events-only','exec'),ns)
# Explicit branch fixture, not a new authenticated/asset-proved entry.
s=dict(epoch=941,entry_generation=70,last_event_id=10,bridge_ms=100,packet_counts={},world={'pets':{'0:0':{'resource':208}}})
def run(state=None,rows=None,requests=None):
 x=SimpleNamespace(journal=journal,auth_offset=0,report={'requests':requests or []},out=O,save=lambda:None,navigation_boundary=deepcopy(s),rows=lambda:rows or [])
 v=ns['safe_events'](x,deepcopy(state or s));return v,x.report
v,r=run();assert v==[]and r['growth_navigation_boundary']['kind']=='same_entry_zero_navigation'
# 77 retained for separate exact visibility decoder; no false movement classification.
run(rows=[{'data':'77'}])
errors=[]
for label,state,rows,requests in [('changed_entry',dict(s,entry_generation=71),None,None),('move_http',None,None,[{'path':'/api/move'}]),('send72',dict(s,packet_counts={'zone:send:114':1}),None,None),('owner75',None,[{'data':'75'}],None),('pet76',None,[{'data':'76'}],None)]:
 try:run(state,rows,requests)
 except AssertionError as e:errors.append(dict(case=label,error=str(e)))
 else:raise AssertionError(label)
result=dict(status='root_zero_navigation_branch_fix_verified',source_sha256=hashlib.sha256(source).hexdigest(),positive_active_shape=True,remote77_not_misclassified=True,rejections=errors,limits=['Synthetic branch-only state and raw routing stubs; no T1707 entry/full motion proof','Old check01 and root-first-read.py preserved','No wrapper import or I/O outside var/t1712'])
(O/'fixed-checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
