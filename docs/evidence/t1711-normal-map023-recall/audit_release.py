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
P=R/'var/t1711-growth01';r=json.loads((P/'report.json').read_text());t=r['terminal_state']
audit=json.loads((R/'var/t1711/root-audit.json').read_text())
require(audit['status']=='root_actual942_strict_reentry_and_normal_recall_verified' and audit['normal_recall_performed']is True,'Root complete actual recall audit')
require(sha(P/'report.json')==audit['report_sha256'] and sha(P/'packets.ndjson')==audit['raw_sha256'],'Immutable actual report/raw')
require(sha(R/'var/t1715/fireball_growth_assets.py')==audit['corrected_asset_sha256'],'Exact root-reviewed correction')
# Fresh source/process/cache/HTTP/no-users verification, without a game POST.
runtime=json.loads((R/'var/t1711-runtime01.json').read_text());lease=json.loads((R/'var/t1711-lease01-active.json').read_text())
d=load('t1711_release_readonly','var/t1082_observe_slot2.py');s=d.local(runtime,expected_purpose='T1603 reviewed RX92 and RX5F feedback; own loopback only')
require(all(equal(s[k],t[k])for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest')),'Exact fresh terminal state/no adoption')
require(lease['status']=='active'and lease['owner']=='root','Root release only');out=R/'var/t1711-lease01.json';require(not out.exists(),'Exclusive release')
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
release=dict(status='released_after_root_audit_and_fresh_readonly',released_at_utc=now,offline_epoch=943,normal_close_verified=True,game_POSTs=0,source_cache_http_process_and_no_users_verified=True,terminal_state=s,root_audit_sha256=sha(R/'var/t1711/root-audit.json'))
(R/'var/t1711/runtime-release-readonly01.json').write_text(json.dumps(release,indent=2)+'\n')
lease.update(status='released',released_at_utc=now,offline_epoch=943,normal_close_verified=True,report_sha256=audit['report_sha256'],raw_sha256=audit['raw_sha256'],root_audit_sha256=release['root_audit_sha256'],release_attestation_sha256=sha(R/'var/t1711/runtime-release-readonly01.json'))
out.write_text(json.dumps(lease,indent=2)+'\n')
print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','normal_recall_performed','offline_epoch')}));print('Root lease released after fresh readonly confirmation')
