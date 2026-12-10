"""Finite exact send counters; no inference from RX opcode84."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=R/'var/t1422-learning01';r=json.loads((D/'report.json').read_text())
wanted={'fresh_entry':{100:1,105:1},'before_learning_7':{100:1,105:1,166:5},'learning_result_7':{100:1,105:1,166:6},'counter_learning_reloaded':{100:1,105:1,166:6},'recovered':{100:1,105:1}}
for name,counts in wanted.items():
 s=next(q['state']for q in r['steps']if q['step']==name)
 assert {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:'+str(k):v for k,v in counts.items()}
out=dict(status='exact_zone_send_counts_verified',report_sha256=hashlib.sha256((D/'report.json').read_bytes()).hexdigest(),counts=wanted,meaning='five menu A6 plus sole learning A6; fresh/recovery only64+69; no movement/allocation/cast')
(R/'var/t1427/send-counts.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'])
