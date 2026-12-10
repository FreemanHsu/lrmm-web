"""Pure AST methods only. No wrapper import, main, transport or browser call."""
from pathlib import Path
from types import SimpleNamespace as NS
from copy import deepcopy
import ast,hashlib,json,datetime as dt
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1425';p=OUT/'root-reviewed01.py';source=p.read_text();tree=ast.parse(source)
def require(ok,msg):
 if not ok:raise AssertionError(msg)
# Fixed current historical artifacts only. No future returned artifact invented.
nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('sha','read','prior_reference')]
env=dict(Path=Path,hashlib=hashlib,json=json,ROOT=ROOT,require=require,m=NS(CHARACTER='1707120702'),PRIOR_PINS=json.loads((ROOT/'var/t1422-return-pins.json').read_text()))
exec(compile(ast.Module(body=nodes,type_ignores=[]),'prior-reference-ast','exec'),env)
before=env['prior_reference']();assert before['epoch']==860 and before['world']['map']=='111'
# Evaluate the exact original main finally statements with all effect sites fake.
outer=next(n for n in ast.walk(tree)if isinstance(n,ast.Try)and any(isinstance(q,ast.Try)and any(isinstance(v,ast.Expr)and isinstance(v.value,ast.Call)and ast.unparse(v.value.func)=='browser.close'for v in q.finalbody)for q in n.finalbody))
closed=[];writes=[];report=dict(status='failed',ended_offline=False)
def close():report.update(ended_offline=True,normal_close_verified=True)
def raw_failure(*a):raise AssertionError('synthetic raw boundary failure')
class FakePath:
 def __truediv__(self,s):return self
 def write_text(self,v):writes.append(v)
nenv=dict(x=NS(close=close),report=report,dt=dt,m=NS(complete_offset=raw_failure),raw=None,offset=0,require=require,OUT=FakePath(),browser=NS(close=lambda:closed.append(True)),json=json,hashlib=hashlib,sources=lambda:((),{}),source={})
exec(compile(ast.Module(body=deepcopy(outer.finalbody),type_ignores=[]),'finally-ast','exec'),nenv)
assert closed==[True] and len(writes)==2 and report['normal_close_verified']is True
assert report['status']=='failed' and report['raw_archive_error']=='AssertionError' and report['source_hashes_stable']is True
assert json.loads(writes[0])['root_action_required']is False and 'raw_archive_error'not in json.loads(writes[0])
assert json.loads(writes[1])['raw_archive_error']=='AssertionError'
# Independently fail source audit too: original business failure still survives.
closed.clear();writes.clear();report.clear();report.update(status='failed',ended_offline=False)
nenv['sources']=lambda:(_ for _ in ()).throw(ValueError('synthetic source audit failure'))
exec(compile(ast.Module(body=deepcopy(outer.finalbody),type_ignores=[]),'finally-ast','exec'),nenv)
assert len(writes)==2 and closed==[True] and report['status']=='failed' and report['source_hashes_stable']is False and report['source_audit_error']=='ValueError'
r=dict(wrapper_sha256=hashlib.sha256(source.encode()).hexdigest(),historical808_fixed_pins_pass=True,historical_epoch=before['epoch'],finally_probe=dict(synthetic=True,normalclose_in_memory=True,report_writes=2,browser_close_called=True,error='raw and independent source failures recorded; original business failure preserved'),wrapper_imported=False,main_executed=False,network_calls=0)
(OUT/'checks02.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
