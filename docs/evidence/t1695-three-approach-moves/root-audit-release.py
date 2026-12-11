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
P=R/'var/t1695-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(v)for v in(P/'packets.ndjson').read_text().splitlines()]
require(r['status']=='failed'and r['failure']['known_browser_error']=='Interior move would cross an exit or lose actor context','Original actual failure preserved')
require(all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors'],'Normal closed finite completed run')
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();require(len(members)==len(r['source_sha256'])==len({m.name for m in members}),'Exact unique frozen source list')
 require({m.name for m in members}==set(r['source_sha256']),'Exact full archive source set')
 for m in members:
  require(m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts,'Safe regular source member')
  with tf.extractfile(m)as f:require(hashlib.file_digest(f,'sha256').hexdigest()==r['source_sha256'][m.name],'Frozen source bytes')
  require(sha(R/m.name)==r['source_sha256'][m.name],'Source unchanged before audit')
require(sha(P/'packets.ndjson')==r['raw_sha256']and len(rows)==55,'Complete original raw')
checks=r['root_asset_checks'];fresh=checks[0]['state'];require(fresh['epoch']==935 and fresh['world']['map']=='023','Exact actual fresh935')
ref=load('t1695_actual_bridge','var/t1693/reentry_assets.py')
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
require(equal(mapping,r['completed_predecessor_mapping'])and fresh['world']['player']['cell']==[164,151],'Actual935 fresh confirms prior933 complete assets and cell')
a=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
moves=[]
for c in checks:
 proof=c['proof']
 if proof.get('kind')=='ordinary_route72':
  got=a.accept_move(c['state'],proof['body'],r['requests'],rows,proof['geometry']);moves.append(got)
 else:got=a.observe(c['state'],rows)
 require(equal(got,proof),'Every original complete asset proof replays')
require(len(checks)==14 and len(moves)==len(r['dispatch_moves'])==3 and equal(moves,r['route_proofs'])and not r.get('dispatch_business'),'Exactly three normal moves and no business')
require(len(r['move_prewrite_checks'])==6,'Paired arm/dispatch checks')
for q in r['move_prewrite_checks']:route.intent(q['before'],q['body'],q['geometry'],allow_terminal_interior=True)
require([q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/move']*3+['/api/logout']and all(q['http_status']==200 for q in r['requests']),'Only six normal HTTP200')
require(r['opaque_evidence_sha256']=={'var/t1683-growth01/execution-sources.tar.gz':'dc397d11ae6b045477e20e0cfbfc53cb749e62f38a8e8d67f4c04bbd52cdaf39'},'Explicit externally retained predecessor archive')
for path,h in r['opaque_evidence_sha256'].items():require(sha(R/path)==h and path not in r['source_sha256'],'Opaque evidence retained and never executed')
require(sha(R/'docs/evidence/t1683-map023-fresh-approach/execution-sources.tar.gz')==next(iter(r['opaque_evidence_sha256'].values())),'Archived opaque recovery copy exact')
last=checks[-1]['state'];tail=[v for v in rows if v['received_ms']>last['bridge_ms']]
require(tail==[],'Actual empty tail after final full snapshot')
route.old.remote_visibility(935,rows)
require(set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and last['world']['player']['experience']=='65939'and last['world']['player']['gold']==8004624 and last['world']['player']['stats'][10:14]==[73,15,73,15],'Unchanged owner/six pockets')
t=r['terminal_state'];require(t['epoch']==936 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['latest']and t['connected']is False and t['ready']is False and t['transport']['zone_connections']==0 and equal(t['transport']['last_close'],dict(epoch=935,complete=True,roles=['login','manager','zone'])),'Normal exact original935 close')
audit=dict(status='root_actual935_three_approach_moves_verified',execution_status='failed',failure=r['failure'],report_sha256=sha(P/'report.json'),raw_sha256=sha(P/'packets.ndjson'),source_archive_sha256=sha(P/'execution-sources.tar.gz'),source_count=len(r['source_sha256']),raw_count=len(rows),root_checks=14,post_count=6,full_assets_verified=True,normal_close_verified=True,offline_epoch=936,original_attempt=935,moves=3,summons=0,attacks=0,prior933_entry_verified=True,latest935_save_verified=False,tail=tail,tail_visibility_verified=True,full_world_after_tail_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(R/'var/t1695/root-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
# Fresh source/process/cache/HTTP/no-users verification, without a game POST.
runtime=json.loads((R/'var/t1695-runtime01.json').read_text());lease=json.loads((R/'var/t1695-lease01-active.json').read_text())
d=load('t1695_release_readonly','var/t1082_observe_slot2.py');s=d.local(runtime,expected_purpose='T1603 reviewed RX92 and RX5F feedback; own loopback only')
require(all(equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact fresh terminal state/no adoption')
require(lease['status']=='active'and lease['owner']=='root','Root release only');out=R/'var/t1695-lease01.json';require(not out.exists(),'Exclusive release')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
release=dict(status='released_after_root_audit_and_fresh_readonly',released_at_utc=now,offline_epoch=936,normal_close_verified=True,game_POSTs=0,source_cache_http_process_and_no_users_verified=True,terminal_state=s,root_audit_sha256=sha(R/'var/t1695/root-audit.json'))
(R/'var/t1695/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n')
lease.update(status='released',released_at_utc=now,offline_epoch=936,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha(R/'var/t1695/runtime-release-readonly01.json'))
out.write_text(json.dumps(lease,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','root_checks','moves','summons','attacks','offline_epoch','prior933_entry_verified')}));print('Root lease released after fresh readonly confirmation')
