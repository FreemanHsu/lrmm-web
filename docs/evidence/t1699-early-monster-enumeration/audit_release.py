from pathlib import Path
import sys,json,hashlib,tarfile,importlib.util,datetime
sys.dont_write_bytecode=True
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import slot2_route023_assets as route
equal=route.c.raw_equal;require=route.require
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
P=R/'var/t1699-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(v)for v in(P/'packets.ndjson').read_text().splitlines()]
require(r['status']=='failed'and r['failure']['message']=='No current living197; no approach or summon','Original actual failure preserved')
require(all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors'],'Normal closed finite completed run')
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();require(len(members)==len(r['source_sha256'])==len({m.name for m in members}),'Exact unique frozen source list')
 require({m.name for m in members}==set(r['source_sha256']),'Exact full archive source set')
 for m in members:
  require(m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts,'Safe regular source member')
  with tf.extractfile(m)as f:require(hashlib.file_digest(f,'sha256').hexdigest()==r['source_sha256'][m.name],'Frozen source bytes')
  require(sha(R/m.name)==r['source_sha256'][m.name],'Source unchanged before audit')
for path,h in r['opaque_evidence_sha256'].items():require(sha(R/path)==h and path not in r['source_sha256'],'Exact externally retained opaque prior evidence')
require(sha(P/'packets.ndjson')==r['raw_sha256']and len(rows)==30,'Complete original raw')
checks=r['root_asset_checks'];fresh=checks[0]['state'];require(fresh['epoch']==937 and fresh['world']['map']=='023','Exact actual fresh937')
ref=load('t1699_actual_bridge','var/t1698/reentry_assets.py')
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
require(equal(mapping,r['completed_predecessor_mapping'])and fresh['world']['player']['cell']==[177,140],'Actual935 saved target confirmed by new93766 and full assets')
a=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for c in checks:require(equal(a.observe(c['state'],rows),c['proof']),'Full asset proof exactly replays')
require(len(checks)==2 and not r.get('dispatch_moves')and not r.get('dispatch_business'),'No new game business')
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']and all(q['http_status']==200 for q in r['requests']),'Only three auth/close HTTP200')
last=checks[-1]['state'];tail=[v for v in rows if v['received_ms']>last['bridge_ms']]
require(len(tail)==3 and all(q['epoch']==937 and q['data'].startswith('78')for q in tail),'Exact three current known remote tails')
route.old.remote_visibility(937,rows)
require(set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and last['world']['player']['experience']=='65939'and last['world']['player']['gold']==8004624 and last['world']['player']['stats'][10:14]==[73,15,73,15],'Unchanged owner/six pockets')
t=r['terminal_state'];require(t['epoch']==938 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['latest']and t['connected']is False and t['ready']is False and t['transport']['zone_connections']==0 and equal(t['transport']['last_close'],dict(epoch=937,complete=True,roles=['login','manager','zone'])),'Normal exact original937 close')
audit=dict(status='root_actual937_saved_entry_and_assets_verified',execution_status='failed',failure=r['failure'],report_sha256=sha(P/'report.json'),raw_sha256=sha(P/'packets.ndjson'),source_archive_sha256=sha(P/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),root_checks=2,post_count=3,full_assets_verified=True,normal_close_verified=True,offline_epoch=938,original_attempt=937,moves=0,summons=0,attacks=0,prior935_saved_target_verified=True,latest937_save_verified=False,tail=tail,tail_visibility_verified=True,full_world_after_tail_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(R/'var/t1699/root-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
# Fresh source/process/cache/HTTP/no-users verification, without a game POST.
runtime=json.loads((R/'var/t1699-runtime01.json').read_text());lease=json.loads((R/'var/t1699-lease01-active.json').read_text())
d=load('t1699_release_readonly','var/t1082_observe_slot2.py');s=d.local(runtime,expected_purpose='T1603 reviewed RX92 and RX5F feedback; own loopback only')
require(all(equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact fresh terminal state/no adoption')
require(lease['status']=='active'and lease['owner']=='root','Root release only');out=R/'var/t1699-lease01.json';require(not out.exists(),'Exclusive release')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
release=dict(status='released_after_root_audit_and_fresh_readonly',released_at_utc=now,offline_epoch=938,normal_close_verified=True,game_POSTs=0,source_cache_http_process_and_no_users_verified=True,terminal_state=s,root_audit_sha256=sha(R/'var/t1699/root-audit.json'))
(R/'var/t1699/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n')
lease.update(status='released',released_at_utc=now,offline_epoch=938,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha(R/'var/t1699/runtime-release-readonly01.json'))
out.write_text(json.dumps(lease,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','root_checks','moves','summons','attacks','offline_epoch','prior935_saved_target_verified')}));print('Root lease released after fresh readonly confirmation')
