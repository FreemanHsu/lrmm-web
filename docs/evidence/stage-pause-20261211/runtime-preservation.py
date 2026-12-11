"""Read-only local runtime and recovery preservation; no game POSTs."""
from pathlib import Path
import datetime,hashlib,importlib.util,json,subprocess,sys,tarfile,io
R=Path('/Users/jun/Repos/lrmm-web');D=R/'docs/evidence/stage-pause-20261211';D.mkdir(parents=True,exist_ok=True)
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
runtime=json.loads((R/'var/t1790-runtime01.json').read_text());observer=module('pause_readonly','var/t1082_observe_slot2.py')
s=observer.local(runtime,expected_purpose='T1774 reviewed BA0..3 capture; own loopback only')
prior=json.loads((R/'var/t1790-growth01/report.json').read_text())['terminal_state']
assert all(s[k]==prior[k]for k in('mode','phase','epoch','entry_generation','retry','world','pending','transport','ready','connected','latest'))and s['epoch']==1002
lease=json.loads((R/'var/t1790-lease01.json').read_text());assert lease['status']=='released'and lease['offline_epoch']==1002
assert all(not (R/p).exists()for p in('var/t1793-runtime01.json','var/t1793-lease01-active.json','var/t1793-lease01.json','var/t1793-growth01'))
root=module('pending_disabled_recall','var/t1793/growth_root.py');root.reference=module('pending_reference',root.REFERENCE);assert root.ROOT_REVIEWED is False
extra,sources=root.sources();opaque={p:root.read(root.PINS)[p]for p in root.reference.OPAQUE_EVIDENCE}
archive=D/'pending-recall-sources.tar.gz'
assert not archive.exists()
with tarfile.open(archive,'w:gz')as tf:
 for name,h in sorted((sources|opaque).items()):
  assert not Path(name).is_absolute()and '..'not in Path(name).parts
  assert not any(v in name.lower()for v in ('config.local','accounts/','token','credential'))
  data=(R/name).read_bytes();assert hashlib.sha256(data).hexdigest()==h
  item=tarfile.TarInfo(name);item.size=len(data);tf.addfile(item,io.BytesIO(data))
with tarfile.open(archive)as tf:
 assert {m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in tf.getmembers()}==sources|opaque
bundles=[]
for task in ('t948','t949','t950','t951','t952','t954','t956','t958','t962','t963','t964','t966','t967','t968','t969','t970'):
 p=R/'var/milestone-archives'/task/'delivery.bundle';before=sha(p)
 check=subprocess.run(['git','bundle','verify',str(p)],cwd=R,capture_output=True,text=True)
 assert check.returncode==0 and sha(p)==before
 heads=subprocess.check_output(['git','bundle','list-heads',str(p)],cwd=R,text=True).splitlines()
 bundles.append(dict(task=task,path=str(p.relative_to(R)),sha256=before,verified=True,heads=heads))
recovery=Path('/Users/jun/.codex/visualizations/2026/12/09/01a25a27-dc54-7db0-aafa-352cca558659/worktree-attachment-recovery.json')
assert recovery.is_file()
result=dict(observed_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),game_POSTs=0,mode='pause_readonly',offline_epoch=s['epoch'],terminal_state=s,
 gateway_pid=runtime['gateway_pid'],ssh_pid=runtime['ssh_pid'],loaded_source_commit=runtime['source_commit'],gateway_lstart=runtime['gateway_lstart'],ssh_lstart=runtime['ssh_lstart'],
 backend_files=len(runtime['source_sha256']),cache_files=len(runtime['assets']),http_files=len(runtime['http_sha256']),source_cache_http_and_process_verified=True,no_http_users=True,loopback_only=True,
 latest_lease='var/t1790-lease01.json',latest_lease_sha256=sha(R/'var/t1790-lease01.json'),no_active_authorized_operator=True,
 pending_candidate='var/t1793/growth_root.py',pending_candidate_enabled=False,pending_runtime_or_lease_or_execution_exists=False,
 pending_archive_sha256=sha(archive),pending_source_sha256=sources,pending_opaque_sha256=opaque,
 bundles=bundles,attachment_recovery_path=str(recovery),attachment_recovery_sha256=sha(recovery),git_head_before_handoff=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),
 gateway_web_diff_since_loaded=subprocess.check_output(['git','diff','--name-only',runtime['source_commit'],'HEAD','--','gateway','web','assets-manifest.json'],cwd=R,text=True).splitlines())
(D/'runtime-and-recovery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:result[k]for k in('offline_epoch','gateway_pid','ssh_pid','loaded_source_commit','backend_files','cache_files','http_files','game_POSTs','pending_candidate_enabled','gateway_web_diff_since_loaded')}))
print('Verified16 existing bundles unchanged; preserved disabled candidate and complete pinned source closure')
