"""T1176 finite AST-only review. No main/browser/process/network actions."""
import ast,sys,json,hashlib,tarfile,datetime as dt
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from tree_handoff_flow import asset_observation,EXISTING_TIMERS
from pet_view import PetView
from pet_summon_session import strict_equal
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def require(ok,msg):
 if not ok:raise AssertionError(msg)
path=ROOT/'var/t1176_root_runner01.py';pin=sha(path);tree=ast.parse(path.read_text());checks=[]
def extract(name,env):
 n=next(n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name==name)
 exec(compile(ast.Module(body=[n],type_ignores=[]),str(path),'exec'),env);return env[name]
class Base:
 def npc300_boundary(self,*args):self.adopted=True
 def prewrite(self,*args,**kwargs):self.delegated=True
ns=dict(Base=Base,require=require,deepcopy=deepcopy,json=json,ROOT=ROOT,sha=sha,read=read,SimpleNamespace=SimpleNamespace,dt=dt,strict_equal=strict_equal)
extract('json_equal',ns);config=extract('config',ns);ns['cfg']=config('acquire');Ref=extract('RefinedOwned',ns)
rp=ROOT/'var/t1170-acquire01/report.json';ap=rp.parent/'root-return-prefix-audit.json';r=read(rp);audit=read(ap)
ref=dict(report_sha256=sha(rp),audit_sha256=sha(ap));ns['runtime']={'return_prefix_reference':ref}
prior=next(q['state'] for q in r['steps'] if q['step']=='root_failed_current');saved=deepcopy(prior)
fresh=deepcopy(prior);fresh['epoch']+=2;fresh['entry_generation']+=1;fresh['bridge_ms']+=2000;fresh['packet_counts']={}
for group,rows in fresh['world']['inventory'].items():
 for row in rows.values():
  if (group,row['item']) in EXISTING_TIMERS:row['duration']-=1

def mutate_pet(s,offset):
 p=s['world']['pets']['1:0'];raw=bytearray.fromhex(p['record_hex']);raw[offset]^=1
 public=PetView.from_packet(b'\x67'+bytes(raw)).public()
 s['world']['pets']['1:0']=dict(public['view'],generation=p['generation']+1,origin=public['origin'],projection_revision=public['revision'],provenance=public['provenance'],stats_current=public['stats_current'],record_hex=bytes(raw).hex(),raw_hash=public['origin']['raw_hash'])
mutate_pet(fresh,96)
def boundary(s,expected):
 x=object.__new__(Ref);x.initial=None;x.previous=None;x.receipts=[];x.report={};x.adopted=False;x.exact=lambda s:None;x.asset_gate=lambda *a:None;x.anchor=lambda *a:None
 try:x.refined_attack_boundary('fresh',None,s)
 except AssertionError as e:
  assert not expected and x.adopted and x.initial is None;return str(e)
 assert expected and x.initial==s;return 'accepted'
checks.append(dict(case='actual failed797 -> fresh799 synthetic counters/timers/packetlocal96',result=boundary(fresh,True)))
for case in ('wrong_map','gold','other_item','pet_raw92','timer_excess','source876','scroll_replayed'):
 s=deepcopy(fresh)
 if case=='wrong_map':s['world']['map']='111'
 elif case=='gold':s['world']['player']['gold']-=1
 elif case=='other_item':s['world']['inventory']['pocket']['10']['count']+=1
 elif case=='pet_raw92':mutate_pet(s,92)
 elif case=='source876':s['world']['inventory']['pocket']['15']['count']-=1
 elif case=='scroll_replayed':s['world']['inventory']['pocket']['1']['count']-=1
 else:
  next(row for g,rows in s['world']['inventory'].items() for row in rows.values() if (g,row['item']) in EXISTING_TIMERS)['duration']-=100
 checks.append(dict(case=case,rejected=boundary(s,False)))
for field in ref:
 old=ref[field];ref[field]='0'*64;checks.append(dict(case=field,rejected=boundary(fresh,False)));ref[field]=old
# Execute actual prepare acquire fragment only: reads original artifacts; attest/subprocess/main never run.
main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
prepare=next(n for n in main.body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare) and ast.unparse(n.test)=="sys.argv[1] == '--prepare'")
branch=next(n for n in prepare.body if isinstance(n,ast.If) and ast.unparse(n.test)=="cfg.mode == 'acquire'")
fragment=compile(ast.Module(body=branch.body,type_ignores=[]),'actual-prepare-reference','exec')
def preparation(s,expected):
 env=dict(ns,s=s,r={})
 try:exec(fragment,env)
 except AssertionError as e:
  assert not expected;return str(e)
 assert expected and env['r']['return_prefix_reference']==ref;return 'accepted'
checks.append(dict(case='actual failed prefix/audit/exact offline798',result=preparation(deepcopy(r['terminal_state']),True)))
s=deepcopy(r['terminal_state']);s['epoch']+=1;checks.append(dict(case='changed offline predecessor',rejected=preparation(s,False)))
# Actual prewrite executes disallowed-path/cap/lease/map branches; mocks only old owned parent and downstream asset gate.
ns.update(SELF='var/t1176_root_runner01.py',a=SimpleNamespace(lease_sha256='lease-sha'),lease={'wrapper_sha256':pin,'expires_at_utc':(dt.datetime.now(dt.timezone.utc)+dt.timedelta(seconds=600)).isoformat()},sha=lambda p:pin if Path(p)==path else 'lease-sha',flow=SimpleNamespace(refined_current=lambda s,maps:require(s['world']['map'] in maps,'map rejected')))
ns['cfg']=SimpleNamespace(mode='acquire',lease=Path('/private/tmp/no-lease-read'))
def prewrite(pathname,s,requests,expected):
 x=object.__new__(Ref);x.report={'requests':requests,'errors':[]};x.cleanup_only=False;x.recovery=None;x.initial=prior;x.exact=lambda *a:None;x.asset_gate=lambda *a:None;x.delegated=False
 body={'epoch':s['epoch'],'actors':[{'slot':0,'x':94,'y':107}]}
 try:x.prewrite(pathname,body,s)
 except AssertionError as e:
  assert not expected;return str(e)
 assert expected and x.delegated;return 'accepted'
for p in ('/api/inventory/use-return-scroll','/api/npc/select','/api/npc/open','/api/inventory/enchant','/api/resync'):
 checks.append(dict(case='acquire forbids '+p,rejected=prewrite(p,fresh,[],False)))
checks.append(dict(case='12th057move',result=prewrite('/api/move',fresh,[{'path':'/api/move','body':{'epoch':fresh['epoch']}}]*11,True)))
checks.append(dict(case='13thmove',rejected=prewrite('/api/move',fresh,[{'path':'/api/move','body':{'epoch':fresh['epoch']}}]*12,False)))
s=deepcopy(fresh);s['world']['map']='003';checks.append(dict(case='003gate move',rejected=prewrite('/api/move',s,[],False)))
ns['lease']['expires_at_utc']=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(seconds=1)).isoformat();checks.append(dict(case='expired lease',rejected=prewrite('/api/move',fresh,[],False)))
assert config('acquire').budget==dict(max_logins=1,max_moves=12,max_gp=2500,max_return=0,max_buy=1,max_enchant=0,max_resync=0,max_seconds=600)
checks.append(dict(case='exact continuation budget',result='accepted'))
# Complete prewrite copy survives subsequent mutation; does not assert a dispatch occurred.
x=object.__new__(Ref);x.initial=prior;x.previous=prior;x.receipts=[];x.report={};x.save=lambda:None
ns['assets']=SimpleNamespace(asset_observation=lambda *a:{'mock':'record-copy-only'})
s=deepcopy(fresh);x.asset_gate(s,'arm_/api/move');x.asset_gate(s,'dispatch_/api/move');s['world']['player']['gold']=0
assert len(x.report['root_write_preimages'])==2 and all(e['state']['world']['player']['gold']==prior['world']['player']['gold'] for e in x.report['root_write_preimages'])
checks.append(dict(case='arm/dispatch independent full snapshots',result='accepted'))
assert prior==saved and sha(path)==pin
archive=ROOT/'docs/evidence/t1170-acquire01-return-prefix/execution-source.tar.gz'
with tarfile.open(archive) as t:
 members={m.name:m for m in t.getmembers()};assert set(members)==set(r['source_sha256'])
 actual={name:hashlib.sha256(t.extractfile(m).read()).hexdigest() for name,m in members.items() if m.isfile()}
 assert actual==r['source_sha256']
archiveproof=dict(status='passed',archive_sha256=sha(archive),members=len(actual),report_sha256=sha(rp),all_match_original_source_sha256=True,current_disk_not_required=True)
(OUT/'execution-source-archive-proof.json').write_text(json.dumps(archiveproof,indent=2)+'\n')
result=dict(status='passed',wrapper_sha256=pin,checks=checks,original_report_sha256=sha(rp),original_report_status=r['status'],bounds=['AST actual wrapper branches only; no wrapper main/import, auth/network/process/browser','Fresh entry synthetic from real797 final snapshot through actual PetView/asset helper','Unchanged owned authentication/cleanup covered by originalT1171 finite review; not rerun','No claim actual acquisition/purchase/enchant completed'])
(OUT/'continuation-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));print(json.dumps(archiveproof))
