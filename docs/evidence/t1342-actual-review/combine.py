"""Combine two completed disk-only audits; no transport or runtime operations."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1342'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
parts={p:read(OUT/f'{p}-audit.json')for p in ('acquire','prepared')}
reports={p:read(ROOT/f'var/t1337-{p}01/report.json')for p in parts}
def one(r,name):
 values=[s['state']for s in r['steps']if s['step']==name];assert len(values)==1;return values[0]
a_last=one(reports['acquire'],'refined_before_close');p_first=one(reports['prepared'],'refined_fresh');p_last=one(reports['prepared'],'refined_before_close')
for record in reports['acquire']['refined_attack_receipts']:
 slot=str(record['receipt']['slot']);assert p_first['world']['inventory']['pocket'][slot]==record['after']['world']['inventory']['pocket'][slot]
assert a_last['world']['player']['gold']==p_first['world']['player']['gold']==p_last['world']['player']['gold']==4144069835
for slot,option in zip(range(19,24),(2,4,8,16,32)):
 v=a_last['world']['inventory']['pocket'][str(slot)];assert v['item']==201 and v['option']==option and v['option_level']==1
 assert v==p_first['world']['inventory']['pocket'][str(slot)]==p_last['world']['inventory']['pocket'][str(slot)]
assert '25'not in p_last['world']['inventory']['pocket']
assert p_last['world']['inventory']['pocket']['24']==dict(slot=24,item=201,count=1,option=64,option_level=1,duration=0,synergy=0,synergy_level=0)
for p in parts:
 assert parts[p]['phases'][p]['owner_hp_before']==parts[p]['phases'][p]['owner_hp_after']==39543
 for s in (one(reports[p],'refined_fresh'),one(reports[p],'refined_before_close')):assert s['world']['player']['stats'][11]==915
 for name in ('root-audit.json',):assert (ROOT/f'docs/evidence/t1337-{p}01/{name}').read_bytes()==(ROOT/f'var/t1337-{p}01/{name}').read_bytes()
 for name in ('lease-active','lease','runtime','offline-after'):
  path=f't1337-{p}01-{name}.json';assert (ROOT/f'docs/evidence/t1337-{p}01/{path}').read_bytes()==(ROOT/'var'/path).read_bytes()
pins={k:v for p in parts.values()for k,v in p['input_sha256'].items()}
for phase in parts:
 mapping=read(OUT/f'{phase}-mapping-and-bounds.json')
 for k,v in mapping['input_sha256'].items():
  if k in pins:assert pins[k]==v
  pins[k]=v
assert all(sha(ROOT/p)==h for p,h in pins.items())
result=dict(status='independent881_acquire_prepared_verified',phases={p:parts[p]['phases'][p]for p in parts},input_sha256=pins,scope='Independent disk-only review of actual original packets, models/SSE/full snapshots, bounded source archives/Git blobs and normal close. No live actions or SQL. Not selected-save, effects, active-pet rollback or Windows verification.')
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Both actual phases, acquired source mapping, five old201, archive copies and pinned originals verified unchanged.')
