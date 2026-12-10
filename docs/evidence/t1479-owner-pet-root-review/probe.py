"""AST-only wrapper scope integration, no root module import or live actions."""
from pathlib import Path
from types import SimpleNamespace
import ast,base64,copy,hashlib,importlib.util,json
R=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('review_fixture',R/'var/t1473/check.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
def funcs(path,names,env):
 t=ast.parse((R/path).read_text());ns=[n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name in names]
 exec(compile(ast.Module(body=ns,type_ignores=[]),path,'exec'),env)
env=dict(require=f.env['require'],base64=base64,GATES={})
funcs('tests/browser/test_pet_heal_live.py',{'complete'},env)
funcs('var/t1416/stationarity_scope.py',{'require','_stationary_seed','party_motion'},env)
env['math']=__import__('math');funcs('tests/browser/test_map113_live.py',{'current'},env)
b,a,body,rows=f.setup();proof=f.env['owner_pet_positive_proof'](b,a,body,rows)
b['world']['skill_operation']=None
original_error=None
try:env['current'](a,{'057':None},'arlen1707')
except AssertionError as e:original_error=str(e)
assert original_error=='Unresolved/unknown asset operation'
# Real current()/party guards retained; exact ownership checked only statically here.
class Parent:
 def scope(self,s):return env['current'](s,{'057':None},'arlen1707')
candidate=(OUT/'scope_candidate.py').read_text();tree=ast.parse(candidate)
cls=ast.ClassDef(name='Candidate',bases=[ast.Name(id='Parent',ctx=ast.Load())],keywords=[],body=tree.body,decorator_list=[])
ns=dict(Parent=Parent,require=f.env['require'],deepcopy=copy.deepcopy,base=SimpleNamespace(equal=lambda x,y:json.dumps(x,sort_keys=True,allow_nan=False)==json.dumps(y,sort_keys=True,allow_nan=False)))
exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'<candidate scope>','exec'),ns)
x=ns['Candidate']();x.assets=SimpleNamespace(cast=proof);saved=copy.deepcopy(a);x.scope(a);assert a==saved
results=[dict(case='original_legal_real_model_terminal',rejected=original_error),dict(case='candidate_proved_terminal',accepted=True,input_unchanged=True)]
for name,edit in [
 ('no_proof',lambda q,z:setattr(z.assets,'cast',None)),
 ('historical',lambda q,z:q['world']['skill_operation'].update(prior_session=True)),
 ('wrong_id',lambda q,z:q['world']['skill_operation'].update(request_id='other')),
 ('wrong_entry',lambda q,z:q.update(entry_generation=q['entry_generation']+1)),
 ('pending',lambda q,z:q['world']['skill_operation'].update(status='pending')),
 ('other_kind',lambda q,z:q['world']['skill_operation'].update(kind='self_effect')),
 ('map',lambda q,z:q['world'].update(map='111')),
 ('pickup',lambda q,z:q['world'].update(pickup_pending=True)),
 ('party_generation',lambda q,z:q['latest'][1].update(generation=999))]:
 q=copy.deepcopy(a);x.assets=SimpleNamespace(cast=copy.deepcopy(proof));edit(q,x)
 try:x.scope(q)
 except AssertionError:results.append(dict(case=name,rejected=True))
 else:raise AssertionError(name+' unexpectedly accepted')
(OUT/'scope-probe.json').write_text(json.dumps(dict(synthetic=True,scope='current/party plus candidate receipt gate; no authentication or live session',results=results),indent=2)+'\n')
print(json.dumps(results,indent=2))
