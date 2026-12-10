"""T1518 local-only actual recovery replay; no execution-wrapper/audit imports."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
from datetime import datetime
import ast,hashlib,importlib.util,json,math,subprocess,sys,tarfile
R=Path(__file__).resolve().parents[2];D=R/'var/t1516-completed01';O=R/'var/t1518'
sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def require(v,m):
 if not v:raise AssertionError(m)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def pure(name,path):
 n=next(n for n in ast.parse(archive[path]).body if isinstance(n,ast.FunctionDef)and n.name==name)
 env={'require':require,'deepcopy':deepcopy};exec(compile(ast.Module(body=[n],type_ignores=[]),'<archived pure '+name+'>','exec'),env);return env[name]
paths=[D/n for n in ('report.json','packets.ndjson','execution-sources.tar.gz','root-audit.json','root-replayed-assets.json','offline-after.json')]+[R/('var/'+n)for n in ('t1516-runtime01.json','t1516-pins.json','t1516-lease01-active.json','t1516-lease01.json','t1507-deployment01.json','t1516_completed.py','t1516_root_audit.py')]
hashes={str(p.relative_to(R)):sha(p)for p in paths}
r=read(D/'report.json');runtime=read(R/'var/t1516-runtime01.json');active=read(R/'var/t1516-lease01-active.json');released=read(R/'var/t1516-lease01.json');pins=read(R/'var/t1516-pins.json');offline=read(D/'offline-after.json')
assert r['status']=='observed_requires_root_review'and r['errors']==[]and not r.get('failure')and r['actual_game_server']is True and r['synthetic_events']is False
for k in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','completed_refresh_zero_POST','completed_reentry_verified','completed_recovery_verified','zero_business'):assert r[k]is True
assert r['effect_observed']is False and r['persistence_verified']is False and r['prior_execution_transitive_import_runtime_pin_verified']is False
source=r['source_sha256'];assert len(source)==604 and source==runtime['driver_source_sha256']
commit=r['source_commit'];assert commit==runtime['execution_source_commit']==active['source_commit']and commit.startswith('19a5dbe2')
archive={}
with tarfile.open(D/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert len(members)==len({m.name for m in members})==604 and {m.name for m in members}==set(source)and sum(m.size for m in members)<256*1024*1024
 for m in members:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  data=tf.extractfile(m).read();assert hashlib.sha256(data).hexdigest()==source[m.name];archive[m.name]=data
tracked=set(subprocess.check_output(['git','ls-tree','-rz','--name-only',commit],cwd=R).decode().split('\0'));names=sorted(tracked&set(source))
data=subprocess.check_output(['git','cat-file','--batch'],cwd=R,input=''.join(commit+':'+p+'\n'for p in names).encode());pos=0
for p in names:
 end=data.index(b'\n',pos);header=data[pos:end].split();assert header[1]==b'blob';size=int(header[2]);assert data[end+1:end+1+size]==archive[p],p;pos=end+size+2
assert pos==len(data)
opaque={p:h for p,h in pins.items()if p.endswith('.tar.gz')};assert opaque==r['opaque_evidence_sha256']and set(opaque).isdisjoint(source)and len(opaque)==1
assert all(sha(R/p)==h for p,h in opaque.items())and all(sha(R/p)==h for p,h in pins.items())
# Verify old opaque archive as its own exact source set, never pretend it was embedded.
old=read(R/'var/t1509-cast01/report.json')
with tarfile.open(R/'var/t1509-cast01/execution-sources.tar.gz')as tf:
 mm=tf.getmembers();assert len(mm)==len({m.name for m in mm})==603 and {m.name for m in mm}==set(old['source_sha256'])
 for m in mm:assert m.isfile()and hashlib.sha256(tf.extractfile(m).read()).hexdigest()==old['source_sha256'][m.name]
for p in ('var/t1513/predecessor.py','var/t1513/completed_assets.py','var/t1482/completed_assets.py','var/t1475/owner_pet_positive_assets.py','tests/browser/owner_pet_positive_assets.py','tests/browser/test_self_effect_family_live.py','var/t1417/partial_assets_budget_bridge.py','var/t1413/asset_guard.py','var/t1091_metadata.py'):assert sha(R/p)==source[p],p
reference=load('t1518_reference','var/t1513/predecessor.py');ref=reference.load_reference();assets=load('t1518_assets','var/t1513/completed_assets.py');base=assets.base
assert all(source[p]==h for p,h in reference.IMPORTED_TOOLS.items())and len(reference.IMPORTED_TOOLS)==7
assert equal(ref['reference_sha256'],r['current_predecessor_reference'])and equal(ref['retained_owner_mp_gap'],r['retained_owner_mp_gap'])
assert all(pins[p]==h for p,h in ref['reference_sha256'].items())
raw=(D/'packets.ndjson').read_bytes();assert raw.endswith(b'\n')and sha(D/'packets.ndjson')==r['raw_sha256'];rows=[json.loads(x)for x in raw.splitlines()];assert len(rows)==140
assert all(set(x) in ({'epoch','received_ms','data'},{'epoch','received_ms','data','redactions'})and x['epoch']in(890,891)and type(x['received_ms'])in(int,float)and math.isfinite(x['received_ms'])and r['clock_start']['monotonic_ms']<=x['received_ms']<=r['clock_end']['monotonic_ms']for x in rows)
assert [x['received_ms']for x in rows]==sorted(x['received_ms']for x in rows)
assert r['requests']==[dict(path=p,body=b,http_status=200)for p,b in [('/api/login',{'select_character':True}),('/api/characters/select',{'epoch':890,'selection_id':4,'slot':0,'name':'arlen1707'}),('/api/resync',{'epoch':890}),('/api/logout',{})]]
states={q['step']:q['state']for q in r['steps']};assert len(states)==len(r['steps']);fresh=states['fresh_entry'];new=states['recovered'];last=states['completed_before_close']
assert fresh['epoch']==890 and new['epoch']==last['epoch']==891
c=Counter((x['epoch'],x['data'][:2])for x in rows);entries=[]
for epoch,expected_mp in ((890,887),(891,915)):
 for op,n in {'66':1,'67':8,'68':1,'43':1,'44':1,'46':2,'4a':1,'bc':36,'6a':12,'bd':8 if epoch==890 else 6}.items():assert c[epoch,op]==n
 er=[x for x in rows if x['epoch']==epoch];raw66=next(x for x in er if x['data'].startswith('66'));owner=base.g.map_entry(bytes.fromhex(raw66['data']),raw66['received_ms'])['player']
 assert owner['stats'][11]==expected_mp and owner['gold']==4144069835 and owner['name']=='arlen1707'and owner['type']==0
 before=[x for x in er if x['received_ms']<raw66['received_ms']];assert len(before)==36 and all(x['data'].startswith(('bc00','bc01','bc02'))for x in before)
 pets=[base.PetView.from_packet(bytes.fromhex(x['data'])).public()for x in er if x['data'].startswith('67')];assert len({(p['view']['storage'],p['view']['slot'])for p in pets})==8
 entries.append(dict(epoch=epoch,owner_mp=expected_mp,owner_gold=owner['gold'],raw66_ms=raw66['received_ms'],pre66_active_bc_count=len(before),pet_raw_count=8))
assert len(c)==20 and not any(x['data'].startswith(('99','85','be','45'))for x in rows)
mp=887;mp_events=[]
for row in rows:
 b=bytes.fromhex(row['data'])
 if b[:2]==b'\xbd\x03':
  assert len(b)==5 and b[2]==11;v=int.from_bytes(b[3:],'little');mp_events.append(dict(epoch=row['epoch'],received_ms=row['received_ms'],before=mp,after=v));mp=v
assert [(x['before'],x['after'])for x in mp_events]==[(887,909),(909,915)]and all(x['epoch']==890 for x in mp_events)
boundary=r['recovery_close_boundary'];bs=boundary['state'];bc=boundary['clock'];origin=dict(epoch=890,complete=True,roles=['login','manager','zone'])
assert bs['epoch']==890 and bs['phase']=='reconnecting'and equal(bs['transport']['last_close'],origin)
assert boundary['source']=='first_observed_complete_old_close_before_new66_not_exact_socket_close'and bc['monotonic_ms']==bs['bridge_ms']
assert abs((datetime.fromisoformat(bc['utc'])-datetime.fromisoformat(r['clock_start']['utc'])).total_seconds()-(bc['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<.001
oldrows=[x for x in rows if x['epoch']==890];newrows=[x for x in rows if x['epoch']==891]
assert max(x['received_ms']for x in oldrows)<bc['monotonic_ms']<min(x['received_ms']for x in newrows)
g=assets.CompletedOwnerPetAssets(**ref['constructor']);first=g.bridge(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);proofs=[];recovered=False
for q in r['steps']:
 s=q['state']
 if not s.get('world')or s['epoch']not in(890,891)or s['bridge_ms']<fresh['bridge_ms']:continue
 if s['epoch']==891 and not recovered:
  second=g.recover(new,newrows,old_rows=oldrows,old_end=bc,current_start=bc,current_fresh=r['recovered_clock'],requests=r['requests'][:3]);recovered=True
 proof=g.observe(s,rows,requests=r['requests'][:3 if recovered else 2]);proofs.append(dict(step=q['step'],proof=proof))
 assert equal(s['world']['skill_operation'],dict(ref['constructor']['receipt'],prior_session=True))and s['world']['skill_operation']['epoch']==888
 assert base.same.command_writes(s)=={'zone:send:100':1,'zone:send:105':1}
assert len(proofs)==7 and recovered and g.guard.previous['bridge_ms']==last['bridge_ms']
tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms']);assert [x['data']for x in tail['raw']]==['bd000a0434','bd010bea02','bd020bea02']and tail['owner']['stats'][11]==915
assert tail['complete_public_snapshot_after_tail']is False
# Explicit observed regressions; permit no interpretation as persistence success.
for stage,proof,before,delta in [('888_to_890',first,747,-35),('890_to_891',second,746,-34)]:
 for slot in ('0:1','0:2'):
  v=next(v for v in proof['pet_vitals']if v['key']==slot);assert v['before_tail'][11]==before and v['new67'][11]==712 and v['mp_delta']==delta and v['persistence_verified']is False
assert all(last['world']['pets'][k]['stats'][11]==729 and tail['pets'][k]['stats'][11]==746 for k in ('0:1','0:2'))
# Initial auth from safe report data; recovery from existing bounded metadata filter.
initial_auth=pure('auth_boundary','docs/evidence/t1033-subset-actual03/execution-script.py')
assert len(r['authentication_boundaries'])==1;ar=r['authentication_boundaries'][0]
roster=states['login_roster'];roster_events=[e for e in ar['events']if e['id']<=roster['last_event_id']]
initial_result=initial_auth(runtime['offline_state'],roster,r['requests'][:1],roster_events)
assert all(equal(initial_result[k],ar[k])for k in initial_result if k!='events')
late_roster_metadata=[e for e in ar['events']if e['id']>roster['last_event_id']]
assert len(late_roster_metadata)==1 and all(e['type']=='protocol'and e['role']=='manager'and e['direction']=='receive'and e['opcode']==9 and e['epoch']==890 and roster['bridge_ms']<e['bridge_ms']<fresh['bridge_ms']for e in late_roster_metadata)
filtermod=load('t1518_filter','var/t1091_metadata.py')
events=filtermod.metadata(R/'var/standalone-events.ndjson',r['authentication_journal_offset'],states['completed_before_recovery']['last_event_id'],new,max_bytes=16*1024*1024)
whitelist={'id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes'};assert all(set(e)<=whitelist for e in events)
auth=pure('auth_progress','tests/browser/test_quest2_return_submit_live.py');closes={};kw=dict(start_epoch=891,start_retry=1,origin_close=origin,expected_map='057',expected_character='arlen1707')
assert auth(bs,events,closes,**kw)=={'accepted':False};accepted=auth(new,events,closes,**kw)
assert accepted['accepted']is True and accepted['extra_used']is False and equal(accepted,r['root_boundaries'][0]['proof'])and len(r['root_boundaries'])==1
# Normal complete offline and released authorization, without any live read.
t=r['terminal_state'];assert t['epoch']==892 and t['phase']=='offline'and t['world']is None and t['latest']==[]and t['pending']is None and t['ready']is False and t['connected']is False
assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]and t['transport']['last_close']==dict(epoch=891,complete=True,roles=['login','manager','zone'])
for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert equal(t[k],offline[k])
assert active['status']=='active'and active['owner']=='root'and active['slot']==0 and active['character']=='arlen1707'and active['before_offline_epoch']==889 and active['before_last_close']==dict(epoch=888,complete=True,roles=['login','manager','zone'])
assert active['max_seconds']==180 and active['max_resync']==1 and all(active[k]==0 for k in ('max_moves','max_allocate','max_cast','max_gp','max_sp'))
assert active['runtime_sha256']==sha(R/'var/t1516-runtime01.json')and r['root_lease_sha256']==sha(R/'var/t1516-lease01-active.json')and active['wrapper_sha256']==source['var/t1516_completed.py']
assert released['status']=='released'and released['offline_epoch']==892 and released['normal_close_verified']is True and released['report_sha256']==sha(D/'report.json')and released['raw_sha256']==sha(D/'packets.ndjson')and released['audit_sha256']==sha(D/'root-audit.json')
for k,v in active.items():
 if k!='status':assert equal(v,released[k])
assert runtime['deployment_sha256']==sha(R/'var/t1507-deployment01.json');deploy=read(R/'var/t1507-deployment01.json')
assert runtime['source_commit']==deploy['source_commit']and runtime['source_commit'].startswith('7b81d87c')and runtime['source_sha256']==deploy['source_sha256']
for p,h in runtime['source_sha256'].items():assert source.get(p,sha(R/p))==h
wall=(datetime.fromisoformat(r['clock_end']['utc'])-datetime.fromisoformat(r['clock_start']['utc'])).total_seconds();assert 0<wall<=180 and abs(wall-(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<.001
assert datetime.fromisoformat(active['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(active['expires_at_utc'])
# Compare independently produced result with root record only after reconstruction.
replay=dict(proofs=proofs,predecessor=first,recovery=second,tail=tail);assert equal(replay,read(D/'root-replayed-assets.json'))
assert equal(first,r['completed_predecessor_mapping'])and equal(second,r['completed_recovery_mapping'])
root=read(D/'root-audit.json');assert root['source_count']==604 and root['raw_count']==140 and equal(root['tail'],tail)and equal(root['retained_owner_mp_gap'],ref['retained_owner_mp_gap'])
imports={}
for mod in list(sys.modules.values()):
 f=getattr(mod,'__file__',None)
 if not f:continue
 p=Path(f).resolve()
 if p.is_relative_to(R)and p.suffix=='.py'and not p.is_relative_to(O):
  rel=p.relative_to(R).as_posix();assert rel in source and sha(p)==source[rel],rel;imports[rel]=sha(p)
for p in ('var/t1513/predecessor.py','var/t1513/completed_assets.py','var/t1482/completed_assets.py','var/t1475/owner_pet_positive_assets.py','var/t1091_metadata.py'):imports[p]=sha(R/p)
assert all(sha(R/p)==h for p,h in hashes.items())and all(sha(R/p)==h for p,h in opaque.items())
out=dict(status='independent_owner7_pet_completed_reentry_recovery_verified_debts_retained',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=604,source_commit=commit,git_tracked_source_count=len(names),untracked_source_count=604-len(names),opaque_evidence_sha256=opaque,old_opaque_archive_members_verified=603,seven_previously_omitted_tools_now_pinned=True,prior_execution_transitive_import_runtime_pin_verified=False,source_coverage_scope='Exact604 archive; seven known imports and this audit observed module imports matched. Not a claim of every hypothetical runtime branch.',raw_count=140,fresh_epoch=890,recovered_epoch=891,offline_epoch=892,lease_released=True,normal_close_verified=True,actual_POSTs=4,business_POSTs=0,resync_POSTs=1,hard_refresh_zero_POST=True,complete_snapshot_proofs=7,full_current_assets_verified=True,completed_reentry_verified=True,completed_recovery_verified=True,owner_mp={'old888_tail':887,'new890_66':887,'new891_66':915,'final_tail':915},owner_raw_mp_events=mp_events,retained_owner_mp_gap=ref['retained_owner_mp_gap'],pet_cross_entry_vitals={'888_to_890':first['pet_vitals'],'890_to_891':second['pet_vitals']},active1_2_MP={'old888_tail':747,'new890_67':712,'tail890':746,'new891_67':712,'last891':729,'tail891':746},tail_raw_count=3,tail_complete_public_snapshot=False,elapsed_seconds=wall,recovery_auth_metadata_rows=len(events),initial_auth_snapshot_prefix_replayed=True,initial_auth_later_optional_manager9_count=len(late_roster_metadata),actual_recovery_auth=accepted,close_boundary_is_exact_socket_close=False,original888_cast_replayed=False,effect_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,limitations=['Frozen shared production reducers reused; not independent protocol implementation.','Stored POST/state/auth evidence, no new live observation.','Actual active1/2 MP regressions -35/-34 retained; normal completion is not vital persistence success.','Old880-to882 +22 MP cause remains unresolved.','Tail reducer projection is not a later complete public snapshot.'])
for name,value in [('audit.json',out),('asset-replay.json',replay),('auth-metadata.json',events),('auth-initial.json',initial_result),('entries.json',entries),('input-sha256.json',hashes),('imported-source-sha256.json',imports)]:
 (O/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ('status','source_count','git_tracked_source_count','raw_count','complete_snapshot_proofs','recovery_auth_metadata_rows','offline_epoch','lease_released','elapsed_seconds','active1_2_MP')},indent=2))
