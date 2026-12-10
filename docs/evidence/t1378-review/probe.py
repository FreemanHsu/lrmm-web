"""Pure extracted methods only; never import wrapper/main/attest/loader."""
import ast
from copy import deepcopy
import datetime as dt
import hashlib,json,uuid
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent

def require(ok,message):
 if not ok:raise AssertionError(message)
def method(path,name,owner):
 tree=ast.parse(path.read_text());c=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name==owner)
 return deepcopy(next(n for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name))
def clazz(name,base,methods,ns):
 t=ast.Module(body=[ast.ClassDef(name=name,bases=[ast.Name(id=base,ctx=ast.Load())],keywords=[],body=methods,decorator_list=[])],type_ignores=[])
 exec(compile(ast.fix_missing_locations(t),'<pure extracted methods>','exec'),ns);return ns[name]
class Base:pass
results=[]
for filename in ('var/t1378/root-draft01.py','var/t1377_dye807_root.py'):
 calls=[]
 ns=dict(Base=Base,require=require,deepcopy=deepcopy,dt=dt,uuid=uuid,ROOT=ROOT,SELF='wrapper',LEASE=ROOT/'lease',lease_sha='original-lease',lease=dict(wrapper_sha256='wrapper-sha',expires_at_utc=(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat()),CAPS={'/api/move':24},sha=lambda p:calls.append(str(p)) or ('wrapper-sha' if p==ROOT/'wrapper' else 'changed-lease'))
 C=clazz('Subject','Base',[method(ROOT/filename,'prewrite','DyeOwned')],ns);x=C();x.report={'requests':[],'errors':[]};x.cleanup_only=False;x.recovery=None;x.transfer_done=False;x.assets=SimpleNamespace(purchase=None);x.exact=lambda s:None;x.asset_gate=lambda s,label:None
 s={'epoch':851,'world':{'map':'057'},'latest':[{'generation':1}]};body={'epoch':851,'actors':[{'slot':0,'generation':1,'target':[105,106]}]}
 try:x.prewrite('/api/move',body,s,dispatch=True);outcome='allowed'
 except AssertionError as e:outcome=str(e)
 require((outcome=='allowed')==filename.endswith('root-draft01.py'),'Expected original failure/current rejection')
 results.append(dict(source=filename,outcome=outcome,sha_calls=calls))
class Terminal:
 def guard(self,route):return route.abort() if self.mode=='reject' else route.continue_()
ns=dict(Terminal=Terminal,deepcopy=deepcopy,urlsplit=urlsplit)
clazz('Root','Terminal',[method(ROOT/'var/t1060_root_runner.py','guard','RootOwned')],ns)
clazz('Learning','Root',[method(ROOT/'var/t1360_counter_learning.py','guard','LearningOwned')],ns)
D=clazz('Dye','Learning',[method(ROOT/'var/t1377_dye807_root.py','guard','DyeOwned')],ns)
fields=('recovery','resync_stages','last_move','last_move_before','last_npc','last_npc_before','closing','learn_before','purchase_before','dye_before','transfer_before','anchor_state');rollback=[]
for mode in ('reject','continue_error'):
 y=D();y.mode=mode;y.report={'errors':[]};y.armed=True;y.save=lambda:None;y.state=lambda:{}
 for k in fields:setattr(y,k,{'old':k})
 def prewrite(*args,**kwargs):
  for k in fields:setattr(y,k,{'new':k})
 y.prewrite=prewrite
 route=SimpleNamespace(request=SimpleNamespace(method='POST',url='http://127.0.0.1:18800/api/shop/buy',post_data_json={}),abort=lambda:None)
 def dispatch():raise OSError('synthetic possible dispatch')
 route.continue_=dispatch
 try:y.guard(route)
 except OSError:require(mode=='continue_error','Unexpected dispatch')
 expected='old' if mode=='reject' else 'new';require(all(getattr(y,k)=={expected:k} for k in fields),'Rollback lost')
 rollback.append(dict(case=mode,retains=expected,fields=len(fields)))
ns={};exec(compile((ROOT/'gateway/shop_catalog_session.py').read_text(),'<pure catalog>','exec'),ns)
c=ns['ShopCatalogSession']();c.request('synthetic',7,66);c.receive(dict(npc=7,mode=0,tax_ratio=100,items=[dict(slot=0,kind=2,resource=807,base_price=137)]),66)
require(set(c.catalog)=={'npc','mode','tax_ratio','items','resource','revision','request_id'},'Catalog mismatch')
t=ast.parse((ROOT/'var/t1377_dye807_root.py').read_text());main=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='main');calls=[ast.unparse(n) for n in ast.walk(main) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)]
require(calls.index("x.select_owned_character(2, '1707120702')")<calls.index('x.wait(complete)')<calls.index('flow.run807(x, raw)'),'Fresh readiness ordering')
r=dict(status='finite_original_and_corrected_checks_passed',lease_probe=results,guard_rollback=rollback,catalog_fields=sorted(c.catalog),fresh_complete_wait_order=True,wrapper_sha256=hashlib.sha256((ROOT/'var/t1377_dye807_root.py').read_bytes()).hexdigest())
(OUT/'checks-01.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
