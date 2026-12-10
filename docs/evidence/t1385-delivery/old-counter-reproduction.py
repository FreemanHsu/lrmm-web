"""Only actual before/terminal counters, not a fabricated actual after snapshot."""
from pathlib import Path
import gzip,json,traceback
p=Path('docs/evidence/t1377-actual01');r=json.loads(gzip.decompress((p/'report.json.gz').read_bytes()))
b=next(x['state']for x in r['steps']if x['step']=='dye807_before_buy');t=r['terminal_state']
w=lambda s:{k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}
expected=w(b);expected['zone:send:157']=expected.get('zone:send:157',0)+1
print(json.dumps(dict(actual_public_after_saved=False,report_status=r['status'],before=w(b),terminal=w(t),comparison_scope='original counter predicate only; terminal is not online receipt after')))
try:assert expected==w(t),'Exactly one transaction write required'
except AssertionError:traceback.print_exc();raise SystemExit(1)
