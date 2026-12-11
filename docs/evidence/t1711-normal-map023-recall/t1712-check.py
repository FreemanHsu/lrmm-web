from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,sys,json,hashlib,importlib.util,datetime as dt,uuid
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1712';sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
source=(R/'var/t1711/growth_root.py').read_bytes();(O/'root-first-read.py').write_bytes(source)
t=ast.parse(source);old=ast.parse((R/'var/t1703/growth_root.py').read_text())
def named(tree,name,cls=ast.FunctionDef):return next(n for n in ast.walk(tree)if isinstance(n,cls)and n.name==name)
def const(name):
 n=next(n.value for n in t.body if isinstance(n,ast.Assign)and any(isinstance(x,ast.Name)and x.id==name for x in n.targets));return ast.literal_eval(n)
def require(v,m):
 if not v:raise AssertionError(m)
assert const('ROOT_REVIEWED')is False
assert ast.dump(named(t,'guard'))==ast.dump(named(old,'guard'))and ast.dump(named(t,'state'))==ast.dump(named(old,'state'))
assert not any(isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id in('walk','approach_growth','approach_visible_monster','current_growth_targets')for n in ast.walk(named(t,'run_growth')))
for name in('MotionLedger','GrowthAssets','run_growth_once'):
 calls=[n for n in ast.walk(t)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr==name];assert len(calls)==1
 kw={k.arg:ast.literal_eval(k.value)for k in calls[0].keywords if k.arg in('prepared_active','map_id','recall_only')};assert kw==dict(prepared_active=True,map_id='023',recall_only=True)
# Current source's six-pocket navigation validator rejects an actual active208 shape even for zero navigation.
spec=importlib.util.spec_from_file_location('t1712_navigation',R/'var/t1689/navigation_prefix.py');nav=importlib.util.module_from_spec(spec);spec.loader.exec_module(nav)
r=json.loads((R/'var/t1703-growth01/report.json').read_text());active=deepcopy(r['steps'][-1]['state'])
try:nav.validate_navigation_prefix(active,[],[],[],[],[],max_moves=4)
except AssertionError as e:assert str(e)=='Only complete peaceful023 six-pocket initial';failure=str(e)
else:raise AssertionError('Expected actual active-roster incompatibility')
# Extract only prewrite: no wrapper import, auth/network/source loading.
ns=dict(require=require,CAPS=const('CAPS'),sha=lambda p:'fixed',ROOT=R,SELF='stub',LEASE=R/'var/t1712/stub',lease={'wrapper_sha256':'fixed','expires_at_utc':'2099-01-01T00:00:00+00:00'},runtime={'active_lease_sha256':'fixed','driver_source_sha256':{}},sources=lambda:((),{}),dt=dt,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=100)),deepcopy=deepcopy,uuid=uuid,safe_events=lambda *args:[],LOCAL_IDLE='local')
exec(compile(ast.Module(body=[named(t,'prewrite')],type_ignores=[]),'extracted-prewrite','exec'),ns)
def obj():return SimpleNamespace(report={'requests':[],'errors':[],'clock_start':{'monotonic_ms':0}},cleanup_only=False,recovery=None,exact=lambda s:None,assets=SimpleNamespace(arrived=True),growth=SimpleNamespace(prewrite=lambda *args:dict(valid=True)),route_pending=None,cycle_context=SimpleNamespace(request_floor=0,index=0),rows=lambda:[],save=lambda:None,page=SimpleNamespace(evaluate=lambda *a:dict(epoch=active['epoch'],ready=True,idle=True)))
checks=[]
for path in('/api/move','/api/attack','/api/pets/summon','/api/resync'):
 try:ns['prewrite'](obj(),path,{},active)
 except AssertionError as e:assert str(e)=='Finite scope/no retry after close'
 else:raise AssertionError(path)
checks.append('four forbidden game APIs reject before dependent checks')
x=obj();x.growth.prewrite=lambda *a:(_ for _ in ()).throw(AssertionError('asset reject'))
try:ns['prewrite'](x,'/api/pets/recall',{'epoch':active['epoch']},active)
except AssertionError as e:assert str(e)=='asset reject'
else:raise AssertionError('Guard failure lost')
assert x.report['business_prewrite_candidates'][0]['before']==active and not x.report.get('business_prewrite_checks');checks.append('failed full asset prewrite preserves actual candidate first')
x=obj();ns['prewrite'](x,'/api/pets/recall',{'epoch':active['epoch']},active);assert len(x.report['business_prewrite_checks'])==1 and not x.report.get('dispatch_business');checks.append('arm cannot fabricate dispatch')
x=obj();ns['cross'].clock=lambda:dict(monotonic_ms=150000)
try:ns['prewrite'](x,'/api/pets/recall',{},active)
except AssertionError as e:assert str(e)=='Reserve final30seconds for normal cleanup'
else:raise AssertionError('Deadline')
checks.append('150-second write boundary rejects')
result=dict(status='blocked_by_old_six_pocket_navigation_validator',source_sha256=hashlib.sha256(source).hexdigest(),failure=failure,checks=checks,all_three_recall_only_kwargs=True,guard_and_state_ast_preserved=True,limits=['Pure extracted functions and explicit dependencies; not full T1707/08 integration','No wrapper/main/prepare/execute imported','characters/cancel remains inherited authentication cleanup capability, not an attack route'])
(O/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
