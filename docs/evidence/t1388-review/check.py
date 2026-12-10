"""AST-only wrapper fragments, actual pinned history + explicitly synthetic fresh.
No wrapper import, main, prepare, attest, socket or browser.
"""
import ast,hashlib,json,sys
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1388';WR=ROOT/'var/t1387_dye807_prepared.py'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from live_owned_session import stable_assets
from storage_pet import matches_transfer_record
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
src=WR.read_text();tree=ast.parse(src)
(OUT/'wrapper-read01.py').write_text(src)
def require(v,msg):
 if not v:raise AssertionError(msg)
ns=dict(ROOT=ROOT,deepcopy=deepcopy,json=json,sha=sha,read=lambda p:json.loads(Path(p).read_text()),require=require,stable_assets=stable_assets,matches_transfer_record=matches_transfer_record)
for n in tree.body:
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name)and t.id in ('PRIOR','PRIOR_PINS')for t in n.targets):exec(compile(ast.Module(body=[n],type_ignores=[]),'<pinned constants>','exec'),ns)
for name in ('same','prior_fresh'):
 n=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name==name);exec(compile(ast.Module(body=[n],type_ignores=[]),'<read-only '+name+'>','exec'),ns)
r=ns['read'](ROOT/ns['PRIOR']);before=next(q['state']for q in r['steps']if q['step']=='dye807_before_buy')
s=deepcopy(before);s['epoch']=855;s['entry_generation']+=1;s['world']['player']['entity_id']+=1;s['world']['player']['cell']=deepcopy(before['latest'][0]['target']);s['world']['player']['gold']=7982724
s['world']['inventory']['pocket']['13']=dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
initial=deepcopy(s);mapping=ns['prior_fresh'](s);assert s==initial
results=[dict(case='actual pinned history + synthetic fresh mapping',result='accept',actual_fresh=False)]
def reject(name,change):
 v=deepcopy(s);change(v)
 try:ns['prior_fresh'](v)
 except (AssertionError,ValueError):results.append(dict(case=name,result='reject'))
 else:raise AssertionError('unexpected accept '+name)
reject('gold',lambda v:v['world']['player'].__setitem__('gold',7982725))
reject('source aux',lambda v:v['world']['inventory']['pocket']['13'].__setitem__('option',1))
reject('extra inventory',lambda v:v['world']['inventory']['pocket'].__setitem__('79',dict(s['world']['inventory']['pocket']['13'],slot=79)))
reject('owner MP',lambda v:v['world']['player']['stats'].__setitem__(11,14))
reject('44 synthesis',lambda v:v['world'].__setitem__('synthesis_techniques',[]))
reject('wrong position',lambda v:v['world']['player'].__setitem__('cell',[0,0]))
k=next(iter(s['world']['pets']))
def alter(v,offset):
 raw=bytearray.fromhex(v['world']['pets'][k]['record_hex']);raw[offset]^=1;v['world']['pets'][k]['record_hex']=raw.hex()
reject('pet byte92',lambda v:alter(v,92))
v=deepcopy(s);alter(v,96);ns['prior_fresh'](v);results.append(dict(case='packet-local byte96',result='accept',scope='comparison only; new entry proof remains helper responsibility'))
# Execute only the new guard method with an explicit fake parent, not live stack.
build=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='build_session');cls=next(n for n in build.body if isinstance(n,ast.ClassDef))
guard=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name=='guard')
class FakeParent:
 def guard(self,route):
  self.dye_before={'candidate':True}
  if self.mode=='abort':return route.abort()
  return route.continue_()
class Request:method='POST'
class Route:
 request=Request()
 def abort(self):self.aborted=True
 def continue_(self):
  if getattr(self,'fail',False):raise RuntimeError('synthetic transport')
small=ast.ClassDef(name='ReviewedGuard',bases=[ast.Name(id='FakeParent',ctx=ast.Load())],keywords=[],body=[guard],decorator_list=[])
env=dict(deepcopy=deepcopy,FakeParent=FakeParent);exec(compile(ast.fix_missing_locations(ast.Module(body=[small],type_ignores=[])),'<guard-only>','exec'),env)
for mode,fail in [('abort',False),('continue',False),('continue',True)]:
 obj=env['ReviewedGuard']();obj.mode=mode;obj.dye_before={'old':True};route=Route();route.fail=fail
 try:obj.guard(route)
 except RuntimeError:assert fail
 assert obj.dye_before==({'old':True}if mode=='abort'else{'candidate':True})
 results.append(dict(case='new dye_before '+mode+(' throwing'if fail else''),result='rollback'if mode=='abort'else'retain_may_send'))
# Existing offline check is only relative to newly prepared runtime, no predecessor comparison.
assert 'before_offline_epoch=s[\'epoch\']'in src
pins={'var/t1387_dye807_prepared.py':sha(WR),'docs/tasks/T1385-dye807-prepared-contract.md':sha(ROOT/'docs/tasks/T1385-dye807-prepared-contract.md'),'docs/tasks/T1387-dye807-prepared-root.md':sha(ROOT/'docs/tasks/T1387-dye807-prepared-root.md'),'var/t1360_counter_learning.py':sha(ROOT/'var/t1360_counter_learning.py'),'var/t1060_root_runner.py':sha(ROOT/'var/t1060_root_runner.py'),'tests/browser/live_owned_session.py':sha(ROOT/'tests/browser/live_owned_session.py')}
result=dict(wrapper_sha256=pins['var/t1387_dye807_prepared.py'],source_sha256=pins,checks=results,actual_fresh=False,wrapper_imported=False,original_failure=r['status'],original_report_sha256=sha(ROOT/ns['PRIOR']),predecessor_offline=r['terminal_state']['epoch'])
(OUT/'checks-01.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
