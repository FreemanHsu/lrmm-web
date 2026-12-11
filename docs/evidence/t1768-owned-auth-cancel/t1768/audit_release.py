from pathlib import Path
import json,hashlib,tarfile,importlib.util,datetime,subprocess,sys
sys.dont_write_bytecode=True;R=Path.cwd();sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from counter_learning_assets import raw_equal as same
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
def module(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
r=json.loads((R/'var/t1768-growth01/report.json').read_text());c=json.loads((R/'var/t1768/owned-auth-cancel02.json').read_text());runtime=json.loads((R/'var/t1768-runtime01.json').read_text());lease=json.loads((R/'var/t1768-lease01-active.json').read_text())
assert r['status']=='failed_cleanup'and r['failure']['message']=='Authentication epoch/retry chain exceeds bound'and r['cleanup_error']['message']=='Every earlier pure-auth attempt needs an observed complete close'
assert r['source_hashes_stable']is True and r['within_root_budget']is True and not r['normal_close_verified']and not r['ended_offline']
assert [q['path']for q in r['requests']]==['/api/login']and r['requests'][0]['body']=={'select_character':True}and r['requests'][0]['http_status']==200
assert not r.get('dispatch_moves')and not r.get('dispatch_business')and not r.get('growth_cycles')and (R/'var/t1768-growth01/packets.ndjson').read_bytes()==b''
assert r['raw_sha256']==sha('var/t1768-growth01/packets.ndjson')and c['original_report_sha256']==sha('var/t1768-growth01/report.json')
for p,h in r['source_sha256'].items():assert sha(p)==h,p
for p,h in r['opaque_evidence_sha256'].items():assert sha(p)==h and p not in r['source_sha256']
with tarfile.open(R/'var/t1768-growth01/execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert len(members)==len({m.name for m in members})==len(r['source_sha256'])==622 and all(m.isfile()and not Path(m.name).is_absolute()and '..'not in Path(m.name).parts for m in members)
 assert {m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in members}==r['source_sha256']
assert len(r['opaque_evidence_sha256'])==2
assert sha('var/t1768-lease01-active.json')==r['root_lease_sha256']and sha('var/t1768-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1768/growth_root.py')and runtime['driver_source_sha256']==r['source_sha256']
auth=module('auth_original','docs/evidence/t1033-subset-actual03/execution-script.py');filtered=module('filter_original','docs/evidence/t1039-loading01/execution-script.py');initial=runtime['offline_state'];before=c['before'];after=c['after']
assert c['status']=='verified_owned_auth_cancel_no_zone'and c['http_status']==200 and c['body']==dict(epoch=980,selection_id=before['character_selection']['selection_id'])and c['response']==dict(offline=True,epoch=981)
assert initial['epoch']==975 and before['epoch']==980 and before['retry']==4 and before['phase']=='selecting'and before['world']is None and before['transport']['zone_connections']==0
assert c['earlier_close_observations_complete']is False and c['game_world_entered']is False
rows=filtered.root_auth_rows(auth,R/'var/standalone-events.ndjson',r['authentication_journal_offset'],initial,before);assert same(rows,c['auth_events'])
results=[(q['epoch'],q['result'])for q in rows if q['type']=='login_status'];assert results==[(976,0),(977,0),(978,1),(979,1),(980,1)]
assert not any(q.get('role')=='zone'for q in rows)
for epoch,result in results:
 phases=[(q['phase'],q['retry'],q.get('reason'))for q in rows if q['type']=='phase'and q['epoch']==epoch]
 expected=[('login',epoch-976,None),('characters',epoch-976,None)]
 if result==1:expected.append(('selecting',epoch-976,None))
 if epoch<980:expected.append(('reconnecting',epoch-975,'LoginRejected'if result==0 else'TimeoutError'))
 assert phases==expected
allowed={('login','send',10),('login','receive',11),('login','send',21),('login','receive',22),('login','send',27),('login','receive',28),('manager','send',0),('manager','receive',0),('manager','send',2),('manager','receive',2),('manager','receive',7),('manager','receive',9)}
assert all((q['role'],q['direction'],q['opcode'])in allowed for q in rows if q['type']=='protocol')
assert after['epoch']==981 and after['retry']==4 and after['phase']=='offline'and after['world']is None and not after['ready']and not after['connected']and not after['latest']and after['pending']is None
assert after['transport']==dict(last_close=dict(epoch=980,complete=True,roles=['login','manager']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
all_rows=filtered.root_auth_rows(auth,R/'var/standalone-events.ndjson',r['authentication_journal_offset'],initial,after)
assert all_rows[:len(rows)]==rows and all(q.get('role')!='zone'for q in all_rows)
journal=R/'var/standalone-events.ndjson';end=journal.stat().st_size
with journal.open('rb')as f:f.seek(r['authentication_journal_offset']);data=f.read(end-r['authentication_journal_offset'])
assert data.endswith(b'\n');boundary=dict(journal=str(journal.relative_to(R)),offset=r['authentication_journal_offset'],end=end,sha256=hashlib.sha256(data).hexdigest(),through_id=after['last_event_id'])
(R/'var/t1768/auth-safe-events.json').write_text(json.dumps(all_rows,indent=2)+'\n');(R/'var/t1768/auth-journal-boundary.json').write_text(json.dumps(boundary,indent=2)+'\n')
# The original run remains failed_cleanup; this separate root cancel resolves
# only its owned current connection, not missing earlier close observations.
audit=dict(status='root_owned_auth976_980_cancel981_verified_no_zone',original_status=r['status'],report_sha256=sha('var/t1768-growth01/report.json'),raw_sha256=sha('var/t1768-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1768-growth01/execution-sources.tar.gz'),source_count=622,opaque_count=2,raw_count=0,initial_offline_epoch=975,authentication_epochs=[976,977,978,979,980],manager_results=results,character_selected=False,zone_connections=0,game_actions=0,game_assets_changed=False,new_game_persistence_verified=False,initial_login_http200=1,rejected_unauthenticated_cancel_http403=1,guarded_cancel_http200=1,cancel_proof_sha256=sha('var/t1768/owned-auth-cancel02.json'),auth_events_sha256=sha('var/t1768/auth-safe-events.json'),earlier_complete_close_observations_available=False,current_normal_close_verified=True,normal_close_verified=True,offline_epoch=981,closed_epoch=980,original_report_modified=False,failed_cleanup_resolved_by_separate_owned_cancel=True,global_vital_rollback_resolved=False)
(R/'var/t1768/root-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
d=module('fresh_release','var/t1082_observe_slot2.py');fresh=d.local(runtime,expected_purpose='T1756 reviewed BA03 capture; own loopback only');assert all(same(fresh[k],after[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'))
for port in (34005,33286,33167,33168):assert subprocess.run(['lsof','-nP','-iTCP:'+str(port),'-sTCP:ESTABLISHED'],capture_output=True).returncode==1
now=datetime.datetime.now(datetime.timezone.utc).isoformat();release=dict(status='released_after_root_owned_auth_cancel_and_fresh_readonly',released_at_utc=now,offline_epoch=981,normal_close_verified=True,source_cache_http_process_and_no_users_verified=True,terminal_state=fresh,root_audit_sha256=sha('var/t1768/root-audit.json'))
(R/'var/t1768/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n');assert not(R/'var/t1768-lease01.json').exists()
lease.update(status='released',released_at_utc=now,offline_epoch=981,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha('var/t1768/runtime-release-readonly01.json'),separate_owned_auth_cancel_proof='var/t1768/owned-auth-cancel02.json',character_selected=False)
(R/'var/t1768-lease01.json').write_text(json.dumps(lease,indent=2)+'\n');print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','game_actions','offline_epoch')}))
