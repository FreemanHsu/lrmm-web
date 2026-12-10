"""T1448 finite actual completed-only audit. No root wrapper import or transport."""
from pathlib import Path
import sys,json,hashlib,tarfile,importlib.util,copy
from datetime import datetime
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;D=ROOT/'var/t1444-completed01';F=OUT/'frozen'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
checks=[]
def check(ok,label):
 if not ok:raise AssertionError(label)
 checks.append(label)
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
def save(name,obj):(OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
pins={'report.json':'d5afd1720029d5f28a7688d481b77e5bba686c0feef7dfa8edaeed70a727b40c','packets.ndjson':'bd17c6412329bef0c50c5720214e2f7023dbe61186830d13efab71c42355ad6c','execution-sources.tar.gz':'294dd4affe8a52df6d0c3dad6fdf1e254a9feacc19886869a79427e553029eec'}
for k,h in pins.items():check(sha(D/k)==h,'Actual input pin '+k)
r=read(D/'report.json'); rows=[json.loads(x)for x in (D/'packets.ndjson').read_text().splitlines()];members=read(D/'execution-source-members.json')
check(members==r['source_sha256'] and len(members)==608,'Exact 608 source manifest')
with tarfile.open(D/'execution-sources.tar.gz','r:gz')as tf:
 files=tf.getmembers();check(len(files)==608 and all(x.isfile()for x in files) and {x.name for x in files}==set(members),'Exact 608 regular archive members')
 for x in files:
  b=tf.extractfile(x).read();check(hashlib.sha256(b).hexdigest()==members[x.name],'Archive member '+x.name)
  if x.name.startswith('gateway/') or (x.name.startswith('tests/browser/')and x.name.endswith('.py')) or x.name in ('var/t1444_completed_assets.py','var/t1091_metadata.py','var/t1444_completed.py'):
   dest=F/x.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
# Protocol's static public table is a separately pinned import dependency, not one of608.
table=ROOT/'gateway/cipher-table.json';check(sha(table)=='6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792','Public cipher lookup pin only for import');(F/'gateway/cipher-table.json').write_bytes(table.read_bytes())
sys.path[:0]=[str(F/'tests/browser'),str(F/'gateway')]
asset=load('t1448_frozen_completed_assets',F/'var/t1444_completed_assets.py');a=asset.a
check(sha(F/'var/t1444_completed_assets.py')=='10930ce5528563a922a385585e6753242e874dac1aec3c7c2d28e09307e4fdda','Reviewed adapter frozen version')
check(r['status']=='passed' and r['errors']==[] and not r.get('failure') and r['actual_game_server'] is True and r['synthetic_events'] is False,'Actual passed zero-error report')
for k in ['ended_offline','normal_close_verified','source_hashes_stable','completed_refresh_zero_POST','completed_reentry_verified','completed_recovery_verified','zero_business']:check(r[k] is True,'Report '+k)
check(r['selected_save_verified'] is False,'No selected-save claim')
# Original874 independently audited already, still failed; archive pins bind its exact inputs.
prior_dir=ROOT/'var/t1433-single7-02'
for name in ('report.json','packets.ndjson'):
 rel='var/t1433-single7-02/'+name;check(sha(ROOT/rel)==members[rel],'Frozen predecessor '+name)
old=read(prior_dir/'report.json');oldrows=[json.loads(x)for x in (prior_dir/'packets.ndjson').read_text().splitlines()]
prior=[x['state']for x in old['steps']if x['step']=='root_failed_current'];check(len(prior)==1 and old['status']=='failed','Original874 failed last snapshot retained');prior=prior[0]
steps={x['step']:x['state']for x in r['steps']};fresh=steps['fresh_entry'];last=steps['completed_before_close'];recovered=steps['recovered']
check(fresh['epoch']==876 and recovered['epoch']==last['epoch']==877,'Actual two successive entries')
check(len(rows)==53 and len(a.c.logical_rows(rows))==51,'53 original rows; exact46 duplicate handling only')
g=asset.CompletedSevenAssets(prior,oldrows,fresh,rows);check(a.c.raw_equal(g.mapping,r['completed_predecessor_mapping']),'Actual874-to876 complete predecessor mapping')
proofs=[]
for x in r['steps']:
 s=x['state']
 if not s.get('world')or s['epoch']<876 or s['bridge_ms']<fresh['bridge_ms']:continue
 p=g.observe(s,rows,r['requests'][:2 if s['epoch']==876 else 3]);proofs.append(dict(step=x['step'],proof=p))
check(len(proofs)==7 and g.recovery_epoch==877,'Seven complete actual snapshots replayed with unchanged guard')
check(all(x['proof']['full_assets'] and x['proof']['zero_business']for x in proofs),'Every replay full assets and zero business')
check(not [x for x in rows if x['epoch']==877 and x['received_ms']>last['bridge_ms']],'No extra raw tail beyond final complete snapshot')
check(not [x for x in rows if x['epoch']not in(876,877)],'No unreviewed epoch raw')
logical=a.c.logical_rows(rows)
for epoch in (876,877):
 bs=[bytes.fromhex(x['data'])for x in logical if x['epoch']==epoch]
 for op,n in [(0x66,1),(0x67,6),(0x68,1),(0x43,1),(0x44,1),(0x4a,1),(0x46,1),(0xbd,2 if epoch==876 else 1),(0x6a,12)]:check(sum(b[0]==op for b in bs)==n,'Complete raw epoch/op '+str((epoch,op,n)))
 check(all(b[0]in a.c.ENTRY|a.c.VISIBILITY|{0xbd}for b in bs),'Only entry/visibility/naturalBD '+str(epoch))
 check(all(b[:3]==b'\xbd\x03\x0b'for b in bs if b[0]==0xbd),'Only actual ownerMP naturalBD '+str(epoch))
entry876=asset.idle_entry(fresh,rows);entry877=asset.idle_entry(recovered,rows)
check(entry876['initial_player']['stats'][11]==6 and entry877['initial_player']['stats'][11]==8,'Both original66 MP exact endpoint continuity:6 then8')
check([x['data']for x in rows if x['data'].startswith('bd')]==['bd030b0700','bd030b0800','bd030b0900'],'Only three natural adjacentMP updates 7/8/9')
check(last['world']['player']['stats'][10:14]==[73,9,73,15] and last['world']['skill_points']==3 and last['world']['player']['gold']==7978624,'Actual final HP/MP/SP/GP')
check(a._single(last['world']['skills'])=={'skill':7,'level':1,'allocated_sp':5},'Persisted observed7lv1/5 without replay')
# All unchanged fields, six actual120B rawrecords; documented cross-entry96..99 exception only.
pet_diffs={}
for k,p in prior['world']['pets'].items():
 seq=[p,fresh['world']['pets'][k],recovered['world']['pets'][k]];record=[]
 for left,right in zip(seq,seq[1:]):
  b,c=bytes.fromhex(left['record_hex']),bytes.fromhex(right['record_hex']);check(len(b)==len(c)==120,'Full120B pet '+k)
  delta=[i for i,(u,v)in enumerate(zip(b,c))if u!=v];check(set(delta)<=set(range(96,100)),'Only previously approved raw pet bytes '+k);record.append(delta)
 pet_diffs[k]=record
for field in ['inventory','quests','synthesis_techniques','skills','skill_points']:
 check(a.c.raw_equal(prior['world'][field],fresh['world'][field]) and a.c.raw_equal(fresh['world'][field],last['world'][field]),'Whole preserved old/fresh/final '+field)
req=r['requests'];check(req==[{'path':'/api/login','body':{'select_character':True},'http_status':200},{'path':'/api/characters/select','body':{'epoch':876,'selection_id':10,'slot':2,'name':'1707120702'},'http_status':200},{'path':'/api/resync','body':{'epoch':876},'http_status':200},{'path':'/api/logout','body':{},'http_status':200}],'Exact four successful HTTP requests')
for s in [fresh,steps['completed_reloaded'],steps['completed_before_recovery'],recovered,last]:check(a.command_writes(s)=={'zone:send:100':1,'zone:send:105':1},'Only two normal entry writes at epoch '+str(s['epoch']))
check(steps['completed_reloaded']['epoch']==fresh['epoch'] and a.c.raw_equal(steps['completed_reloaded']['packet_counts'],steps['completed_before_recovery']['packet_counts']),'Refresh retained entry and no new writes before resync')
# Root asset checks must equal the independently replayed snapshot proofs.
by_step={x['step']:x['proof']for x in proofs}
map_stage={'fresh_entry':'fresh_entry','fresh_complete':'fresh_entry','refreshed':'completed_reloaded','before_recovery':'completed_before_recovery','arm_recovery':'completed_before_recovery','dispatch_recovery':'completed_before_recovery','recovered':'recovered','recovered_complete':'recovered','before_close':'completed_before_close'}
check([x['stage']for x in r['root_asset_checks']]==list(map_stage),'Exactly nine recorded root asset stages')
for x in r['root_asset_checks']:check(a.c.raw_equal(x['proof'],by_step[map_stage[x['stage']]]),'Root asset stage matches independent proof '+x['stage'])

# Independently rerun existing pure recovery auth reducer on filtered actual metadata.
meta_file=OUT/'authentication-metadata.json'
if not meta_file.exists():
 metadata=load('t1448_frozen_metadata',F/'var/t1091_metadata.py').metadata
 meta=metadata(ROOT/'var/standalone-events.ndjson',r['authentication_journal_offset'],0,r['terminal_state'],max_bytes=16*1024*1024)
 save('authentication-metadata.json',meta)
else:meta=read(meta_file)
import test_quest2_return_submit_live as recovery
origin={'epoch':876,'complete':True,'roles':['login','manager','zone']};events=[x for x in meta if x['id']>steps['completed_before_recovery']['last_event_id'] and x['id']<=recovered['last_event_id']]
auth=recovery.auth_progress(recovered,events,{},start_epoch=877,start_retry=3,origin_close=origin,expected_map='057',expected_character='1707120702')
check(a.c.raw_equal(auth,r['root_boundaries'][0]['proof']) and auth['accepted'] is True and auth['extra_used'] is False,'Original filtered metadata reproduces recovery authentication/complete predecessorclose')
check(len(r['root_boundaries'])==1 and r['root_boundaries'][0]['stage']=='post_resync' and r['root_boundaries'][0]['origin_close']==origin,'Exactly one explicit accepted recovery')
initial=r['authentication_boundaries'];check(len(initial)==1 and initial[0]['context']=={'epoch':876,'retry':2,'last_close':{'epoch':874,'complete':True,'roles':['login','manager','zone']}} and initial[0]['selection_id']==10 and initial[0]['manager_rejections']==initial[0]['authentication_timeouts']==0,'Single original initial auth context')
meta_by_id={x['id']:x for x in meta}
for e in initial[0]['events']:
 if e['type']in('phase','protocol','login_status'):
  check(a.c.raw_equal({k:v for k,v in e.items()if k in meta_by_id[e['id']]},meta_by_id[e['id']]),'Initial saved metadata original journal '+str(e['id']))
for s in [r['terminal_state'],read(D/'offline-after.json')]:
 check(s['phase']=='offline' and s['epoch']==878 and s['world'] is None and s['pending'] is None and s['latest']==[] and s['ready'] is False and s['connected'] is False,'Empty offline878 terminal')
 check(s['transport']['last_close']=={'epoch':877,'complete':True,'roles':['login','manager','zone']} and s['transport']['zone_connections']==0 and s['transport']['handoffs']==[],'Complete normal close877')
check(any(e['type']=='phase' and e.get('phase')=='offline' and e['epoch']==878 for e in meta),'Actual journal final offline phase')
lease=read(ROOT/'var/t1444-lease01.json');active=read(ROOT/'var/t1444-lease01-active.json');rootaudit=read(D/'root-audit.json')
check(sha(ROOT/'var/t1444-lease01-active.json')==r['root_lease_sha256'] and active['status']=='active','Actual active lease hash binding')
check(lease['status']=='released' and lease['normal_close_verified'] is True and lease['offline_epoch']==878 and lease['report_sha256']==pins['report.json'] and lease['raw_sha256']==pins['packets.ndjson'] and lease['audit_sha256']==sha(D/'root-audit.json'),'Released binds actual/report/raw/rootclose')
for k,v in active.items():
 if k!='status':check(lease[k]==v,'Release original lease field '+k)
check(rootaudit['status']=='root_completed7_reentry_recovery_verified' and rootaudit['report_sha256']==pins['report.json'] and rootaudit['raw_sha256']==pins['packets.ndjson'] and rootaudit['archive_sha256']==pins['execution-sources.tar.gz'],'Root audit binding only after independent replay')
u=datetime.fromisoformat;check(u(active['issued_at_utc'])<=u(r['observed_start_utc'])<u(r['observed_end_utc'])<u(active['expires_at_utc']) and (u(active['expires_at_utc'])-u(active['issued_at_utc'])).total_seconds()==180,'Actual within finite180second lease')
check(active['slot']==2 and active['character']=='1707120702' and active['max_allocate']==active['max_cast']==active['max_moves']==active['max_gp']==active['max_sp']==0 and active['max_resync']==1,'Exact zero-business role/budget')
loaded={}
for mod in list(sys.modules.values()):
 p=getattr(mod,'__file__',None)
 if p and Path(p).is_relative_to(F):
  rel=str(Path(p).relative_to(F));loaded[rel]=sha(Path(p));check(loaded[rel]==members[rel],'Imported frozen source '+rel)
for k,h in pins.items():check(sha(D/k)==h,'Original input unchanged after audit '+k)
result=dict(status='independent_completed7_reentry_recovery_verified',report_sha256=pins['report.json'],raw_sha256=pins['packets.ndjson'],archive_sha256=pins['execution-sources.tar.gz'],source_count=608,raw_count=53,logical_raw_count=51,fresh_epoch=876,recovered_epoch=877,offline_epoch=878,full_assets=True,zero_business=True,hard_refresh_no_replay=True,completed_recovery=True,normal_close_verified=True,lease_released=True,selected_save=False,original874_status='failed',active_pet_vital_fixed=False,proofs=proofs,authentication_proof=auth,authentication_metadata_sha256=sha(meta_file),pet_raw_difference_indices=pet_diffs,source_modules=loaded,checks=checks,limits=['No SQL/save verification.','This completed-only new observation does not relabel original874 failed run.','Natural owner MP recovery does not prove active-pet rollback repair or combat benefit.','Root wrapper never imported or executed; no live/network/credentials.'])
save('audit.json',result);print(json.dumps({k:result[k]for k in ['status','source_count','raw_count','fresh_epoch','recovered_epoch','offline_epoch']}));print('checks',len(checks),'frozen modules',len(loaded))
