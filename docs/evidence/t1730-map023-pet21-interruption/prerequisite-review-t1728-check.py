"""Bounded readonly review: archived original level-up packets, no invented stats/rewards."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,gzip,struct,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from pet_growth import parse_pet_growth
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
import fireball_growth_assets as ga
import fireball_growth_once as flow
source=json.loads((R/'docs/evidence/t619-pet-growth-source.json').read_text())
for w in source['windows']:assert hashlib.sha256(bytes.fromhex(w['hex'])).hexdigest()==w['sha256']
findings=[]
for case in ('02','06','08','10'):
 folder=R/('docs/evidence/t1019-actual'+case)
 rows=[json.loads(x)for x in gzip.decompress((folder/'packets.ndjson.gz').read_bytes()).splitlines()]
 b8s=[q for q in rows if len(bytes.fromhex(q['data']))==50 and q['data'].startswith('b800')]
 assert len(b8s)==1
 row=b8s[0];value=parse_pet_growth(bytes.fromhex(row['data']))
 life=PetLifecycle(row['epoch']);observed=[]
 for i,q in enumerate(rows,1):
  if q['epoch']!=row['epoch']or q['received_ms']>row['received_ms']:continue
  b=bytes.fromhex(q['data'])
  if b[0] in (0x67,0x8f,0x53,0x8e)or b[0]in(0xbc,0xbd,0xb6,0xb8)and b[1]<3:
   before=life.snapshot();life.apply(b,row['epoch'],i)
   if q==row:
    old=before['records']['0:0'];new=life.snapshot()['records']['0:0']
    assert old['generation']==new['generation']
    view=new['projection']['view'];assert tuple(view['stats'])==value['stats']
    assert new['projection']['origin']==old['projection']['origin']
    observed=dict(level=[old['projection']['view']['level'],view['level']],mp=[old['projection']['view']['stats'][11],view['stats'][11]],maxmp=[old['projection']['view']['stats'][13],view['stats'][13]],hp=view['hp'],maxhp=view['max_hp'],next_experience=view['next_experience'])
 findings.append(dict(archive=str(folder.relative_to(R)),packet=row,decoded={**value,'stats':list(value['stats'])},observed=observed))
# Existing full raw/SSE reducer on the actual last historical pet20 upgrade.
folder=R/'docs/evidence/t1019-actual10';r=json.loads(gzip.decompress((folder/'report.json.gz').read_bytes()));rows=[json.loads(x)for x in gzip.decompress((folder/'packets.ndjson.gz').read_bytes()).splitlines()]
s=next(x['state']for x in r['steps']if x['step']=='before_pet_recall')
proof=ga.g.growth_raw_proof(s,r['events'],rows)
assert proof['pet_b8_reserved_are_not_free_points']is True
current=json.loads((R/'var/t1726-growth01/report.json').read_text());last=next(x['state']for x in reversed(current['steps'])if 'state'in x and x['state'].get('world'))
flow.fresh_scope(last,map_id='023',wounded023_growth=True)
output=dict(original_static_windows_verified=len(source['windows']),historical_real_b8=findings,actual692_full_raw_sse_replayed=True,raw_proof=proof,current946=dict(epoch=last['epoch'],owner={k:last['world']['player'][k]for k in('level','experience','next_experience','hp','max_hp')},sp=last['world']['skill_points'],pet={k:last['world']['pets']['1:1'][k]for k in('resource','level','experience','next_experience','hp','max_hp','stats')},batch=current['growth_batch']),new_pet21_stats_predicted=False,new_gameplay=False)
(D/'findings.json').write_text(json.dumps(output,indent=2)+'\n')
print(json.dumps(dict(original_windows=len(source['windows']),historical_pet_upgrades=[x['observed']for x in findings],actual692_full_raw_sse=True,current946_scope=True)))
