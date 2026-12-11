from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import importlib.util,json,sys,hashlib
sys.dont_write_bytecode=True
R=Path.cwd();P=R/'var/t1736-growth01';D=R/'var/t1736/post-failure-review';D.mkdir(exist_ok=True)
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()]
s=deepcopy(r['steps'][-1]['state']);first=next(x['state']for x in r['steps']if x['step']=='fresh_entry_candidate_unvalidated')
assert r['status']=='failed'and s['epoch']==950 and s['last_event_id']==5826
spec=importlib.util.spec_from_file_location('t1736_original_safe_reader',R/'var/t1736/growth_root.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
x=SimpleNamespace(journal=R/'var/standalone-events.ndjson',auth_offset=r['authentication_journal_offset'],report=deepcopy(r),out=D,save=lambda:None,rows=lambda:rows,navigation_boundary=deepcopy(first))
events=m.safe_events(x,s)
for k in ['growth_journal_boundary','growth_navigation_boundary']:(D/(k+'.json')).write_text(json.dumps(x.report[k],indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=dict(status='original_journal_safe_events_through_zero_business_failed_candidate',original_report_sha256=sha(P/'report.json'),through_event_id=s['last_event_id'],safe_count=len(events),synthetic_events=False,game_actions=0,original_first_candidate_navigation_anchor=True,first_candidate_asset_acceptance_claimed=False,source_reader_sha256=sha(R/'var/t1736/growth_root.py'),collector_sha256=sha(Path(__file__)))
(D/'collection.json').write_text(json.dumps(meta,indent=2)+'\n');print({k:meta[k]for k in ['status','safe_count','through_event_id']})
