"""T1291 final AST-only probes; never import or run either envelope."""
import ast
import datetime as dt
from copy import deepcopy
import hashlib,json
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'var/t1291'
p=ROOT/'var/t1290_observe_strength.py'; source=p.read_text(); tree=ast.parse(source)
def require(ok,message):
 if not ok: raise AssertionError(message)
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
cl=next(n for n in ast.walk(main) if isinstance(n,ast.ClassDef) and n.name=='ObserveOnly')
methods={n.name:n for n in cl.body if isinstance(n,ast.FunctionDef)}
checks=[]
def check(name,fn,reject=False):
 try:fn()
 except AssertionError:
  if not reject:raise
 else:
  if reject:raise AssertionError('Accepted '+name)
 checks.append(name)
calls=[n for n in main.body if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='require' and isinstance(n.value.args[-1],ast.Constant) and n.value.args[-1].value in ('Exact observer lease','Fresh finite observer')]
code=compile(ast.Module(body=calls,type_ignores=[]),'lease_requirements','exec')
now=dt.datetime(2026,12,10,tzinfo=dt.timezone.utc)
lease=dict(owner='root',status='active',purpose='test',character='arlen1707',slot=0,phase='observation',max_logins=1,max_business=0,max_resync=1,max_seconds=600,gateway_pid=123,before_offline_epoch=825,issued_at_utc=now.isoformat(),expires_at_utc=(now+dt.timedelta(seconds=600)).isoformat())
def leasecheck(changes):
 l=lease|changes
 exec(code,dict(ROOT=ROOT,OUT='var/t1291/not-created',PURPOSE='test',dt=dt,require=require,lease=l,now=now,issued=dt.datetime.fromisoformat(l['issued_at_utc']),expires=dt.datetime.fromisoformat(l['expires_at_utc']),runtime={'attested_at_utc':now.isoformat()}))
check('valid exact 600-second UTC lease',lambda:leasecheck({}))
for name,changes in [('bool slot',{'slot':False}),('bool login budget',{'max_logins':True}),('float seconds',{'max_seconds':600.0}),('one-hour expiry',{'expires_at_utc':(now+dt.timedelta(hours=1)).isoformat()}),('non-UTC offset',{'issued_at_utc':'2026-12-10T08:00:00+08:00','expires_at_utc':'2026-12-10T08:10:00+08:00'})]:
 check('reject '+name,lambda c=changes:leasecheck(c),True)
# Execute only final protect method with pure asset comparator replaced by a recorder.
ns=dict(require=require,deepcopy=deepcopy,asset_observation=lambda *a:{'downstream_called':True})
exec(compile(ast.Module(body=[methods['protect']],type_ignores=[]),'protect_only','exec'),ns)
r=json.loads((ROOT/'var/t1279-prepared01/report.json').read_text()); s=next(q['state'] for q in r['steps'] if q['step']=='refined_fresh')
def protection(mutator):
 x=SimpleNamespace(initial=deepcopy(s),previous=deepcopy(s),report={},save=lambda:None)
 candidate=deepcopy(s);mutator(candidate);ns['protect'](x,candidate,'probe')
check('unchanged actual824 state reaches full downstream asset guard',lambda:protection(lambda s:None))
for name,fn in [('cell',lambda s:s['world']['player'].__setitem__('cell',[1,1])),('budget',lambda s:s['world']['player'].__setitem__('budget',99)),('map',lambda s:s['world'].__setitem__('map','111')),('latest budget',lambda s:next(v for v in s['latest'] if v['slot']==0).__setitem__('budget',99)),('moving target',lambda s:next(v for v in s['latest'] if v['slot']==0).__setitem__('target',[1,1]))]:
 check('reject changed '+name,lambda f=fn:protection(f),True)
pre=ast.get_source_segment(source,methods['prewrite']); state=ast.get_source_segment(source,methods['state']); close=ast.get_source_segment(source,methods['close']); snap=ast.get_source_segment(source,methods['snapshot'])
assert "not self.cleanup_only or path in ('/api/logout','/api/characters/cancel')" in pre
assert "self.cleanup_only=True" in state and "self.adopt(s,proof['epoch']);auto['accepted']=True" in state
assert "lambda s:self.auto_cleanup['accepted'],timeout=40" in close and 'self.ownership_anchor=None' in close
assert "npc300_boundary('fresh',None,s);self.anchor(s)" in snap
checks.append('static early ownership anchor, authenticated auto-recovery adoption, cleanup-only dispatch, accepted-close wait')
result={'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'checks':checks,'count':len(checks),'scope':'Selected lease/protect AST only; static cleanup; no wrapper import or entry execution; downstream asset comparator mocked only in focused protect test'}
(OUT/'final-probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
