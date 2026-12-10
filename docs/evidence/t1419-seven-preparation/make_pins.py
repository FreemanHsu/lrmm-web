"""Fixed non-secret existing actual evidence, local only."""
from pathlib import Path
import json,hashlib
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1419'
paths=['var/t1400-dye808-actual01/report.json','var/t1400-dye808-actual01/packets.ndjson','var/t1400-dye808-actual01/root-audit.json','var/t1404/audit.json','var/t1400-lease01.json','var/t1405-selected-save01.json','var/t1405-selected-save01-lease.json']
read=lambda p:json.loads((R/p).read_text());sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
r,root,ind,lease,save,sl=[read(paths[i])for i in (0,2,3,4,5,6)]
assert root['status']=='root808_actual_verified' and ind['status']=='independent808_actual_verified'
assert root['report_sha256']==ind['report_sha256']==lease['report_sha256']==sha(paths[0])
assert root['raw_sha256']==ind['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==sha(paths[1])
assert lease['status']=='released' and lease['normal_close_verified'] is True
assert all(save[k] is True for k in ('complete','selected_fields_matched','console_logged_out','source_hashes_stable','evidence_stable','offline_unchanged'))
assert sl['status']=='released' and sl['result_sha256']==sha(paths[5])
value={'fixed_files':{p:sha(p)for p in paths},'snapshot':'root_final808','source':'actual808 final860; not a current lease or new observation','actual_report_status':r['status'],'root_audit':root['status'],'independent_audit':ind['status'],'selected_save_complete':True,'current_global_operation_rights':'root must independently establish after native/other slot activity finishes'}
(O/'predecessor.json').write_text(json.dumps(value,indent=2)+'\n')
print(json.dumps(value,indent=2))
