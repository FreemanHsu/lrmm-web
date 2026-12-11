"""Local binding of root's release record; no onsite assertion."""
from pathlib import Path
import json,hashlib
R=Path.cwd();D=R/'var/t1741'
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
read=lambda p:json.loads((R/p).read_text())
a=read('var/t1740-lease01-active.json');l=read('var/t1740-lease01.json');root=read('var/t1740/root-audit.json')
assert l['status']=='released'and l['offline_epoch']==953 and l['normal_close_verified']is True
assert all(l[k]==v for k,v in a.items()if k!='status')
assert l['report_sha256']==root['report_sha256']==sha('var/t1740-growth01/report.json')
assert l['raw_sha256']==root['raw_sha256']==sha('var/t1740-growth01/packets.ndjson')
assert l['root_audit_sha256']==sha('var/t1740/root-audit.json')
assert root['source_archive_sha256']==sha('var/t1740-growth01/execution-sources.tar.gz')
assert root['status']=='root_actual952_passive_recovery_and_normal_recall_verified'and root['source_count']==642 and root['opaque_count']==9
assert root['latest952_persistence_verified']is False and root['global_vital_rollback_resolved']is False
paths=['var/t1740-lease01-active.json','var/t1740-lease01.json','var/t1740/root-audit.json','var/t1740-growth01/report.json','var/t1740-growth01/packets.ndjson','var/t1740-growth01/execution-sources.tar.gz','var/t1741/audit.py','var/t1741/audit.json','var/t1741/replayed.json']
result=dict(status='root_released_record_bound',offline_epoch=953,normal_close_verified=True,independent_onsite_attestation=False,previous_audit_release_pending_superseded=True,sha256={p:sha(p)for p in paths})
(D/'release-binding.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
