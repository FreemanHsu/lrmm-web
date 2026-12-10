"""T1494 local-only independent evidence replay. No execution-wrapper imports."""
from pathlib import Path
from collections import Counter
from datetime import datetime
import hashlib,importlib.util,json,math,subprocess,sys,tarfile
R=Path(__file__).resolve().parents[2];D=R/'var/t1489-completed01';O=R/'var/t1494'
sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def load(name,path):
 s=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
paths=[D/n for n in ['report.json','packets.ndjson','execution-sources.tar.gz','root-audit.json','root-replayed-assets.json','offline-after.json']]+[R/p for p in ['var/t1489-runtime01.json','var/t1489-pins.json','var/t1489-lease01-active.json','var/t1489-lease01.json','var/t1478-deployment01.json','var/t1489_root_audit.py','var/t1489_root_audit02.py','var/t1489/root-audit01-failure.log']]
hashes={str(p.relative_to(R)):sha(p)for p in paths}
r=read(D/'report.json');runtime=read(R/'var/t1489-runtime01.json');active=read(R/'var/t1489-lease01-active.json');released=read(R/'var/t1489-lease01.json');pins=read(R/'var/t1489-pins.json');offline=read(D/'offline-after.json')
assert r['status']=='observed_requires_root_review'and not r['errors']and not r.get('failure')
for k in ('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget','completed_refresh_zero_POST','completed_reentry_verified','completed_recovery_verified','zero_business'):assert r[k]is True
assert r['effect_observed']is False and r['persistence_verified']is False
source=r['source_sha256'];assert len(source)==607 and source==runtime['driver_source_sha256']
assert r['source_commit']==runtime['execution_source_commit']==active['source_commit']
with tarfile.open(D/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert len(members)==len({m.name for m in members})==607 and {m.name for m in members}==set(source)and sum(m.size for m in members)<256*1024*1024
 for m in members:
  assert m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts
  assert hashlib.sha256(tf.extractfile(m).read()).hexdigest()==source[m.name]
# Git source linkage uses the recorded execution commit, never current HEAD.
tracked=set(subprocess.check_output(['git','ls-tree','-r','--name-only',r['source_commit']],cwd=R,text=True).splitlines());names=sorted(tracked&set(source))
data=subprocess.check_output(['git','cat-file','--batch'],cwd=R,input=''.join(r['source_commit']+':'+p+'\n'for p in names).encode());pos=0
for p in names:
 end=data.index(b'\n',pos);header=data[pos:end].split();assert header[1]==b'blob';size=int(header[2]);content=data[end+1:end+1+size];assert hashlib.sha256(content).hexdigest()==source[p],p;pos=end+size+2
assert pos==len(data)
# Only explicitly frozen pure replay dependencies are imported; no root wrapper.
for p in ('var/t1489/predecessor.py','var/t1482/completed_assets.py','var/t1475/owner_pet_positive_assets.py','var/t1417/partial_assets_budget_bridge.py','var/t1413/asset_guard.py','var/t1091_metadata.py','tests/browser/test_quest2_return_submit_live.py'):
 assert sha(R/p)==source[p],p
reference=load('t1494_reference','var/t1489/predecessor.py');ref=reference.load_reference();assets=load('t1494_assets','var/t1482/completed_assets.py')
assert equal(ref['reference_sha256'],r['current_predecessor_reference'])and equal(ref['retained_owner_mp_gap'],r['retained_owner_mp_gap'])
assert len(pins)>=len(ref['reference_sha256'])and all(pins[p]==h for p,h in ref['reference_sha256'].items())
assert all(sha(R/p)==h for p,h in pins.items()),'Frozen bounded pins (not arbitrary current execution sources)'
raw=(D/'packets.ndjson').read_bytes();assert raw.endswith(b'\n')and sha(D/'packets.ndjson')==r['raw_sha256'];rows=[json.loads(x)for x in raw.splitlines()];assert len(rows)==138
assert all(set(x) in ({'epoch','received_ms','data'}, {'epoch','received_ms','data','redactions'})and x['epoch']in(884,885)and math.isfinite(x['received_ms'])and r['clock_start']['monotonic_ms']<=x['received_ms']<=r['clock_end']['monotonic_ms']for x in rows)
assert [x['received_ms']for x in rows]==sorted(x['received_ms']for x in rows)
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert r['requests'][0]['body']=={'select_character':True}and r['requests'][1]['body']=={'epoch':884,'selection_id':5,'slot':0,'name':'arlen1707'}and r['requests'][2]['body']=={'epoch':884}and r['requests'][3]['body']=={}
states={q['step']:q['state']for q in r['steps']};assert len(states)==len(r['steps'])
fresh=states['fresh_entry'];new=states['recovered'];last=states['completed_before_close'];assert fresh['epoch']==884 and new['epoch']==last['epoch']==885
c=Counter((x['epoch'],x['data'][:2])for x in rows);entries=[]
for epoch in (884,885):
 for op,n in {'66':1,'67':8,'68':1,'43':1,'44':1,'46':2,'4a':1}.items():assert c[epoch,op]==n
 er=[x for x in rows if x['epoch']==epoch];raw66=next(x for x in er if x['data'].startswith('66'));owner=assets.g.map_entry(bytes.fromhex(raw66['data']),raw66['received_ms'])['player']
 assert owner['stats'][11]==915 and owner['gold']==4144069835 and owner['name']=='arlen1707'and owner['type']==0
 before=[x for x in er if x['received_ms']<raw66['received_ms']];assert len(before)==36 and all(x['data'].startswith(('bc00','bc01','bc02'))for x in before)
 pets=[assets.PetView.from_packet(bytes.fromhex(x['data'])).public()for x in er if x['data'].startswith('67')]
 assert len({(p['view']['storage'],p['view']['slot'])for p in pets})==8
 entries.append(dict(epoch=epoch,owner_mp=915,owner_gold=owner['gold'],raw66_ms=raw66['received_ms'],pre66_active_bc_count=len(before),pet_raw_count=len(pets)))
assert not any(x['data'].startswith(('99','85','be','45'))for x in rows)
boundary=r['recovery_close_boundary'];bs=boundary['state'];bc=boundary['clock'];origin=dict(epoch=884,complete=True,roles=['login','manager','zone'])
assert bs['epoch']==884 and bs['phase']=='reconnecting'and equal(bs['transport']['last_close'],origin)
assert boundary['source']=='first_observed_complete_old_close_before_new66_not_exact_socket_close'and bc['monotonic_ms']==bs['bridge_ms']
assert abs((datetime.fromisoformat(bc['utc'])-datetime.fromisoformat(r['clock_start']['utc'])).total_seconds()-(bc['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<.001
oldrows=[x for x in rows if x['epoch']==884];newrows=[x for x in rows if x['epoch']==885]
assert max(x['received_ms']for x in oldrows)<bc['monotonic_ms']<min(x['received_ms']for x in newrows)
g=assets.CompletedOwnerPetAssets(**ref['constructor']);first=g.bridge(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);proofs=[];recovered=False
for q in r['steps']:
 s=q['state']
 if not s.get('world')or s['epoch']not in(884,885)or s['bridge_ms']<fresh['bridge_ms']:continue
 if s['epoch']==885 and not recovered:
  second=g.recover(new,newrows,old_rows=oldrows,old_end=bc,current_start=bc,current_fresh=r['recovered_clock'],requests=r['requests'][:3]);recovered=True
 proof=g.observe(s,rows,requests=r['requests'][:3 if recovered else 2]);proofs.append(dict(step=q['step'],proof=proof))
 assert equal(s['world']['skill_operation'],dict(ref['constructor']['receipt'],prior_session=True))and s['world']['skill_operation']['epoch']==880
 assert s['world']['player']['stats'][11]==915 and assets.same.command_writes(s)=={'zone:send:100':1,'zone:send:105':1}
assert len(proofs)==7 and recovered and g.guard.previous['bridge_ms']==last['bridge_ms']
tail=g.tail_proof(last,rows,end_ms=r['clock_end']['monotonic_ms']);assert len(tail['raw'])==3 and [x['data']for x in tail['raw']]==['bd000abe33','bd010bb802','bd020bb802']and tail['owner']['stats'][11]==915
# Rebuild accepted recovery from existing whitelist metadata, never persist raw journal fields.
filtermod=load('t1494_metadata','var/t1091_metadata.py');auth=load('t1494_auth','tests/browser/test_quest2_return_submit_live.py');journal=R/'var/standalone-events.ndjson'
events=filtermod.metadata(journal,r['authentication_journal_offset'],states['completed_before_recovery']['last_event_id'],new,max_bytes=16*1024*1024)
whitelist={'id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes'};assert all(set(e)<=whitelist for e in events)
closes={};kw=dict(start_epoch=885,start_retry=1,origin_close=origin,expected_map='057',expected_character='arlen1707')
assert auth.auth_progress(bs,events,closes,**kw)=={'accepted':False};accepted=auth.auth_progress(new,events,closes,**kw)
assert accepted['accepted']is True and accepted['extra_used']is False and equal(accepted,r['root_boundaries'][0]['proof'])and len(r['root_boundaries'])==1
# Exact stored offline and release; this audit issues no fresh HTTP.
t=r['terminal_state'];assert t['epoch']==886 and t['phase']=='offline'and t['world']is None and t['latest']==[]and t['pending']is None and t['ready']is False and t['connected']is False
assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]and t['transport']['last_close']==dict(epoch=885,complete=True,roles=['login','manager','zone'])
for k in ('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'):assert equal(t[k],offline[k])
assert active['status']=='active'and active['owner']=='root'and active['slot']==0 and active['character']=='arlen1707'and active['before_offline_epoch']==883 and active['before_last_close']==dict(epoch=882,complete=True,roles=['login','manager','zone'])
assert active['max_seconds']==180 and active['max_resync']==1 and all(active[k]==0 for k in ('max_moves','max_allocate','max_cast','max_gp','max_sp'))
assert active['runtime_sha256']==sha(R/'var/t1489-runtime01.json')and r['root_lease_sha256']==sha(R/'var/t1489-lease01-active.json')and active['wrapper_sha256']==source['var/t1489/completed_wrapper.py']
assert released['status']=='released'and released['offline_epoch']==886 and released['normal_close_verified']is True and released['report_sha256']==sha(D/'report.json')and released['raw_sha256']==sha(D/'packets.ndjson')and released['audit_sha256']==sha(D/'root-audit.json')
for k,v in active.items():
 if k!='status':assert equal(v,released[k])
assert runtime['deployment_sha256']==sha(R/'var/t1478-deployment01.json');deploy=read(R/'var/t1478-deployment01.json')
assert runtime['source_commit']==deploy['source_commit']and runtime['source_sha256']==deploy['source_sha256']
wall=(datetime.fromisoformat(r['clock_end']['utc'])-datetime.fromisoformat(r['clock_start']['utc'])).total_seconds();assert 0<wall<=180 and abs(wall-(r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])/1000)<.001
assert datetime.fromisoformat(active['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<=datetime.fromisoformat(active['expires_at_utc'])
# Compare root's conclusions only after independent replay.
replay=dict(proofs=proofs,predecessor=first,recovery=second,tail=tail);assert equal(replay,read(D/'root-replayed-assets.json'))
assert equal(first,r['completed_predecessor_mapping'])and equal(second,r['completed_recovery_mapping'])
root=read(D/'root-audit.json');assert root['source_count']==607 and root['raw_count']==138 and equal(root['tail'],tail)and equal(root['retained_owner_mp_gap'],ref['retained_owner_mp_gap'])
# Check all imported repository Python against original execution map.
imports={}
for mod in list(sys.modules.values()):
 file=getattr(mod,'__file__',None)
 if not file:continue
 p=Path(file).resolve()
 if p.is_relative_to(R)and p.suffix=='.py'and not p.is_relative_to(O):
  rel=p.relative_to(R).as_posix();assert rel in source and sha(p)==source[rel],rel;imports[rel]=sha(p)
for p in ('var/t1482/completed_assets.py','var/t1489/predecessor.py','var/t1091_metadata.py','var/t1475/owner_pet_positive_assets.py'):imports[p]=sha(R/p)
assert all(sha(R/p)==h for p,h in hashes.items())
out=dict(status='independent_owner_pet_completed_reentry_recovery_verified_old_gap_retained',report_sha256=sha(D/'report.json'),raw_sha256=sha(D/'packets.ndjson'),archive_sha256=sha(D/'execution-sources.tar.gz'),source_count=607,source_commit=r['source_commit'],git_tracked_source_count=len(names),untracked_source_count=607-len(names),raw_count=138,fresh_epoch=884,recovered_epoch=885,offline_epoch=886,lease_released=True,normal_close_verified=True,actual_POSTs=4,business_POSTs=0,resync_POSTs=1,hard_refresh_zero_POST=True,complete_snapshot_proofs=len(proofs),full_current_assets_verified=True,completed_reentry_verified=True,completed_recovery_verified=True,owner_mp={'old882_tail':915,'new884_66':915,'new885_66':915,'final_tail':915},retained_owner_mp_gap=ref['retained_owner_mp_gap'],pet_cross_entry_vitals={'882_to_884':first['pet_vitals'],'884_to_885':second['pet_vitals']},tail_raw_count=3,tail_complete_public_snapshot=False,elapsed_seconds=wall,recovery_auth_metadata_rows=len(events),actual_recovery_auth=accepted,close_boundary_is_exact_socket_close=False,original880_cast_replayed=False,effect_verified=False,persistence_verified=False,global_pet_vital_rollback_resolved=False,original_root_audit01_passed=False,root_audit02_replay_matches=True,limitations=['Shared frozen production parsers/asset helpers reused; not an independent protocol implementation.','Root POST capture and gateway metadata are recorded evidence; no fresh network/control performed.','Tail is a verified reducer projection, not a later complete public snapshot.','Old880-to882 +22 MP cause and active pet cross-entry persistence remain unresolved.'])
for name,value in [('audit.json',out),('asset-replay.json',replay),('auth-metadata.json',events),('entries.json',entries),('input-sha256.json',hashes),('imported-source-sha256.json',imports)]:
 (O/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k]for k in ('status','source_count','git_tracked_source_count','raw_count','complete_snapshot_proofs','recovery_auth_metadata_rows','offline_epoch','lease_released','elapsed_seconds')},indent=2))
