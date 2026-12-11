from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import importlib.util,json,sys,hashlib
sys.dont_write_bytecode=True
R=Path.cwd();P=R/'var/t1730-growth01';D=R/'var/t1730/post-failure-review';D.mkdir(exist_ok=True)
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()]
s=deepcopy(r['steps'][-1]['state']);assert r['steps'][-1]['step']=='root_failed_current_candidate_unvalidated'and s['epoch']==948 and s['last_event_id']==5728
spec=importlib.util.spec_from_file_location('t1730_original_safe_reader',R/'var/t1730/growth_root.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
x=SimpleNamespace(journal=R/r['growth_journal_boundary']['journal'],auth_offset=r['growth_journal_boundary']['offset'],report=deepcopy(r),out=D,save=lambda:None,rows=lambda:rows,navigation_boundary=r['navigation_boundary'],growth=SimpleNamespace(initial=next(q['state']for q in r['steps']if q['step']=='growth_cycle_1_fresh_candidate_unvalidated')))
events=m.safe_events(x,s)
for k in ['growth_journal_boundary','growth_navigation_boundary']:(D/(k+'.json')).write_text(json.dumps(x.report[k],indent=2)+'\n')
old=json.loads((P/'growth-safe-events.json').read_text());assert events[:len(old)]==old
source_sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=dict(status='original_journal_safe_events_extended_through_failed_candidate',original_report_sha256=source_sha(P/'report.json'),original_events_sha256=source_sha(P/'growth-safe-events.json'),original_boundary=deepcopy(r['growth_journal_boundary']),new_safe_count=len(events),old_safe_count=len(old),through_event_id=s['last_event_id'],new_types=[e['type']for e in events[len(old):]],synthetic_events=False,game_actions=0,source_reader_sha256=source_sha(R/'var/t1730/growth_root.py'))
(D/'collection.json').write_text(json.dumps(meta,indent=2)+'\n');print({k:meta[k]for k in ['status','new_safe_count','old_safe_count','through_event_id','new_types']})
