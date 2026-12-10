"""Only the added offline predecessor gate; no wrapper import."""
import ast,json,hashlib
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1388';path=ROOT/'var/t1387_dye807_prepared.py';source=path.read_text();tree=ast.parse(source)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(value,message):
 if not value:raise AssertionError(message)
ns=dict(ROOT=ROOT,sha=sha,read=lambda p:json.loads(Path(p).read_text()),require=require)
for n in tree.body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id in ('PRIOR','PRIOR_PINS')for t in n.targets):exec(compile(ast.Module(body=[n],type_ignores=[]),'<constant>','exec'),ns)
n=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='predecessor_offline');exec(compile(ast.Module(body=[n],type_ignores=[]),'<offline-gate-only>','exec'),ns)
s=ns['read'](ROOT/ns['PRIOR'])['terminal_state'];ns['predecessor_offline'](deepcopy(s));checks=[dict(case='original terminal854/close852',result='accept')]
for name,change in [('later offline',lambda x:x.__setitem__('epoch',856)),('retry',lambda x:x.__setitem__('retry',x['retry']+1)),('entry generation',lambda x:x.__setitem__('entry_generation',x['entry_generation']+1)),('wrong close',lambda x:x['transport']['last_close'].__setitem__('epoch',853)),('online',lambda x:x.__setitem__('connected',True))]:
 v=deepcopy(s);change(v)
 try:ns['predecessor_offline'](v)
 except AssertionError:checks.append(dict(case=name,result='reject'))
 else:raise AssertionError(name)
old=ns['PRIOR_PINS'];ns['PRIOR_PINS']=dict(old);ns['PRIOR_PINS'][ns['PRIOR']]='0'*64
try:ns['predecessor_offline'](s)
except AssertionError:checks.append(dict(case='wrong pin',result='reject'))
else:raise AssertionError('wrong pin accepted')
result=dict(final_wrapper_sha256=sha(path),original_wrapper_sha256=sha(OUT/'wrapper-read01.py'),root_backup_sha256=sha(OUT/'root-before-offline-binding.py'),checks=checks)
assert result['original_wrapper_sha256']==result['final_wrapper_sha256']
# Verify the prior reviewed functions/classes did not change.
oldtree=ast.parse((OUT/'root-before-offline-binding.py').read_text())
for name in ('prior_fresh','build_session','sources'):
 get=lambda t:ast.dump(next(n for n in t.body if isinstance(n,ast.FunctionDef)and n.name==name),include_attributes=False)
 assert get(oldtree)==get(tree)
(OUT/'checks-after.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
