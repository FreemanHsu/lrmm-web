"""Finite AST-isolated root checks; no wrapper imports, helper, attest or main.

Identity/assets are prevalidated stubs ONLY to isolate root request-shape guards.
This is not a test of the pending CounterLearningAssets dependency or auth chain.
"""
import ast,datetime as dt,hashlib,json,sys,uuid
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1360-integration'
p=ROOT/'var/t1360_counter_learning.py';source=p.read_bytes();tree=ast.parse(source)
cls=next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name=='LearningOwned')
caps=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CAPS' for t in n.targets))
def require(ok,msg):
 if not ok:raise AssertionError(msg)
class Base:
 def guard(self,route):
  self.learn_before={'new_dispatch_preimage':True}
  if route.request.mode=='abort':return route.abort()
  return route.continue_()
ns={'Base':Base,'deepcopy':deepcopy,'require':require,'CAPS':caps,'sha':lambda p:'fixed',
 'ROOT':ROOT,'SELF':str(p),'LEASE':Path('synthetic-lease'),'lease':{'wrapper_sha256':'fixed','expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat()},
 'a':SimpleNamespace(lease_sha256='fixed'),'dt':dt,'uuid':uuid}
exec(compile(ast.Module(body=[cls],type_ignores=[]),str(p),'exec'),ns)
C=ns['LearningOwned'];cases=[]
def obj():
 o=object.__new__(C);o.report={'requests':[],'errors':[]};o.cleanup_only=False;o.recovery=None
 o.exact=lambda s:None;o.asset_gate=lambda s,label:None;o.learn_before=None
 return o
state={'epoch':7,'world':{'map':'057'},'latest':[{'generation':4}]}
good={'epoch':7,'actors':[{'slot':0,'generation':4,'target':[89,118]}]}
o=obj();o.prewrite('/api/move',deepcopy(good),state);cases.append({'case':'well-shaped move under prevalidated identity/assets','accepted':True})
for name,change in [('bool_slot',{'slot':False}),('bool_generation',{'generation':True}),('wrong_generation',{'generation':5}),('negative_target',{'target':[-1,0]}),('oversize_target',{'target':[0,256]}),('bool_target',{'target':[False,0]}),('float_target',{'target':[1.0,2]}),('string_target',{'target':'synthetic'}),('wrong_dimension',{'target':[1]}),('extra_actor_field',{'extra':0})]:
 body=deepcopy(good);body['actors'][0].update(change)
 try:obj().prewrite('/api/move',body,state)
 except AssertionError:cases.append({'case':name,'rejected':True})
 else:raise AssertionError('Root move shape not rejected')
for mode in ('abort','continue','continue_exception'):
 o=obj();o.learn_before={'old':True};calls=[]
 def continued():
  calls.append('continue')
  if mode=='continue_exception':raise RuntimeError('synthetic transport failure')
 route=SimpleNamespace(request=SimpleNamespace(method='POST',mode=mode),abort=lambda:calls.append('abort'),continue_=continued)
 try:o.guard(route)
 except RuntimeError:assert mode=='continue_exception'
 expected={'old':True} if mode=='abort' else {'new_dispatch_preimage':True}
 assert o.learn_before==expected
 cases.append({'case':'learn_before_'+mode,'correct_reservation_boundary':True})
text=source.decode()
assert "super().npc300_boundary('fresh',None,s);self.anchor(s)" in text
assert "super().npc300_boundary('post_resync',self.recovery['before'],s);self.anchor(s)" in text
assert "finally:browser.close()" in text
assert "lease['issued_at_utc']==r['attested_at_utc']" in text
assert "issued.utcoffset()==expires.utcoffset()==dt.timedelta(0)" in text
assert "type(lease[k]) is int and lease[k]==v for k,v in BUDGET.items()" in text
assert "strict_equal(candidate['cost'],dict(gold=4000,skill_points=0))" in text
assert "d['request_id']==self.receipt['body']['request_id']" in text
assert "s['npc_session']['dialog'] is None" in text
assert "s['world']['player']['stats'][11]==before['world']['player']['stats'][11]" in text
assert "s['world']['player']['budget']==before['world']['player']['budget']" in text
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
# Raw/source failures are separate handlers rather than preceding the only save/close.
assert 'raw_archive_error' in ast.unparse(main) and 'source_audit_error' in ast.unparse(main)
assert p.read_bytes()==source
sha=hashlib.sha256(source).hexdigest()
(OUT/'candidate-final.py').write_bytes(source)
result={'source_sha256':sha,'dynamic_cases':cases,'case_count':len(cases),'static_corrections_verified':True,'scope':'isolated root shape/rollback only; no helper/auth/live chain claimed','wrapper_not_imported':True,'main_attest_not_executed':True,'source_unchanged_during_check':True}
(OUT/'check-final.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'case_count':len(cases),'status':'passed','source_sha256':sha}))
