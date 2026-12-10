"""Actual02 AST/helper checks, never invoke main/import wrappers/network."""
import ast,sys,json,hashlib,tarfile
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from tree_handoff_flow import asset_observation as protected_assets
from refined_attack_assets import asset_observation
from pet_summon_session import strict_equal
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def require(ok,msg):
 if not ok:raise AssertionError(msg)
path=ROOT/'var/t1176_root_runner02.py';pin=sha(path);tree=ast.parse(path.read_text());ns=dict(ROOT=ROOT,sha=sha,read=read,require=require,SimpleNamespace=SimpleNamespace,json=json,deepcopy=deepcopy,strict_equal=strict_equal)
def extract(name):
 node=next(n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name);exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns);return ns[name]
extract('json_equal');config=extract('config');reviewed=extract('reviewed_loading');checks=[]
def check(n,c):assert c,n;checks.append(n)
r,a,ref=reviewed();check('actual full loading/acquisition bindings',ref['anchor_step']=='refined_fresh')
acq=read(ROOT/'var/t1176-acquire01/report.json');initial=next(q['state'] for q in acq['steps'] if q['step']=='refined_fresh');final=acq['steps'][-1]['state'];anchor=r['steps'][2]['state'];same=r['steps'][3]['state']
evidence=asset_observation(initial,final,anchor,acq['refined_attack_receipts']);check('root audited acquisition bridge equals independent actual',evidence==a['acquisition_to_loading'])
protected_assets(anchor,anchor,same);check('real801 fresh tosameentry failed_current valid',True)
try:protected_assets(final,final,anchor)
except AssertionError as e:check('old cached final still rejected',str(e)=='Unknown or unbounded item timer')
else:raise AssertionError('cached guard unexpectedly passed')
# Reads are isolated copies for counterexamples; SHA remains original file evidence.
for case in ('business','not_failed','not_offline','wrong_report_sha','wrong_raw_sha','wrong_acquisition_sha'):
 rr,aa=deepcopy(r),deepcopy(a)
 if case=='business':rr['requests'].insert(2,dict(path='/api/inventory/enchant',http_status=200))
 elif case=='not_failed':rr['status']='passed'
 elif case=='not_offline':rr['ended_offline']=False
 elif case=='wrong_report_sha':aa['report_sha256']='0'*64
 elif case=='wrong_raw_sha':aa['raw_sha256']='0'*64
 else:aa['acquisition_reference']['report_sha256']='0'*64
 ns['read']=lambda p,rr=rr,aa=aa:deepcopy(rr if Path(p).name=='report.json' else aa)
 try:reviewed()
 except AssertionError:check('reject '+case,True)
 else:raise AssertionError(case)
ns['read']=read
class Base:
 def npc300_boundary(self,*a):self.adopted=True
ns.update(Base=Base,cfg=config('prepared'),runtime=dict(acquisition_reference=deepcopy(a['acquisition_reference']),loading_reference=deepcopy(ref)))
Ref=extract('RefinedOwned')
def boundary(s,expected):
 x=object.__new__(Ref);x.initial=None;x.previous=None;x.receipts=[];x.report={};x.adopted=False;x.exact=lambda *a:None;x.asset_gate=lambda *a:None;x.anchor=lambda *a:None
 try:x.refined_attack_boundary('fresh',None,s)
 except AssertionError:
  assert not expected and x.adopted and x.initial is None;return
 assert expected and x.initial==s and x.report['acquisition_fresh_mapping']['before_epoch']==799 and x.report['acquisition_fresh_mapping']['timer_anchor_epoch']==801 and x.report['acquisition_fresh_mapping']['loading_reference']==ref
boundary(same,True);check('actual boundary uses801 anchor preserves799 provenance',True)
ns['runtime']['loading_reference']['raw_sha256']='0'*64;boundary(same,False);check('runtime loading reference tamper rejected before baseline',True);ns['runtime']['loading_reference']=deepcopy(ref)
for name in ('gold','876','raw'):
 s=deepcopy(same)
 if name=='gold':s['world']['player']['gold']-=1
 elif name=='876':s['world']['inventory']['pocket']['15']['count']-=1
 else:s['world']['pets']['1:0']['record_hex']='00'+s['world']['pets']['1:0']['record_hex'][2:]
 boundary(s,False);check('fresh '+name+' rejected',True)
# Only actual prepare prepared branch, not attest/runtime writing/main.
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main');prepare=next(n for n in main.body if isinstance(n,ast.If) and ast.unparse(n.test)=="sys.argv[1] == '--prepare'");branch=next(n for n in prepare.body if isinstance(n,ast.If) and ast.unparse(n.test)=="cfg.mode == 'prepared'");code=compile(ast.Module(body=branch.body,type_ignores=[]),'prepared-branch','exec')
env=dict(ns,s=deepcopy(r['terminal_state']),r={});exec(code,env);check('exact802 successor accepted',env['r']['loading_reference']==ref)
env=dict(ns,s=deepcopy(acq['terminal_state']),r={})
try:exec(code,env)
except AssertionError:check('old800 successor rejected',True)
else:raise AssertionError('stale predecessor accepted')
check('only prepared output02 unchanged600 oneenchant oneresync nootherbusiness',str(config('prepared').out).endswith('prepared02') and str(config('acquire').out).endswith('acquire01') and config('prepared').budget==dict(max_logins=1,max_moves=0,max_gp=0,max_return=0,max_buy=0,max_enchant=1,max_resync=1,max_seconds=600))
archive=ROOT/'docs/evidence/t1176-prepared01-zero-business/execution-source.tar.gz'
with tarfile.open(archive) as t:
 members={m.name:m for m in t.getmembers()};check('570 original source archive member hashes',set(members)==set(r['source_sha256']) and all(hashlib.sha256(t.extractfile(m).read()).hexdigest()==r['source_sha256'][n] for n,m in members.items()))
check('wrapper unchanged throughout review',sha(path)==pin)
result=dict(status='passed',wrapper_sha256=pin,checks=checks,loading_reference=ref,original_execution_archive_sha256=sha(archive),bounds=['Actual AST branches, original artifacts and unchanged complete asset helpers; no main/auth/network/browser','Auth adopt mocked solely to confirm owned cleanup retained on asset rejection','Sameentry actual801 snapshot validates asset leg only, not a new authentication or permission','Original failure and prior audit files unchanged'])
(OUT/'addendum-result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
