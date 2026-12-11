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
P=R/'var/t1787-growth01';r=json.loads((P/'report.json').read_text());t=r['terminal_state']
audit=json.loads((R/'var/t1787/root-audit.json').read_text())
require(audit['status']=='root_actual997_two_settlements_and_rejected_second_recall_verified' and audit['full_assets_verified']is True and audit['normal_recall_performed']is True,'Root original failure and bounded captured-field audit')
require(sha(P/'report.json')==audit['report_sha256'] and sha(P/'packets.ndjson')==audit['raw_sha256'],'Immutable actual report/raw')
require(audit['normal_recall_count']==1 and audit['second_recall_HTTP_status']==409 and audit['second_recall_wire_sent'] is False and audit['complete_six_pockets'] is False,'Partial cycle remains explicit')
# Fresh source/process/cache/HTTP/no-users verification, without a game POST.
runtime=json.loads((R/'var/t1787-runtime01.json').read_text());lease=json.loads((R/'var/t1787-lease01-active.json').read_text())
d=load('t1787_release_readonly','var/t1082_observe_slot2.py');s=d.local(runtime,expected_purpose='T1774 reviewed BA0..3 capture; own loopback only')
require(all(equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact fresh terminal state/no adoption')
require(lease['status']=='active'and lease['owner']=='root','Root release only');out=R/'var/t1787-lease01.json';require(not out.exists(),'Exclusive release')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
release=dict(status='released_after_root_audit_and_fresh_readonly',released_at_utc=now,offline_epoch=998,normal_close_verified=True,game_POSTs=0,source_cache_http_process_and_no_users_verified=True,terminal_state=s,root_audit_sha256=sha(R/'var/t1787/root-audit.json'))
(R/'var/t1787/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n')
lease.update(status='released',released_at_utc=now,offline_epoch=998,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha(R/'var/t1787/runtime-release-readonly01.json'))
out.write_text(json.dumps(lease,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','full_RX_payload_coverage','offline_epoch')}));print('Root lease released after fresh readonly confirmation')
