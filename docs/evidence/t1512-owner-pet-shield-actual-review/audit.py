"""T1512 independent original evidence replay; no root/audit entry imports."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from datetime import datetime
import ast,hashlib,importlib.util,json,math,subprocess,sys,tarfile
R=Path(__file__).resolve().parents[2];D=R/'var/t1509-cast01';O=R/'var/t1512';sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def eq(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def require(v,message):
 if not v:raise AssertionError(message)
paths=[D/n for n in ('report.json','packets.ndjson','execution-sources.tar.gz','root-audit.json','root-replayed-assets.json','offline-after.json')]+[R/('var/'+p)for p in ('t1509-runtime01.json','t1509-lease01-active.json','t1509-lease01.json','t1509-pins.json','t1507-deployment01.json','t1507-startup01.json','t1507-stop-before.json','t1507-stop-after.json')]
initial={str(p.relative_to(R)):sha(p)for p in paths}
r=read(D/'report.json');runtime=read(R/'var/t1509-runtime01.json');active=read(R/'var/t1509-lease01-active.json');released=read(R/'var/t1509-lease01.json');deploy=read(R/'var/t1507-deployment01.json');startup=read(R/'var/t1507-startup01.json');pins=read(R/'var/t1509-pins.json');offline=read(D/'offline-after.json')
assert r['status']=='observed_requires_root_review'and r['actual_game_server']is True and r['synthetic_events']is False and r['errors']==[] and 'failure'not in r
for k in ('source_hashes_stable','normal_close_verified','ended_offline','within_root_budget','actual_one_cast','hard_refresh_zero_POST','owner_pet_positive_cancel_zero_POST','old_owner_mp_gap_retained'):assert r[k]is True
for k in ('effect_observed','completed_recovery_verified','persistence_verified','vital_rollback_resolved'):assert r[k]is False
source=r['source_sha256'];assert len(source)==603 and source==runtime['driver_source_sha256'];archive={}
with tarfile.open(D/'execution-sources.tar.gz')as tf:
 ms=tf.getmembers();assert len(ms)==len({m.name for m in ms})==603 and {m.name for m in ms}==set(source)and sum(m.size for m in ms)<256*1024*1024
 for m in ms:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  b=tf.extractfile(m).read();assert hashlib.sha256(b).hexdigest()==source[m.name];archive[m.name]=b
commit=r['source_commit'];assert commit==runtime['execution_source_commit']==active['source_commit']==deploy['source_commit']==runtime['source_commit']and commit.startswith('7b81d87c')
tracked=set(subprocess.check_output(['git','ls-tree','-rz','--name-only',commit],cwd=R).decode().split('\0'));selected=sorted(tracked&set(source))
data=subprocess.check_output(['git','cat-file','--batch'],cwd=R,input=''.join(commit+':'+p+'\n'for p in selected).encode());cursor=0
for p in selected:
 end=data.index(b'\n',cursor);h=data[cursor:end].split();assert h[1]==b'blob';size=int(h[2]);assert data[end+1:end+1+size]==archive[p],p;cursor=end+size+2
assert cursor==len(data)
assert runtime['deployment_sha256']==sha(R/'var/t1507-deployment01.json')and deploy['startup_record_sha256']==sha(R/'var/t1507-startup01.json')
assert all(eq(deploy[k],v)for k,v in startup.items())
assert deploy['source_sha256']==runtime['source_sha256']
for p,h in deploy['source_sha256'].items():
 if p in source:assert source[p]==h
 else:assert p.startswith('gateway/')and Path(p).suffix=='.json'and sha(R/p)==h
for p in ('tests/browser/test_self_effect_family_live.py','tests/browser/owner_pet_positive_assets.py','gateway/owner_pet_positive_intent.py','var/t1505/predecessor.py','var/t1482/completed_assets.py','var/t1413/asset_guard.py','var/t1417/partial_assets_budget_bridge.py'):assert sha(R/p)==source[p]
import test_self_effect_family_live as flow
import owner_pet_positive_assets as assets
from entry import map_entry
from gameplay import inventory_entry
from skill_cast import skill_alarm
from test_pet_target_live import origin_bytes
refmod=load('t1512_pure_reference','var/t1505/predecessor.py');bridge=load('t1512_pure_bridge','var/t1482/completed_assets.py');ref=refmod.load_reference(R,bridge)
chain=refmod.deployment_boundary(deploy,read(R/'var/t1507-stop-before.json'),read(R/'var/t1507-stop-after.json'),before_sha256=sha(R/'var/t1507-stop-before.json'),after_sha256=sha(R/'var/t1507-stop-after.json'),reference=ref)
assert chain['startup_offline_epoch']==887 and runtime['predecessor_stop_sha256']==deploy['predecessor_stop_sha256']and all(eq(runtime['offline_state'][k],deploy['offline_state'][k])for k in refmod.OFFLINE_KEYS)
assert all(p in pins and pins[p]==h for p,h in ref['reference_sha256'].items())
assert all(sha(R/p)==h for p,h in pins.items())
raw=(D/'packets.ndjson').read_bytes();assert raw.endswith(b'\n')and sha(D/'packets.ndjson')==r['raw_sha256'];rows=[json.loads(x)for x in raw.splitlines()];assert len(rows)==75
assert all(x['epoch']==888 and type(x['received_ms'])in(int,float)and math.isfinite(x['received_ms'])and r['clock_start']['monotonic_ms']<=x['received_ms']<=r['clock_end']['monotonic_ms']for x in rows)
assert [x['received_ms']for x in rows]==sorted(x['received_ms']for x in rows)
states={x['step']:x['state']for x in r['steps']};assert len(states)==len(r['steps']);fresh=states['fresh_complete'];last=states['before_normal_close'];result=states['owner_pet_positive_result_candidate'];dispatch=r['actual_dispatch_before']
flow.owner_pet_positive_http_budget(r['requests'],final=True);body=r['requests'][2]['body'];assert body['expected']=={'skill':7,'level':5,'mp':915}and body['epoch']==888 and body['target']==dict(kind=0,id=22,entry_generation=4,generation=1,resource=543,level=200)
c=Counter(x['data'][:2]for x in rows);assert all(c[op]==n for op,n in {'66':1,'67':8,'68':1,'43':1,'44':1,'46':2,'4a':1,'99':1,'bc':36,'bd':11,'6a':12}.items())and len(c)==11
raw66=next(x for x in rows if x['data'].startswith('66'));entry=map_entry(bytes.fromhex(raw66['data']),raw66['received_ms']);assert entry['map']=='057'and entry['player']['name']=='arlen1707'and entry['player']['stats'][11]==915 and entry['player']['entity_id']==22
inv=inventory_entry(bytes.fromhex(next(x['data']for x in rows if x['data'].startswith('68'))));assert eq(inv,fresh['world']['inventory'])and eq(inv,last['world']['inventory'])
rawpets=sorted(bytes.fromhex(x['data'])[1:]for x in rows if x['data'].startswith('67'));assert rawpets==sorted(origin_bytes(p)for p in fresh['world']['pets'].values())==sorted(origin_bytes(p)for p in last['world']['pets'].values())
mp=915;mp_events=[];alarms=[]
for i,row in enumerate(rows):
 b=bytes.fromhex(row['data'])
 if b[:3]==b'\xbd\x03\x0b':
  assert len(b)==5;new=int.from_bytes(b[3:],'little');mp_events.append(dict(captured_index=i,received_ms=row['received_ms'],before=mp,after=new));mp=new
 if b[0]==0x99:alarms.append(dict(captured_index=i,received_ms=row['received_ms'],parsed=skill_alarm(b)))
assert [(x['before'],x['after'])for x in mp_events]==[(915,865),(865,887)]
assert len(alarms)==1 and alarms[0]['parsed']==dict(caster_kind=3,target_kind=0,target_id=22,raw_result=1,skill=7)
assert dispatch['bridge_ms']<mp_events[0]['received_ms']<alarms[0]['received_ms']<=result['bridge_ms'] and mp_events[0]['captured_index']+1==alarms[0]['captured_index']
assert last['world']['player']['stats'][11]==887
proof=flow.owner_pet_positive_proof(states['owner_pet_positive_before_cast'],result,body,rows,skill=7,level=5)
assert eq(proof,r['owner_pet_positive_receipt']);rootproof=flow.owner_pet_positive_proof(dispatch,states['owner_pet_positive_before_root_close'],body,rows,skill=7,level=5);assert eq(rootproof,r['root_dispatch_receipt'])
assert proof['receipt']['status']=='result_observed'and proof['receipt']['effect_observed']is False
history=refmod.bridge_fresh(ref,fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'],bridge=bridge);assert eq(history,r['accepted885_fresh_mapping'])
observed=[(x['step'],x['state'])for x in r['steps']if x['state'].get('world')and x['state']['phase']=='online']+[('actual_dispatch_before',dispatch)];observed.sort(key=lambda x:x[1]['bridge_ms'])
g=assets.OwnerPetPositiveAssets(fresh,rows,skill=7,level=5);checks=[]
for label,s in observed:
 if s['bridge_ms']>=result['bridge_ms']:g.cast=proof
 checks.append(dict(label=label,proof=g.observe(s,rows,requests=r['requests'][:3 if g.cast else 2])))
 if g.cast:assert eq(s['world']['skill_operation'],proof['receipt'])and not s['world']['skill_operation'].get('prior_session')
 else:assert s['world'].get('skill_operation')is None or eq(s['world']['skill_operation'],dict(ref['receipt'],prior_session=True))
assert len(checks)==10 and eq(g.previous,last)
tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms']);assert tail['raw']==[]and tail['complete_public_snapshot_after_tail']is False
# Re-run ONLY pure auth_boundary AST using original archived source, actual
# captured safe auth events and actual roster. Do not import its root script.
authpath='docs/evidence/t1033-subset-actual03/execution-script.py';node=next(n for n in ast.parse(archive[authpath]).body if isinstance(n,ast.FunctionDef)and n.name=='auth_boundary');ns={'require':require,'deepcopy':deepcopy}
exec(compile(ast.Module(body=[node],type_ignores=[]),'<archived pure auth_boundary>','exec'),ns)
assert len(r['authentication_boundaries'])==1;record=r['authentication_boundaries'][0]
auth=ns['auth_boundary'](runtime['offline_state'],states['login_roster'],r['requests'][:1],record['events']);assert eq(auth,record)and auth['manager_rejections']==auth['authentication_timeouts']==0
assert fresh['transport']['last_close']is None and fresh['transport']['zone_connections']==1 and fresh['transport']['manager_login_result']==1 and fresh['epoch']==auth['context']['epoch']==888
terminal=r['terminal_state'];assert terminal['epoch']==889 and terminal['phase']=='offline'and terminal['world']is None and terminal['latest']==[]and terminal['pending']is None and terminal['connected']is False and terminal['ready']is False
assert terminal['transport']['last_close']==dict(epoch=888,complete=True,roles=['login','manager','zone'])and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[]
assert all(eq(terminal[k],offline[k])for k in refmod.OFFLINE_KEYS)
assert active['status']=='active'and active['slot']==0 and active['character']=='arlen1707'and active['owner']=='root'and active['max_owner_mp']==50 and active['max_seconds']==180 and active['max_business']==1 and active['max_logins']==1
assert all(active[k]==0 for k in ('max_moves','max_resync','max_economics'))
assert active['before_offline_epoch']==887 and active['before_last_close']is None
assert active['runtime_sha256']==sha(R/'var/t1509-runtime01.json')and r['root_lease_sha256']==sha(R/'var/t1509-lease01-active.json')and active['wrapper_sha256']==source['var/t1509_cast.py']
assert released['status']=='released'and released['offline_epoch']==889 and released['report_sha256']==sha(D/'report.json')and released['raw_sha256']==sha(D/'packets.ndjson')and released['audit_sha256']==sha(D/'root-audit.json')
for k,v in active.items():
 if k!='status':assert eq(v,released[k])
wall=(datetime.fromisoformat(r['clock_end']['utc'])-datetime.fromisoformat(r['clock_start']['utc'])).total_seconds();assert 0<wall<=180 and abs(wall-(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<.001
assert datetime.fromisoformat(active['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(active['expires_at_utc'])
# Media is separate limited recorded playback, not full-track or Windows audio.
for name in ('map-bgm/101.mp3','map-bgm/manifest.json','map-bgm/map-bgm-assets.js'):
 file=R/'web'/name;assert file.stat().st_size==deploy['assets'][name]['bytes']and sha(file)==deploy['assets'][name]['sha256']
music=r['map057_bgm'];audio=music['observation'];manifest=read(R/'web/map-bgm/manifest.json')
assert music['status']=='actual_current_entry_playback_observed'and music['full_track_or_windows_verified']is False and music['original_sha256']==sha(R/'web/map-bgm/101.mp3')=='85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62'
assert manifest['maps']=={'057':101}and manifest['audio_transcoded']is False and manifest['source_sha256']['data/bgm/101.mp3']==manifest['output_sha256']['101.mp3']==music['original_sha256']
assert audio['mode']=='playing'and audio['paused']is False and audio['loop']is False and audio['playbackRate']==1 and audio['readyState']==4 and audio['src']=='map-bgm/101.mp3'and .2<audio['currentTime']<audio['duration']and 79<audio['duration']<81
assert audio['epoch']==fresh['epoch']==888 and audio['entry_generation']==fresh['entry_generation']==4 and type(audio['generation'])is int
assert states['after_music_ui']['packet_counts'].get('zone:send:152',0)==0 and states['owner_pet_positive_cancelled']['packet_counts'].get('zone:send:152',0)==0
assert states['owner_pet_positive_reloaded']['packet_counts']['zone:send:152']==last['packet_counts']['zone:send:152']==1
# Compare the root outputs after constructing independent proofs.
replay=read(D/'root-replayed-assets.json');assert eq([x['proof']for x in checks],replay['checks'])and eq(history,replay['history'])and eq(tail,replay['tail'])
root=read(D/'root-audit.json');assert eq(root['receipt'],proof['receipt'])and eq(root['tail'],tail)and root['source_count']==603 and root['original_raw_count']==75
imports={};git_only_imports={}
for m in list(sys.modules.values()):
 file=getattr(m,'__file__',None)
 if file and Path(file).resolve().is_relative_to(R):
  path=Path(file).resolve();rel=path.relative_to(R).as_posix()
  if path.suffix=='.py'and not path.is_relative_to(O):
   if rel in source:assert sha(path)==source[rel],rel;imports[rel]=sha(path)
   else:
    original=subprocess.check_output(['git','show',commit+':'+rel],cwd=R);assert path.read_bytes()==original,rel
    git_only_imports[rel]={'sha256':sha(path),'scope':'current file equals execution Git commit; absent original603 source/archive, no retroactive runtime pin claim'}
assert all(sha(R/p)==h for p,h in initial.items())
out=dict(imported_tools_outside_execution_archive=git_only_imports,complete_transitive_import_runtime_pin_verified=not bool(git_only_imports),status='independent_owner7_pet_first_cast_verified',source_count=603,git_tracked_source_count=len(selected),untracked_source_count=603-len(selected),source_commit=commit,report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),raw_count=75,actual_epoch=888,offline_epoch=889,lease_released=True,full_same_entry_asset_checks=10,historical885_bridge_verified=True,actual_POSTs=4,actual_one_cast=True,skill=7,level=5,mp_cost=50,owner_mp_sequence=[915,865,887],raw_mp_events=mp_events,raw_success99=alarms,normal_close_verified=True,cancel_zero_POST=True,hard_refresh_zero_POST=True,tail_raw_count=0,elapsed_seconds=wall,authentication_replayed_from_recorded_safe_events=True,retained_owner_mp_gap=ref['retained_owner_mp_gap'],pet_cross_entry_vitals=history['pet_vitals'],map057_bgm=dict(limited_playback_evidence_verified=True,currentTime=audio['currentTime'],duration=audio['duration'],playbackRate=1,full_track_or_windows_verified=False,separate_wall_timestamp_available=False),effect_verified=False,completed_recovery_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False)
for name,obj in [('audit.json',out),('asset-replay.json',dict(checks=checks,history=history,tail=tail,flow_proof=proof,dispatch_proof=rootproof)),('input-sha256.json',initial),('imported-source-sha256.json',imports),('auth-replay.json',auth)]:
 (O/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ('status','source_count','git_tracked_source_count','raw_count','full_same_entry_asset_checks','owner_mp_sequence','tail_raw_count','offline_epoch','lease_released','elapsed_seconds','imported_tools_outside_execution_archive')},indent=2))
