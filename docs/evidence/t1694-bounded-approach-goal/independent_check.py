from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
import ast,json,hashlib
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1694'
old=(R/'var/t1692/test_fireball_live.py').read_text();new=(R/'tests/browser/test_fireball_live.py').read_text()
def require(v,m):
 if not v:raise AssertionError(m)
def compiled(text):
 t=ast.parse(text);items=[n for n in t.body if isinstance(n,ast.Assign)and any(isinstance(v,ast.Name)and v.id=='INTERIOR_PARTY'for v in n.targets) or isinstance(n,ast.FunctionDef)and n.name=='approach_visible_monster']
 ns={'require':require};exec(compile(ast.Module(body=items,type_ignores=[]),'selected pure helper','exec'),ns);return ns
legacy,current=compiled(old),compiled(new)
s={'world':{'entities':{'4:1':{'kind':4,'key':'4:1','resource':197,'hp':1,'status':0,'cell':[1,1]}}}}
def capture(ns,**kwargs):
 got=[];walk=[];x=NS(page=NS(evaluate=lambda js,es:got.append((js,deepcopy(es)))or{'cell':[2,2],'key':'4:1','length':3}),report={},save=lambda:None)
 result=ns['approach_visible_monster'](x,s,resources=(197,),walker=lambda *a,**k:walk.append((a[1],k))or'original-walker-result',**kwargs)
 assert result=='original-walker-result' and walk==[([2,2],{'limit':4})]
 return got[0][0],x.report
original,oldreport=capture(legacy);default,report=capture(current);explicit,_=capture(current,max_path_points=17);goal33,_=capture(current,max_path_points=33)
assert original==default==explicit==(R/'var/t1692/approach.js.txt').read_text() and report==oldreport
assert original.count('r.path.length<=17')==1 and goal33==original.replace('r.path.length<=17','r.path.length<=33')
assert all(x in goal33 for x in ('>24)continue','maxSteps:8,maxNativeSteps:9','local.path.length>17||reported.path.length>49'))
# No other function/import/constants changed relative to the actual933 archived source.
def rest(t):return ast.dump(ast.Module(body=[n for n in ast.parse(t).body if not(isinstance(n,ast.FunctionDef)and n.name=='approach_visible_monster')],type_ignores=[]),include_attributes=False)
assert rest(old)==rest(new)
rejected=[]
for value in (True,False,None,0,16,18,32,34,17.0,33.0,'33'):
 x=NS(page=NS(evaluate=lambda *a:(_ for _ in()).throw(RuntimeError('must not plan'))))
 try:current['approach_visible_monster'](x,s,max_path_points=value)
 except AssertionError:rejected.append(repr(value))
 else:raise AssertionError('Invalid budget accepted')
(O/'independent-expressions.json').write_text(json.dumps({'default':default,'goal33':goal33})+'\n')
paths=['tests/browser/test_fireball_live.py','tests/unit/test_fireball_approach_resources.py','var/t1692/approach.js.txt','var/t1692/navigation.js','var/t1692/planMove.js.txt','var/t1692/input.json','var/t1692/result.json','var/t1692/REVIEW.md','var/t1692/sources.json']
a={'status':'finite_helper_default_and_goal33_equivalence_verified','default_expression_byte_identical':True,'goal33_expression_equals_original_diagnostic_replacement':True,'other_module_ast_unchanged':True,'walker_limit':4,'invalid_true_type_budgets_rejected':rejected,'source_sha256':{p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in paths}}
(O/'independent-checks.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(a,indent=2))
