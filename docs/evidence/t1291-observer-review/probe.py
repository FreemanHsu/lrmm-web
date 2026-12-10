"""T1291 finite pure checks. No wrapper import or main/attest execution."""
import ast
from copy import deepcopy
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/t1291'
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from tree_handoff_flow import asset_observation

checks=[]
def require(ok,why='failed'):
    if not ok:raise AssertionError(why)
def record(name,value):checks.append(dict(name=name,result=value))
source=(OUT/'observer-first-read.py').read_text();tree=ast.parse(source)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
# Select only original two lease validation calls; never execute main itself.
calls=[]
for n in main.body:
    if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Name)and n.value.func.id=='require':
        if isinstance(n.value.args[-1],ast.Constant)and n.value.args[-1].value in ('Exact observer lease','Fresh finite observer'):calls.append(n)
env=dict(ROOT=ROOT,OUT='var/t1291/nonexistent',PURPOSE='test',dt=dt,require=require)
now=dt.datetime(2026,12,10,tzinfo=dt.timezone.utc)
env.update(now=now,lease=dict(owner='root',status='active',purpose='test',character='arlen1707',slot=False,phase='observation',
           max_logins=True,max_business=False,max_resync=True,max_seconds=600.0,issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(hours=1)).isoformat()),
           runtime=dict(attested_at_utc=now.isoformat()))
try:exec(compile(ast.Module(body=calls,type_ignores=[]),'selected_lease_require','exec'),env)
except AssertionError:record('first-read lease rejects aliases/one-hour expiry',True)
else:record('first-read lease rejects aliases/one-hour expiry',False)

# Reuse actual read-only snapshot only to test the legacy projection omission.
r=json.loads((ROOT/'var/t1279-prepared01/report.json').read_text())
s=next(q['state']for q in r['steps']if q['step']=='refined_fresh')
changed=deepcopy(s);changed['bridge_ms']+=1
changed['world']['player']['cell']=[1,1];changed['world']['player']['budget']+=1
asset_observation(s,s,changed)
record('legacy shared asset projection accepts changed cell/budget',True)

# Actual Base.close branch with fake methods; no Base factory/import/IO.
base=ast.parse((ROOT/'var/t1060_root_runner.py').read_text())
close=next(deepcopy(n)for n in ast.walk(base)if isinstance(n,ast.FunctionDef)and n.name=='close')
cls=ast.ClassDef(name='CloseProbe',bases=[],keywords=[],body=[close],decorator_list=[])
ns=dict(require=require)
exec(compile(ast.fix_missing_locations(ast.Module(body=[cls],type_ignores=[])),'extracted_base_close','exec'),ns)
x=ns['CloseProbe']();x.owned=True;x.armed=None;x.report={'requests':[]};x.context=dict(epoch=100,map='057')
x.recovery=None;x.last_npc_before=None;x.last_npc=None;x.state=lambda:dict(epoch=101,phase='online')
try:x.close()
except AssertionError as e:record('Base alone cannot close unexpected recovered owner',str(e))
else:raise AssertionError('Unexpected Base cleanup success')

observer=next(n for n in ast.walk(tree)if isinstance(n,ast.ClassDef)and n.name=='ObserveOnly')
methods={n.name:n for n in observer.body if isinstance(n,ast.FunctionDef)}
pre=ast.get_source_segment(source,methods['prewrite']);snap=ast.get_source_segment(source,methods['snapshot'])
record('zero-business allowlist excludes C3/buy/move',all(p not in pre for p in ('/api/inventory/enchant','/api/shop/buy','/api/move')))
record('fresh adopts Base before raw proof',snap.index("npc300_boundary('fresh'")<snap.index("refined_entry_proof"))
record('recovery adopts Base before raw proof/protect',snap.index("npc300_boundary('post_resync'")<snap.index("self.report['recovery_raw']"))
record('resync only after hard_refresh marker',"self.report.get('hard_refresh_no_replay') is True"in pre)
record('window-qualified hard reload predicate',"window.worldPreview?.live?.ready&&window.equipmentEnchantUI"in snap)
record('automatic state/anchor methods present in first read',all(k in methods for k in ('state','anchor')))
result=dict(scope='read-only AST requirements and legacy pure projection/cleanup',first_read_sha256=hashlib.sha256(source.encode()).hexdigest(),checks=checks)
(OUT/'probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
