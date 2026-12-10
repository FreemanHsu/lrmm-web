from pathlib import Path
import hashlib,json,sys
root=Path.cwd();sys.path[:0]=[str(root/'tests/browser'),str(root/'gateway')]
import counter_learning_assets as c
r=json.loads((root/'var/t1444-completed01/report.json').read_text())
s=next(x['state'] for x in r['steps'] if x['step']=='completed_before_close')
raw=[json.loads(line) for line in (root/'var/t1444-completed01/packets.ndjson').read_text().splitlines()]
proof=c.entry(s,raw)
result=dict(status='historical877_entry_only_verified',epoch=s['epoch'],proof=proof,
    owner=s['world']['player'],skill_points=s['world']['skill_points'],pets=s['world']['pets'],
    future_fresh_verified=False,actual_growth_performed=False,
    sources={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in (
        'var/t1444-completed01/report.json','var/t1444-completed01/packets.ndjson',
        'var/t1609/REVIEW.md','var/t1609/evidence.json','tests/browser/counter_learning_assets.py')})
(root/'var/t1612/historical877.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],epoch=s['epoch'],captured_rows=proof['raw_count'],pets=len(s['world']['pets']))))
