from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,json,sys,hashlib,importlib.util,datetime as dt
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
def module(name,p):
 sp=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
r=module('t1770_root','var/t1770/growth_root.py');r.reference=module('t1770_ref',r.REFERENCE)
continued=r.reference.latest_continuation();r.predecessor_offline(continued['terminal'])
for key,value in (('epoch',975),('retry',0),('pending',{}),('ready',True)):
 bad=deepcopy(continued['terminal']);bad[key]=value
 try:r.predecessor_offline(bad)
 except AssertionError:pass
 else:raise AssertionError('Changed terminal accepted')
from test_slot2_completed_growth_reference import future
ref=r.reference.REFERENCE.load_reference();s,rows,clocks=future(ref);base=dt.datetime.fromisoformat(continued['closed_utc'])+dt.timedelta(minutes=1);clocks['current_start']['utc']=base.isoformat();clocks['current_fresh']['utc']=(base+dt.timedelta(seconds=10)).isoformat()
proof=r.reference.compare_fresh(s,rows,**clocks);assert proof['zero_business_continuation_epoch']==974 and proof['auth_only_continuation_offline_epoch']==981 and proof['expected_saved_cell']==[196,135]
a=ast.parse((R/'var/t1768/growth_root.py').read_text());b=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','current_growth_targets','attest','safe_failure','sources','growth_hooks','approach_growth','aligned_fresh','run_growth']
for name in unchanged:assert ast.dump(fn(a,name))==ast.dump(fn(b,name)),name
oldclass=next(v for v in fn(a,'build_session').body if isinstance(v,ast.ClassDef));newclass=next(v for v in fn(b,'build_session').body if isinstance(v,ast.ClassDef))
method=next(v for v in newclass.body if isinstance(v,ast.FunctionDef)and v.name=='initial_auth');newcopy=deepcopy(newclass);newcopy.body=[v for v in newcopy.body if v.name!='initial_auth'];assert ast.dump(oldclass)==ast.dump(newcopy)
# Exercise the exact new override with captured actual auth metadata; transport
# remains synthetic and original adoption code remains the actual function.
from test_owned_auth_cancel import OwnedAuthCancelTests
OwnedAuthCancelTests.setUpClass();initial,current,requests,events=deepcopy(OwnedAuthCancelTests.args)
auth=r.m.load('t1770_test_original_auth',r.m.AUTH,r.m.AUTH_SHA)
class AuthBase:
 def initial_auth(self,s,cleanup=False):return auth.auth_boundary(self.root_offline,s,self.report['requests'],events,cleanup=cleanup,known=self.selections)
from owned_auth_cancel import cancel_boundary
ns=dict(AuthBase=AuthBase,auth=auth,auth_filter=SimpleNamespace(root_auth_rows=lambda *args:deepcopy(events)),cancel_boundary=cancel_boundary,deepcopy=deepcopy)
exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),'actual_initial_auth','exec'),ns)
x=SimpleNamespace(root_offline=initial,journal=None,auth_offset=0,report=dict(requests=requests),selections=[],save=lambda:None)
f=ns['initial_auth'];p=f(x,current,True);assert p['cleanup_only']and not p['character_selection_authorized']and not x.selections
f(x,current,True);assert len(x.report['authentication_cancel_boundaries'])==1
try:f(x,current,False)
except AssertionError as error:assert str(error)=='Authentication epoch/retry chain exceeds bound'
else:raise AssertionError('Cancel proof authorized selection')
assert not x.selections and 'authentication_boundaries'not in x.report
extra,source=r.sources();assert len(r.reference.OPAQUE_EVIDENCE)==3 and r.ROOT_REVIEWED is False
assert r.BUDGET==dict(max_seconds=600,max_moves=4,max_attack=3,max_summon=3,max_recall=3,max_allocate=0,max_cast=0,max_gp=0,max_sp=0,max_resync=0)
result=dict(status='root_cancel_only_and_auth981_continuation_reviewed',actual_future=False,source_count=len(source),opaque_count=3,unchanged_functions=unchanged,prior_game_epoch=974,previous_offline=981,selection_limit_unchanged=True,cancel_proofs_separate=True,wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1770/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
