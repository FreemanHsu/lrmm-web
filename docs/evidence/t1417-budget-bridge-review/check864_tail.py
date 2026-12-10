"""Only completed actual864 local evidence; no action capabilities."""
from pathlib import Path
import json,hashlib,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1417';sys.path.insert(0,str(OUT))
import partial_assets_budget_bridge as p
d=ROOT/'var/t1411-resume_pets01';r=json.loads((d/'report.json').read_text());rows=[json.loads(v)for v in(d/'packets.ndjson').read_text().splitlines()]
one=lambda name:next(v['state']for v in r['steps']if v['step']==name)
a,b=one('fresh_complete'),one('root_failed_current')
proof=p.base.validate_step(a,b,rows,baseline=a)
tail=[v for v in rows if v['received_ms']>b['bridge_ms']]
assert not tail, 'Unreviewed tail after last online state'
assert r['status']=='failed' and r['normal_close_verified'] is True and r['ended_offline'] is True
out=dict(status='actual864_fresh_to_last_online_assets_verified',report_sha256=hashlib.sha256((d/'report.json').read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((d/'packets.ndjson').read_bytes()).hexdigest(),fresh_epoch=a['epoch'],last_epoch=b['epoch'],fresh_bridge_ms=a['bridge_ms'],last_bridge_ms=b['bridge_ms'],proof=proof,tail_rows=0,original_status=r['status'],vital_rollback_resolved=False)
(OUT/'actual864-tail-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items()if k!='proof'},ensure_ascii=False))
