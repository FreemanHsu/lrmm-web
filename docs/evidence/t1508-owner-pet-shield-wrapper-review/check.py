"""Bounded extracted-method review; never import/root main/attest/prepare."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,datetime as dt,hashlib,importlib.util,json,sys,uuid
R=Path(__file__).resolve().parents[2];O=R/'var/t1508';sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
paths=['var/t1509_cast.py','var/t1505/predecessor.py','var/t1507_pre_stop.py','var/t1507_deploy.py','var/t1411_web.py','var/t1060_root_runner.py','tests/browser/live_owned_session.py','tests/browser/test_self_effect_family_live.py','tests/browser/owner_pet_positive_assets.py','var/t1482/completed_assets.py','docs/tasks/T1499-owner-pet-shield-contract.md','web/map-bgm-ui.js']
def hashes():return {p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in paths}
start=hashes()
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load('t1508_pure_reference','var/t1505/predecessor.py');bridge=load('t1508_pure_bridge','var/t1482/completed_assets.py');ref=p.load_reference(R,bridge)
import test_self_effect_family_live as flow
from owner_pet_positive_intent import PROFILE,SHIELD_PROFILE
checks=[]
assert ref['previous']['epoch']==885 and len(ref['previous_rows'])==138 and ref['actual_tail']['owner']['stats'][11]==915 and len(ref['actual_tail']['raw'])==3
assert ref['previous']['world']['pets']['0:1']['stats'][11]==679 and ref['actual_tail']['pets']['0:1']['stats'][11]==696
checks.append('actual pinned885 full state and separate three-row tail; no synthetic tail snapshot')
before=dict(status='verified_own_idle_runtime_no_users',offline_state=deepcopy(ref['previous_terminal']),processes={'gateway':{'pid':1},'ssh':{'pid':2}},game_POSTs=0)
after=dict(status='own_runtime_closed_and_ports_free',before_sha256='a'*64,processes=deepcopy(before['processes']),ports=[18800,34005,33286,33167,33168])
dep=dict(purpose='T1507 reviewed owner7 level5 to own active pet; own loopback only',predecessor_stop_sha256='b'*64,offline_state=deepcopy(ref['previous_terminal']))
dep['offline_state']['epoch']=887;dep['offline_state']['transport']['last_close']=None
kw=dict(before_sha256='a'*64,after_sha256='b'*64,reference=ref)
assert p.deployment_boundary(dep,before,after,**kw)['startup_offline_epoch']==887
for field,edit in [('old-close',lambda d,b,a:b['offline_state']['transport'].__setitem__('last_close',None)),('old-epoch',lambda d,b,a:b['offline_state'].__setitem__('epoch',885)),('new-close',lambda d,b,a:d['offline_state']['transport'].__setitem__('last_close',ref['previous_terminal']['transport']['last_close'])),('new-world',lambda d,b,a:d['offline_state'].__setitem__('world',{})),('before-hash',lambda d,b,a:a.__setitem__('before_sha256','c'*64)),('after-hash',lambda d,b,a:d.__setitem__('predecessor_stop_sha256','c'*64))]:
 d,b,a=deepcopy((dep,before,after));edit(d,b,a)
 try:p.deployment_boundary(d,b,a,**kw)
 except AssertionError:pass
 else:raise AssertionError('Accepted bad synthetic deployment '+field)
checks.append('synthetic startup887 accepts only exact886/close885 chain; six wrong links reject')
text=(R/paths[0]).read_text();tree=ast.parse(text);build=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build');cls=next(n for n in build.body if isinstance(n,ast.ClassDef))
methods={n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
# Only business prewrite and dispatch rollback extracted. Parent is a narrow
# routing simulator; it does NOT validate auth/assets and is not claimed to.
class Parent:
 def prewrite(self,path,body,s,dispatch=False):return ('parent_cleanup_or_auth',path)
 def guard(self,route):
  self.prewrite(route.request.path,route.request.body,self.state_value,dispatch=True)
  if route.request.fail_before:route.abort();return
  route.continue_()
lease=dict(expires_at_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=180)).isoformat(),wrapper_sha256='wrapper')
runtime=dict(active_lease_sha256='lease',driver_source_sha256={'fixed':'source'})
ns=dict(Parent=Parent,base=SimpleNamespace(equal=p.equal),dt=dt,lease=lease,runtime=runtime,ROOT=R,SELF='synthetic-wrapper',cfg=SimpleNamespace(lease=Path('synthetic-lease')),sha=lambda path:'lease'if path==Path('synthetic-lease')else'wrapper',sources=lambda:((),{'fixed':'source'}),require=p.require,deepcopy=deepcopy,uuid=uuid,flow=flow)
cc=ast.ClassDef(name='Probe',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=[methods['prewrite'],methods['guard']],decorator_list=[])
exec(compile(ast.fix_missing_locations(ast.Module(body=[cc],type_ignores=[])),'<extracted T1509 methods>','exec'),ns)
Probe=ns['Probe'];state=deepcopy(ref['previous']);state['owner_pet_positive_capabilities']=[deepcopy(PROFILE),deepcopy(SHIELD_PROFILE)]
body=dict(epoch=state['epoch'],expected=dict(skill=7,level=5,mp=915),target=flow.owner_pet_positive_target(state,skill=7,level=5))
def obj():
 v=Probe();v.cleanup_only=False;v.dispatch_before=None;v.report={'requests':[],'errors':[]};v.state_value=deepcopy(state);v.checks=[];v.check_assets=lambda s,label:v.checks.append(label);v.save=lambda:None;return v
v=obj();v.prewrite('/api/skill/owner-pet-positive',body,state);assert v.dispatch_before is None and v.checks==['arm_cast']
dispatched=dict(body,request_id='12345678-1234-4234-8234-123456789abc');v.prewrite('/api/skill/owner-pet-positive',dispatched,state,dispatch=True);assert v.checks[-1]=='dispatch_cast'and v.dispatch_before==state
for name,edit in [('skill',lambda b:b['expected'].update(skill=2,level=7)),('extra',lambda b:b.update(extra=1)),('mp',lambda b:b['expected'].update(mp=914)),('target',lambda b:b['target'].update(generation=999)),('uuid',lambda b:b.update(request_id='bad'))]:
 v=obj();b=deepcopy(dispatched);edit(b)
 try:v.prewrite('/api/skill/owner-pet-positive',b,state,dispatch=True)
 except (AssertionError,ValueError):pass
 else:raise AssertionError('Bad body admitted '+name)
 assert v.dispatch_before is None
for path in ('/api/resync','/api/move','/api/pets/summon','/api/shop/buy','/api/skill/allocate'):
 try:obj().prewrite(path,{},state)
 except AssertionError:pass
 else:raise AssertionError('Out-of-scope path admitted')
for flag in ('cleanup_only','previous_cast','errors'):
 v=obj()
 if flag=='cleanup_only':v.cleanup_only=True
 elif flag=='previous_cast':v.report['requests']=[dict(path='/api/skill/owner-pet-positive')]
 else:v.report['errors']=[{'type':'prior'}]
 try:v.prewrite('/api/skill/owner-pet-positive',body,state)
 except AssertionError:pass
 else:raise AssertionError('Ambiguous/repeated operation admitted')
 assert v.prewrite('/api/logout',{},state)==('parent_cleanup_or_auth','/api/logout')
checks.append('extracted prewrite exact7/5/MP/current target/body/UUID, arm+dispatch checks, forbidden paths/secondcast/cleanup-only reject; cleanup delegates')
class Route:
 def __init__(self,fail_before=False,fail_continue=False):self.request=SimpleNamespace(method='POST',path='/api/skill/owner-pet-positive',body=deepcopy(dispatched),fail_before=fail_before);self.fail_continue=fail_continue;self.called=False
 def abort(self):pass
 def continue_(self):
  self.called=True
  if self.fail_continue:raise RuntimeError('synthetic may-have-continued')
v=obj();v.guard(Route(fail_before=True));assert v.dispatch_before is None and v.report['actual_dispatch_before']==state
v=obj();route=Route(fail_continue=True)
try:v.guard(route)
except RuntimeError:pass
assert route.called and v.dispatch_before==state
checks.append('aborted-before-continue rolls internal anchor back, retains candidate report; continue exception conservatively retains anchor')
# Verify no behavior changes in existing authentication/normal-close stack;
# this review only calls extracted methods above, never either root wrapper.
run=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='run');runtext=ast.get_source_segment(text,run)
assert runtext.index("x.snapshot('fresh_complete'")<runtext.index("x.npc300_boundary('fresh'")<runtext.index('x.anchor(fresh)')<runtext.index('helper.bridge_fresh')
assert runtext.count('flow.run_owner_pet_positive(')==1 and 'skill=7,level=5'in runtext and runtext.count('p.reload(')==1
assert not any(x in runtext for x in ('/api/resync','/api/pets/summon','/api/shop/buy','/api/skill/allocate'))
assert "status='not_verified'"in runtext and "len(x.report['requests'])==music_count"in runtext and "x.check_assets(x.snapshot('after_music_ui')"in runtext
assert runtext.index("status='not_verified'")<runtext.index('flow.run_owner_pet_positive(')
assert runtext.count('flow.owner_pet_positive_proof(')==1 and "x.dispatch_before,final,request"in runtext
assert "not x.report['errors']"in runtext and 'x.close();flow.owner_pet_positive_http_budget'in runtext
checks.append('AST fresh candidate before auth/adopt/asset gate; BGM isolated one attempt and zeroPOST/fullassets; single cast then exact dispatch proof/refresh/ownclose')
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main');maintext=ast.get_source_segment(text,main)
assert maintext.index('predecessor();')<maintext.index("sys.argv[1:]==['--prepare']")
assert "seconds=180"in maintext and 'total_seconds()==180'in maintext and 'active_lease_sha256'in maintext
assert maintext.index('execution-sources.tar.gz')<maintext.index('sync_playwright()')
assert 'finally:browser.close()'in maintext and maintext.index("report['root_action_required']")<maintext.index("with raw.open('rb')")
checks.append('AST pins/lease/UTC/source archive before browser; failures close owned, persist end/cleanup before independent raw/source finally')
assert hashes()==start
out=dict(status='bounded_root_composition_review_passed',checks=checks,count=len(checks),actual_reference_epoch=885,future_deployment_verified=False,actual_cast_verified=False,wrapper_imported=False,prepare_execute_attest_called=False,limits=['Prewrite/rollback tests use narrow parent/asset-call sentinels; not live auth/full asset revalidation.','Full inherited auth/cleanup behavior reviewed statically and relies on previously accepted implementation.','Future runtime/pins/lease/stop/deployment files not created or attested by this review.'])
(O/'checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');(O/'source-sha256.json').write_text(json.dumps(start,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
