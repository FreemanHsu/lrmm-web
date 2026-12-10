"""Finite AST-only root checks. Never imports wrappers or runs preflight/deploy."""
import ast,json,hashlib
from pathlib import Path
from copy import deepcopy
import sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1401'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from live_owned_session import stable_assets
from storage_pet import matches_transfer_record
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
pins={'var/t1400_dye808_root.py':'12872bf83b04751a97d44aaceee3e3361430daa615b7eb3289b79e6920bbf705','var/t1400_stop_preflight.py':'4d0bb9a0bd39ff7cb40a155d2f84b1eb31921d693a87322298f1c9b8e88ab7d2','var/t1400_deploy.py':'1f7ac860eac8adffb7326078688eb683454415745f5bd24dca906cdde8783ea5'}
assert all(sha(ROOT/p)==h for p,h in pins.items())
source=(ROOT/'var/t1400_dye808_root.py').read_text();tree=ast.parse(source)
def require(v,msg):
 if not v:raise AssertionError(msg)
ns=dict(ROOT=ROOT,sha=sha,read=lambda p:json.loads(Path(p).read_text()),require=require,stable_assets=stable_assets,matches_transfer_record=matches_transfer_record,json=json)
for n in tree.body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in ('PRIOR','PRIOR_PINS','CAPS')for t in n.targets):exec(compile(ast.Module(body=[n],type_ignores=[]),'<literal>','exec'),ns)
for name in ('same','prior_fresh'):
 node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==name);exec(compile(ast.Module(body=[node],type_ignores=[]),'<pure '+name+'>','exec'),ns)
report=ns['read'](ROOT/ns['PRIOR']);actual=next(q['state']for q in report['steps']if q['step']=='root_final807');original=deepcopy(actual)
ns['prior_fresh'](actual);assert actual==original
fresh=deepcopy(actual);fresh['epoch']=actual['epoch']+2;fresh['entry_generation']+=1;fresh['world']['player']['entity_id']+=1
ns['prior_fresh'](fresh)
checks=[dict(case='actual final856 full comparison',result='accept',actual_new_entry=False),dict(case='synthetic later entry identity with same assets',result='accept',actual_new_entry=False)]
for name,mutate in [('GP',lambda s:s['world']['player'].__setitem__('gold',7982725)),('old color',lambda s:s['world']['player'].__setitem__('color',8569)),('owner MP',lambda s:s['world']['player']['stats'].__setitem__(11,14)),('44',lambda s:s['world'].__setitem__('synthesis_techniques',[])),('item duration',lambda s:s['world']['inventory']['pocket']['0'].__setitem__('duration',10799)),('position',lambda s:s['world']['player'].__setitem__('cell',[0,0]))]:
 s=deepcopy(fresh);mutate(s)
 try:ns['prior_fresh'](s)
 except AssertionError:checks.append(dict(case=name,result='reject'))
 else:raise AssertionError(name)
# Reproduce only the reported obsolete literal, not an invented archived original SHA.
node=deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='prior_fresh'))
for c in ast.walk(node):
 if isinstance(c,ast.Constant)and c.value=='independent_prepared807_actual_verified':c.value='independent_prepared808_actual_verified'
old=dict(ns);exec(compile(ast.Module(body=[node],type_ignores=[]),'<explicit obsolete-literal reproduction>','exec'),old)
try:old['prior_fresh'](actual)
except AssertionError as e:checks.append(dict(case='reported old808 literal reproduced on local AST copy',result='reject',message=str(e),original_old_source_sha_claimed=False))
else:raise AssertionError('obsolete literal unexpectedly accepted')
expected={'/api/login':1,'/api/characters/select':1,'/api/characters/cancel':1,'/api/logout':1,'/api/move':12,'/api/shop/open':1,'/api/shop/buy':1,'/api/shop/close':1,'/api/inventory/use-dye':1,'/api/resync':1}
assert ns['CAPS']==expected
build=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build_session');cls=next(n for n in build.body if isinstance(n,ast.ClassDef));guard=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='guard')
class Parent:
 def guard(self,route):
  self.purchase_before={'candidate':'purchase'};self.dye_before={'candidate':'dye'}
  return route.abort()if self.abort else route.continue_()
class Request:method='POST'
class Route:
 request=Request()
 def abort(self):pass
 def continue_(self):
  if self.fail:raise RuntimeError('synthetic may-send failure')
env=dict(Parent=Parent,deepcopy=deepcopy);node=ast.ClassDef(name='GuardOnly',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[guard],decorator_list=[]);exec(compile(ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[])),'<two-field-guard-only>','exec'),env)
for abort,fail in ((True,False),(False,False),(False,True)):
 obj=env['GuardOnly']();obj.abort=abort;obj.purchase_before='p';obj.dye_before='d';route=Route();route.fail=fail
 try:obj.guard(route)
 except RuntimeError:assert fail
 assert (obj.purchase_before,obj.dye_before)==(('p','d')if abort else({'candidate':'purchase'},{'candidate':'dye'}))
 checks.append(dict(case='guard abort'if abort else'guard continue throws'if fail else'guard continues',result='rollback'if abort else'preserve_may_send'))
assert all(sha(ROOT/p)==h for p,h in pins.items())
out=dict(status='finite_frozen_static_and_pure_checks_passed',source_sha256=pins,checks=checks,actual_new_entry=False,service_actions=False,wrapper_imported=False,notes=['Actual856 comparison is historical only.','Guard probe uses only true new guard method; parent authentication/asset stack reviewed statically, not mocked as acceptance.','Stop/deploy modules contain top-level operational reads and must never be imported during this audit.'])
(OUT/'checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
