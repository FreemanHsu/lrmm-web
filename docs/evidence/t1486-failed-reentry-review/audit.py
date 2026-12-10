"""Read-only actual882 audit and explicitly isolated cross-entry MP diagnosis."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from datetime import datetime
import ast,hashlib,importlib.util,json,math,subprocess,sys,tarfile
R=Path(__file__).resolve().parents[2];D=R/'var/t1484-completed01';O=R/'var/t1486';sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def eq(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
paths=[D/n for n in ['report.json','packets.ndjson','execution-sources.tar.gz','root-audit.json','root-replayed-current-entry.json','offline-after.json']]+[R/'var/t1484-lease01.json',R/'var/t1484-lease01-active.json',R/'var/t1484-runtime01.json',R/'var/t1477-cast01/report.json',R/'var/t1477-cast01/packets.ndjson']
hashes={str(p.relative_to(R)):sha(p)for p in paths};r=read(D/'report.json');runtime=read(R/'var/t1484-runtime01.json');released=read(R/'var/t1484-lease01.json');active=read(R/'var/t1484-lease01-active.json');offline=read(D/'offline-after.json')
assert r['status']=='failed'and r['failure']==dict(type='AssertionError',message='New66 owner differs from proven old tail; no guessed MP reset/regeneration')and not r['errors']
assert r['normal_close_verified'] is True and r['ended_offline']is True and r['source_hashes_stable']is True
source=r['source_sha256'];assert len(source)==597 and source==runtime['driver_source_sha256']
with tarfile.open(D/'execution-sources.tar.gz')as tf:
 ms=tf.getmembers();assert len(ms)==len({m.name for m in ms})==597 and {m.name for m in ms}==set(source)and sum(m.size for m in ms)<256*1024*1024
 for m in ms:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  assert hashlib.sha256(tf.extractfile(m).read()).hexdigest()==source[m.name]
for p in ['var/t1482/completed_assets.py','var/t1475/owner_pet_positive_assets.py','tests/browser/test_self_effect_family_live.py','var/t1413/asset_guard.py','var/t1417/partial_assets_budget_bridge.py']:assert sha(R/p)==source[p]
assets=load('t1486_completed','var/t1482/completed_assets.py');ref=assets.load_completed_reference()
raw=(D/'packets.ndjson').read_bytes();assert raw.endswith(b'\n')and sha(D/'packets.ndjson')==r['raw_sha256'];rows=[json.loads(x)for x in raw.splitlines()];assert len(rows)==70
assert all(x['epoch']==882 and math.isfinite(x['received_ms'])and r['clock_start']['monotonic_ms']<=x['received_ms']<=r['clock_end']['monotonic_ms']for x in rows)
assert [x['received_ms']for x in rows]==sorted(x['received_ms']for x in rows)
states={x['step']:x['state']for x in r['steps']};fresh=states['fresh_entry_candidate_unvalidated'];last=states['root_failed_current'];assert fresh['epoch']==last['epoch']==882
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707'and r['requests'][-1]['body']=={}
g=assets.same.OwnerPetPositiveAssets(fresh,rows);checks=[g.observe(s,rows,requests=r['requests'][:2])for s in(fresh,last)];tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms'])
# Direct raw owner facts, independent of root's audit and comparison flag.
raw66=[x for x in rows if x['data'].startswith('66')];assert len(raw66)==1
entry=assets.g.map_entry(bytes.fromhex(raw66[0]['data']),raw66[0]['received_ms']);pre=[x for x in rows if x['received_ms']<raw66[0]['received_ms']]
assert not any(bytes.fromhex(x['data'])[:2]in(b'\xbc\x03',b'\xbd\x03')for x in pre)
assert len(pre)==36 and all(x['data'][:2]=='bc'for x in pre)
assert ref['previous']['world']['player']['stats'][11]==877 and entry['player']['stats'][11]==fresh['world']['player']['stats'][11]==899 and last['world']['player']['stats'][11]==915
ownerbd=[x for x in rows if x['data'].startswith('bd03')];assert len(ownerbd)==1 and ownerbd[0]['data']=='bd030b9303'and raw66[0]['received_ms']<ownerbd[0]['received_ms']<=last['bridge_ms']
assert not any(x['data'].startswith('99')for x in rows)
assert len(tail['raw'])==3 and all(x['data'][:4]in('bd00','bd01','bd02')for x in tail['raw'])and tail['owner']['stats'][11]==915
assert all(s['packet_counts'].get('zone:send:152',0)==0 and assets.same.command_writes(s)=={'zone:send:100':1,'zone:send:105':1}for s in(fresh,last))
# Original comparator remains rejecting. Never normalize or rewrite stored snapshots.
kwargs=dict(tail_end_ms=ref['tail_end_ms'],intervals=[ref['previous_interval'],dict(start=r['clock_start']['utc'],end=r['fresh_clock']['utc'],source='actual_current_fresh')],current_start=r['clock_start'],current_fresh=r['fresh_clock'],receipt=ref['receipt'])
original_error=None
try:assets.compare(ref['previous'],ref['previous_rows'],fresh,rows,**kwargs)
except AssertionError as e:original_error=str(e)
assert original_error==r['failure']['message']
# Isolate ONE known ownerMP inequality in an in-memory function copy only.
# All remaining original comparator statements still execute. Its overall flag is false.
owner_gap={}
def diagnostic_owner_check(actual,expected):
 a,b=deepcopy(actual),deepcopy(expected)
 assert a['stats'][11]==899 and b['stats'][11]==877
 owner_gap.update(before_tail=877,new66=899,delta=22,natural_cause_verified=False,persistence_verified=False)
 b['stats'][11]=a['stats'][11]
 assert eq(a,b),'Additional owner field difference'
tree=ast.parse((R/'var/t1482/completed_assets.py').read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='compare');hits=0
for i,n in enumerate(fn.body):
 if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and any(isinstance(v,ast.Constant)and v.value==original_error for v in n.value.args):
  fn.body[i]=ast.Expr(value=ast.Call(func=ast.Name(id='diagnostic_owner_check',ctx=ast.Load()),args=[ast.Name(id='owner66',ctx=ast.Load()),ast.Name(id='expected',ctx=ast.Load())],keywords=[]));hits+=1
assert hits==1
updates=0
for n in ast.walk(fn):
 if isinstance(n,ast.keyword)and n.arg=='full_assets_verified':assert isinstance(n.value,ast.Constant)and n.value.value is True;n.value=ast.Constant(False);updates+=1
assert updates==1
saved=deepcopy((ref,fresh,rows));env=dict(assets.__dict__,diagnostic_owner_check=diagnostic_owner_check)
exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<diagnostic-only ownerMP isolation>','exec'),env)
diagnostic=env['compare'](ref['previous'],ref['previous_rows'],fresh,rows,**kwargs)
assert diagnostic['full_assets_verified']is False and saved==(ref,fresh,rows)
diagnostic.update(diagnostic_only=True,owner_mp_gap=owner_gap,other_cross_entry_protected_assets_verified=True,not_an_execution_guard=True)
# Only now compare independently rebuilt within-entry/tail to root outputs.
root=read(D/'root-audit.json');replay=read(D/'root-replayed-current-entry.json');assert eq(checks,replay['checks'])and eq(tail,replay['tail'])and eq(tail,root['tail'])
terminal=r['terminal_state'];assert terminal['epoch']==883 and terminal['phase']=='offline'and terminal['world']is None and terminal['pending']is None and terminal['latest']==[]and terminal['ready']is False and terminal['connected']is False
assert terminal['transport']['last_close']==dict(epoch=882,complete=True,roles=['login','manager','zone'])and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]
for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert eq(terminal[k],offline[k])
assert active['status']=='active'and released['status']=='released'and released['offline_epoch']==883
assert active['runtime_sha256']==sha(R/'var/t1484-runtime01.json')and r['root_lease_sha256']==sha(R/'var/t1484-lease01-active.json')and active['wrapper_sha256']==source['var/t1484_completed.py']
assert released['report_sha256']==sha(D/'report.json')and released['raw_sha256']==sha(D/'packets.ndjson')and released['audit_sha256']==sha(D/'root-audit.json')
for k,v in active.items():
 if k!='status':assert eq(v,released[k])
seconds=(datetime.fromisoformat(r['observed_end_utc'])-datetime.fromisoformat(r['observed_start_utc'])).total_seconds();assert 0<=seconds<=180 and abs(seconds-(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<=1
assert all(sha(R/p)==h for p,h in hashes.items())
a=dict(status='independent_zero_business882_verified_owner_mp_gap_retained',original_run_status='failed',original_failure=r['failure'],report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=597,raw_count=70,actual_epoch=882,offline_epoch=883,lease_released=True,normal_close_verified=True,business_POSTs=0,resync_POSTs=0,same_entry_complete_assets_verified=True,full_cross_entry_assets_verified=False,other_cross_entry_protected_assets_verified=True,owner_cross_entry_mp=owner_gap,owner_pre66_update_count=0,last_complete_step='root_failed_current',last_complete_owner_mp=915,tail_raw_count=3,tail_owner_mp=915,current_baseline_usable_with_explicit_debt=True,elapsed_seconds=seconds,pet_cross_entry_vitals=diagnostic['pet_vitals'],tail_pet_vitals=[dict(key=k,resource=p['resource'],last=last['world']['pets'][k]['stats'][10:14],tail=p['stats'][10:14])for k,p in tail['pets'].items()],completed_recovery_verified=False,effect_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False)
(O/'audit.json').write_text(json.dumps(a,ensure_ascii=False,indent=2)+'\n');(O/'cross-entry-diagnostic.json').write_text(json.dumps(diagnostic,ensure_ascii=False,indent=2)+'\n');(O/'current-entry-replay.json').write_text(json.dumps(dict(checks=checks,tail=tail),ensure_ascii=False,indent=2)+'\n');(O/'input-sha256.json').write_text(json.dumps(hashes,indent=2)+'\n')
print(json.dumps({k:a[k]for k in('status','source_count','raw_count','owner_cross_entry_mp','other_cross_entry_protected_assets_verified','last_complete_owner_mp','tail_raw_count','elapsed_seconds')},indent=2))
