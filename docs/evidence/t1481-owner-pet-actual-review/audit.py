"""T1481 offline original evidence audit; no root runner/attest import or transport."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from datetime import datetime
import hashlib,importlib.util,json,math,struct,subprocess,sys,tarfile
R=Path(__file__).resolve().parents[2];D=R/'var/t1477-cast01';O=R/'var/t1481';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def eq(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
r=read(D/'report.json');runtime=read(R/'var/t1477-runtime01.json');active=read(R/'var/t1477-lease01-active.json');released=read(R/'var/t1477-lease01.json');deployment=read(R/'var/t1478-deployment01.json');offline=read(D/'offline-after.json')
initial_hashes={str(p.relative_to(R)):sha(p) for p in [D/'report.json',D/'packets.ndjson',D/'execution-sources.tar.gz',D/'root-audit.json',D/'root-replayed-assets.json',D/'offline-after.json',R/'var/t1477-runtime01.json',R/'var/t1477-lease01-active.json',R/'var/t1477-lease01.json',R/'var/t1478-deployment01.json']}
assert r['status']=='observed_requires_root_review' and r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] is True and r['normal_close_verified'] is True and r['ended_offline'] is True
source=r['source_sha256'];assert len(source)==611 and source==runtime['driver_source_sha256']
archive={}
with tarfile.open(D/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert len(members)==len(set(m.name for m in members))==611 and set(m.name for m in members)==set(source)
 assert sum(m.size for m in members)<256*1024*1024
 for m in members:
  assert m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts
  b=tf.extractfile(m).read();assert hashlib.sha256(b).hexdigest()==source[m.name];archive[m.name]=b
commit=r['source_commit'];assert commit==runtime['execution_source_commit']==deployment['source_commit']==runtime['source_commit']=='af15487f01c2fa5b340ba367e564fa6b74eb3108'
tracked=set(subprocess.check_output(['git','ls-tree','-rz','--name-only',commit],cwd=R).decode().split('\0'))
selected=sorted(set(source)&tracked)
data=subprocess.run(['git','cat-file','--batch'],input=''.join(commit+':'+p+'\n'for p in selected).encode(),stdout=subprocess.PIPE,check=True,cwd=R).stdout
cursor=0
for p in selected:
 end=data.index(b'\n',cursor);header=data[cursor:end].split();assert header[1]==b'blob';size=int(header[2]);b=data[end+1:end+1+size];assert b==archive[p],p;cursor=end+size+2
assert cursor==len(data)
assert runtime['deployment_sha256']==sha(R/'var/t1478-deployment01.json')
deployment_extra=[]
for p,h in deployment['source_sha256'].items():
 if p in source:assert source[p]==h
 else:
  assert p.startswith('gateway/') and Path(p).suffix=='.json' and sha(R/p)==h
  deployment_extra.append(dict(path=p,sha256=h,scope='deployment data; outside611 executable-source archive'))
# Only import verified pure helpers, never root wrappers or auth/attest entry scripts.
for p in ('tests/browser/test_self_effect_family_live.py','var/t1475/owner_pet_positive_assets.py','var/t1436/continuation.py','var/t1413/asset_guard.py'):
 assert sha(R/p)==source[p]
import test_self_effect_family_live as flow
from skill_cast import skill_alarm
from owner_pet_positive_intent import OwnerPetPositive
from entry import map_entry
from gameplay import inventory_entry
from test_pet_target_live import origin_bytes

def load(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
asset=load('t1481_asset','var/t1475/owner_pet_positive_assets.py');history=load('t1481_history','var/t1436/continuation.py')
raw=(D/'packets.ndjson').read_bytes();assert raw.endswith(b'\n')and sha(D/'packets.ndjson')==r['raw_sha256'];rows=[json.loads(l)for l in raw.splitlines()]
assert len(rows)==78
assert all(x['epoch']==880 and type(x['received_ms'])in(int,float)and math.isfinite(x['received_ms'])and r['clock_start']['monotonic_ms']<=x['received_ms']<=r['clock_end']['monotonic_ms']for x in rows)
assert [x['received_ms']for x in rows]==sorted(x['received_ms']for x in rows)
states={x['step']:x['state']for x in r['steps']};assert len(states)==len(r['steps'])
fresh=states['fresh_complete'];last=states['before_normal_close'];dispatch=r['actual_dispatch_before'];result=states['owner_pet_positive_result_candidate'];refreshed=states['owner_pet_positive_reloaded']
flow.owner_pet_positive_http_budget(r['requests'],final=True)
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/skill/owner-pet-positive','/api/logout']
body=r['requests'][2]['body'];assert body['epoch']==880 and body['expected']==dict(skill=2,level=7,mp=915)
assert body['target']==dict(kind=0,id=22,entry_generation=4,generation=1,resource=543,level=200)
assert fresh['epoch']==dispatch['epoch']==result['epoch']==last['epoch']==refreshed['epoch']==880
ops=Counter(x['data'][:2]for x in rows);assert ops['66']==ops['68']==ops['43']==ops['44']==ops['4a']==ops['99']==1 and ops['67']==8 and ops['46']==2
# Additional direct packet decoding, independent of stored proof/boolean.
entry=map_entry(bytes.fromhex(next(x['data']for x in rows if x['data'].startswith('66'))),next(x['received_ms']for x in rows if x['data'].startswith('66')))
assert entry['player']['name']=='arlen1707' and entry['map']=='057' and entry['player']['stats'][11]==915
inv=inventory_entry(bytes.fromhex(next(x['data']for x in rows if x['data'].startswith('68'))));assert eq(inv,fresh['world']['inventory'])and eq(inv,last['world']['inventory'])
origin67=sorted(bytes.fromhex(x['data'])[1:]for x in rows if x['data'].startswith('67'))
assert origin67==sorted(origin_bytes(p)for p in fresh['world']['pets'].values())==sorted(origin_bytes(p)for p in last['world']['pets'].values())
owner_mp=[];mp=915;alarms=[]
for i,x in enumerate(rows):
 b=bytes.fromhex(x['data'])
 if b[:3]==b'\xbd\x03\x0b':
  assert len(b)==5;value=int.from_bytes(b[3:],'little');owner_mp.append(dict(captured_index=i,received_ms=x['received_ms'],before=mp,after=value));mp=value
 if b[0]==0x99:alarms.append(dict(captured_index=i,received_ms=x['received_ms'],parsed=skill_alarm(b)))
assert [(d['before'],d['after'])for d in owner_mp]==[(915,855),(855,877)]
assert len(alarms)==1 and owner_mp[0]['received_ms']>dispatch['bridge_ms'] and owner_mp[0]['received_ms']<alarms[0]['received_ms']<=result['bridge_ms']
assert last['world']['player']['stats'][11]==877
proof=flow.owner_pet_positive_proof(states['owner_pet_positive_before_cast'],result,body,rows)
assert eq(proof,r['owner_pet_positive_receipt'])
rootproof=flow.owner_pet_positive_proof(dispatch,states['owner_pet_positive_before_root_close'],body,rows);assert eq(rootproof,r['root_dispatch_receipt'])
assert proof['receipt']['status']=='result_observed'and proof['receipt']['effect_observed']is False
historical=history.historical_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);assert eq(historical,r['historical_three_active_mapping'])
# Reconstruct chronologically with authentic HTTP prefixes, not future logout at fresh.
observed=[(x['step'],x['state'])for x in r['steps']if x['state'].get('world')and x['state']['phase']=='online']+ [('actual_dispatch_before',dispatch)]
observed.sort(key=lambda x:x[1]['bridge_ms']);g=asset.OwnerPetPositiveAssets(fresh,rows);checks=[]
for label,s in observed:
 if s['bridge_ms']>=result['bridge_ms']:g.cast=proof
 checks.append(dict(label=label,proof=g.observe(s,rows,requests=r['requests'][:3 if g.cast else 2])))
assert eq(g.previous,last)
tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms']);assert tail['raw']==[]
# Compare root's derived results only after independent reconstruction.
rootreplay=read(D/'root-replayed-assets.json');assert eq([c['proof']for c in checks],rootreplay['checks'])and eq(historical,rootreplay['history'])and eq(tail,rootreplay['tail'])
assert r['owner_pet_positive_cancel_zero_POST']is True and r['hard_refresh_zero_POST']is True
assert eq(states['owner_pet_positive_before_root_close']['packet_counts'],refreshed['packet_counts'])
assert eq(refreshed['world']['skill_operation'],proof['receipt'])and eq(last['world']['skill_operation'],proof['receipt'])
assert all(s['packet_counts'].get('zone:send:152',0)==(0 if s['bridge_ms']<owner_mp[0]['received_ms']else 1)for _,s in observed)
auth=r['authentication_boundaries'];assert len(auth)==1
ab=auth[0];assert ab['context']==dict(epoch=880,retry=0,last_close=None)and ab['selection_id']==r['requests'][1]['body']['selection_id']and ab['cleanup_only']is False and ab['manager_rejections']==ab['authentication_timeouts']==0
assert [e['id']for e in ab['events']]==sorted(set(e['id']for e in ab['events']))
assert sum(e.get('stage')=='manager_auth'and e.get('result')==1 and e.get('shape')=='valid'for e in ab['events'])==1
assert fresh['transport']['zone_connections']==1 and not fresh['transport']['handoffs']and fresh['retry']==0
terminal=r['terminal_state'];assert terminal['epoch']==881 and terminal['transport']['last_close']==dict(epoch=880,complete=True,roles=['login','manager','zone'])
for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert eq(terminal[k],offline[k])
assert terminal['phase']=='offline'and terminal['world']is None and terminal['latest']==[]and terminal['pending']is None and terminal['ready']is False and terminal['connected']is False
assert terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]
assert active['status']=='active'and released['status']=='released'and released['offline_epoch']==881
assert active['runtime_sha256']==sha(R/'var/t1477-runtime01.json')and r['root_lease_sha256']==sha(R/'var/t1477-lease01-active.json')
assert r['root_runtime_sha256']==active['runtime_sha256']and active['wrapper_sha256']==source['var/t1477_cast.py']and active['script_sha256']==source['var/t1060_root_runner.py']
assert released['report_sha256']==sha(D/'report.json')and released['raw_sha256']==sha(D/'packets.ndjson')and released['audit_sha256']==sha(D/'root-audit.json')
for k,v in active.items():
 if k!='status':assert eq(v,released[k])
start,end=(datetime.fromisoformat(r[k])for k in ('observed_start_utc','observed_end_utc'));elapsed=(end-start).total_seconds();mono=(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000
assert 0<=elapsed<=240 and abs(elapsed-mono)<=1 and datetime.fromisoformat(active['issued_at_utc'])<=start<end<=datetime.fromisoformat(active['expires_at_utc'])
assert all(sha(R/p)==h for p,h in initial_hashes.items())
audit=dict(status='independent_owner_pet_positive_first_cast_verified',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=611,deployment_extra=deployment_extra,git_matching_tracked_sources=len(selected),source_commit=commit,raw_count=len(rows),raw_opcodes=dict(ops),actual_epoch=880,offline_epoch=881,lease_released=True,normal_close_verified=True,HTTP_count=4,cast_count=1,owner_mp=owner_mp,success99=alarms,complete_asset_snapshots=len(checks),authentication_report_binding_verified=True,pet_vitals=[dict(key=k,resource=v['resource'],fresh=v['stats'][10:14],last=last['world']['pets'][k]['stats'][10:14])for k,v in fresh['world']['pets'].items()],eight_original_pet_records_verified=True,inventory_full_equal=True,original_tail_count=0,elapsed_seconds=elapsed,hard_refresh_zero_POST=True,cancel_zero_POST=True,effect_verified=False,persistence_verified=False,completed_recovery_verified=False,global_pet_vital_rollback_resolved=False,limitations=['No independent auth-journal replay; authentication proof/transport snapshots/lease closure were cross-bound, not re-connected.','Private TX98 bytes are not captured; unique send152 counter plus exact HTTP/model receipt are the write evidence.','Cancel/refresh zero POST is established from request journal and state counters, not a separate browser network trace.','Shared production asset/reducer/proof implementations were replayed; direct packet/count/source checks supplement but do not eliminate shared-code risk.'])
(O/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n');(O/'replayed-assets.json').write_text(json.dumps(dict(checks=checks,history=historical,tail=tail),ensure_ascii=False,indent=2)+'\n');(O/'input-sha256.json').write_text(json.dumps(initial_hashes,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in ('status','source_count','git_matching_tracked_sources','raw_count','complete_asset_snapshots','offline_epoch','elapsed_seconds','owner_mp')},indent=2))
