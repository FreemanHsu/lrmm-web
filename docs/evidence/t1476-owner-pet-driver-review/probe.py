"""Pure review probes; never instantiate browser/session or run a live entry."""
from pathlib import Path
import ast,copy,hashlib,importlib.util,json
R=Path(__file__).resolve().parents[2]; O=Path(__file__).resolve().parent
paths=['var/t1473/owner_pet_positive_mode.py','var/t1473/check.py','web/owner-pet-positive-ui.js','tests/browser/live_owned_session.py','var/t1060_root_runner.py','gateway/bridge.py','tests/browser/counter_learning_assets.py']
def hashes():return {p:hashlib.sha256((R/p).read_bytes()).hexdigest() for p in paths}
start=hashes()
s=importlib.util.spec_from_file_location('t1473_review_fixture',R/'var/t1473/check.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
results=[]
for name,delta,expected in [('original_synthetic',1,True),('same_integer_ms_distinct_float',.125,True),('exact_float_timestamp_tie',0,False)]:
 b,a,body,rows=f.setup();rows[0]['received_ms']=b['bridge_ms']+delta
 saved=copy.deepcopy((b,a,body,rows));error=None
 try:f.env['owner_pet_positive_proof'](b,a,body,rows);accepted=True
 except AssertionError as e:accepted=False;error=str(e)
 assert accepted==expected and saved==(b,a,body,rows)
 results.append(dict(case=name,accepted=accepted,expected=expected,error=error,synthetic=True))
# Execute only close's first ownership checks, reset and state fetch. No auth/network body.
t=ast.parse((R/'var/t1060_root_runner.py').read_text());close=next(n for n in ast.walk(t) if isinstance(n,ast.FunctionDef) and n.name=='close')
reset=next(i for i,n in enumerate(close.body) if isinstance(n,ast.Assign) and any(isinstance(z,ast.Attribute) and z.attr=='armed' for z in n.targets))
subset=ast.FunctionDef(name='prefix',args=close.args,body=copy.deepcopy(close.body[:reset+2]),decorator_list=[])
ns={'require':f.env['require']};exec(compile(ast.fix_missing_locations(ast.Module(body=[subset],type_ignores=[])),'<only existing close prefix>','exec'),ns)
class Session:
 owned=True;armed=('/api/skill/owner-pet-positive',{},True)
 report={'requests':[{'path':'/api/login'},{'path':'/api/characters/select'}]}
 def state(self):assert self.armed is None;self.state_read=True;return {}
x=Session();ns['prefix'](x);assert x.armed is None and x.state_read
results.append(dict(case='root_close_clears_unconsumed_arm_before_state',passed=True,scope='actual AST prefix only; not full authentication/close'))
assert hashes()==start
(O/'probe.json').write_text(json.dumps(dict(synthetic=True,results=results,source_sha256=start,source_unchanged=True),indent=2)+'\n')
print(json.dumps(results,indent=2))
