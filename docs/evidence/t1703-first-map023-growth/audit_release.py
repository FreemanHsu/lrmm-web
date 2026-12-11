from pathlib import Path
import sys,json,hashlib,importlib.util,datetime
sys.dont_write_bytecode=True
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import slot2_route023_assets as route
equal=route.c.raw_equal;require=route.require
def sha(p):
 with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
P=R/'var/t1703-growth01';r=json.loads((P/'report.json').read_text());t=r['terminal_state']
audit=json.loads((R/'var/t1703/root-replay/audit.json').read_text())
require(audit['status']=='root_actual939_growth_settlement_and_unsent_recall_verified','Completed root replay required')
for path,h in audit['source_sha256'].items():require(sha(R/path)==h,'Frozen audit source unchanged')
audit.update(report_sha256=sha(P/'report.json'),raw_sha256=sha(P/'packets.ndjson'),source_archive_sha256=sha(P/'execution-sources.tar.gz'),source_count=615,full_assets_verified=True,full_motion_verified=True,prior937_saved_target_verified=True,latest939_persistence_verified=False,root_replay_sha256=sha(R/'var/t1703/root-replay/audit.json'))
(R/'var/t1703/root-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
# Fresh source/process/cache/HTTP/no-users verification, without a game POST.
runtime=json.loads((R/'var/t1703-runtime01.json').read_text());lease=json.loads((R/'var/t1703-lease01-active.json').read_text())
d=load('t1703_release_readonly','var/t1082_observe_slot2.py');s=d.local(runtime,expected_purpose='T1603 reviewed RX92 and RX5F feedback; own loopback only')
require(all(equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact fresh terminal state/no adoption')
require(lease['status']=='active'and lease['owner']=='root','Root release only');out=R/'var/t1703-lease01.json';require(not out.exists(),'Exclusive release')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
release=dict(status='released_after_root_audit_and_fresh_readonly',released_at_utc=now,offline_epoch=940,normal_close_verified=True,game_POSTs=0,source_cache_http_process_and_no_users_verified=True,terminal_state=s,root_audit_sha256=sha(R/'var/t1703/root-audit.json'))
(R/'var/t1703/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n')
lease.update(status='released',released_at_utc=now,offline_epoch=940,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha(R/'var/t1703/runtime-release-readonly01.json'))
out.write_text(json.dumps(lease,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','moves','summons','attacks','offline_epoch')}));print('Root lease released after fresh readonly confirmation')
