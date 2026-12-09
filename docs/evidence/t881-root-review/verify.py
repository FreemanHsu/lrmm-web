"""Bounded offline root review; immutable T881 actual03 inputs, no live calls."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_area_stun_live as driver
source=ROOT/'docs/evidence/t881-area-damage-actual03'
raw=(source/'packets.ndjson').read_bytes(); rb=(source/'report.json').read_bytes();r=json.loads(rb)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)==r['raw_sha256']=='5884fb9975d50448c0a44a04edb74237604fde08e99abad63c1cbc66f59b84c9'
tracked=[];generated=[]
for p,h in r['source_sha256'].items():
 q=subprocess.run(['git','show',r['source_commit']+':'+p],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 if q.returncode:
  assert p.startswith('web/') and sha((ROOT/p).read_bytes())==h,p
  generated.append(p)
 else:
  assert sha(q.stdout)==h,p
  tracked.append(p)
states={t['step']:t['state'] for t in r['steps']};b=states['before_cast'];c=states['cast_result'];d=states['recovered'];f=states['pre_logout']
assert [b['epoch'],c['epoch'],d['epoch'],f['epoch']]==[478,478,479,479]
assert [x['path'] for x in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/resync','/api/move','/api/move','/api/resync','/api/skill/area-damage','/api/resync','/api/logout']
assert all(x['http_status']==200 for x in r['requests']) and not r['errors'] and r['cancel_zero_POST']
driver.check_cast_counts(b,c)
assert driver.writes(d)=={'zone:send:100':1,'zone:send:105':1}
assert r['terminal_state']['epoch']==480 and r['terminal_state']['phase']=='offline' and not r['terminal_state']['connected'] and r['terminal_state']['world'] is None and r['normal_close_verified']
op=r['cast_receipt'];hist=d['world']['skill_operation']
assert op['status']==hist['status']=='confirmed' and hist['request_id']==op['request_id'] and hist['prior_session'] is True
rows=[json.loads(x) for x in raw.splitlines()];packets=[bytes.fromhex(x['data']) for x in rows]
assert [i for i,p in enumerate(packets) if p[0]==0x95]==[231]
assert not any(p[0]==0x99 for p in packets)
assert [p.hex() for p in packets[230:234]]==['bd030b2f03','951660041b00010d00020100011b80ca0801','bd040af82e1b00','bd030a8e98']
p=packets[231];assert len(p)==18
result,identity,value,duplicate=struct.unpack_from('<BHHB',p,12)
actual=dict(kind=identity>>13,id=identity&8191,raw_result=result,value=value)
assert actual==dict(kind=4,id=27,raw_result=1,value=2250) and result==duplicate
assert [{k:v for k,v in row.items() if k in actual} for row in op['results']]==[actual]
proof=driver.damage13_proofs(rows[230:234],478,22,op['target'],915)
assert proof==r['raw_proofs'];driver.verify_damage13_receipt(op,proof)
assert [s['world']['player']['stats'][11] for s in (b,c,f)]==[915,815,837]
assert [s['world']['entities']['4:27']['hp'] for s in (b,c,d)]==[13785,12024,12024]
assert op['results'][0]['damage_applied'] and not op['results'][0]['death_observed']
assert int.from_bytes(packets[232][3:5],'little')==12024
# Later BD absolute HP is authoritative; do not equate final HP to only the 95 subtraction.
assert [s['world']['player']['hp'] for s in (b,c,f)]==[39543,39054,39120]
assert int.from_bytes(packets[233][3:5],'little')==39054
assert packets[234].hex()=='6e16600040c20100000000' and 'status' not in b['world']['player'] and c['world']['player']['status']==0
full_diff=driver.differences(driver.assets(b['world']),driver.assets(f['world']))
assert full_diff==r['asset_differences'] and len(full_diff)==14
timer_paths=[]
for state in (c,d,f):
 a=deepcopy(driver.assets(b['world']));z=deepcopy(driver.assets(state['world']))
 for group,items in a['inventory'].items():
  if not isinstance(items,dict):continue
  for slot,item in items.items():
   if isinstance(item,dict) and 'duration' in item:
    current=z['inventory'][group][slot]
    assert type(item['duration']) is int and 0<=item['duration']-current['duration']<=15,(group,slot)
    if current['duration']!=item['duration']:timer_paths.append(f'{group}/{slot}')
    current['duration']=item['duration']
 for obj in (a,z):
  assert obj['player'].get('status',0)==0
  obj['player'].pop('status',None)
  obj['player'].pop('hp');obj['player']['stats'][10]=None
  for pet in obj['pets'].values():pet['stats'][10:12]=[None,None]
 assert a==z,'Unexpected asset change beyond explicit vitals and countdown timers'
assert f['world']['player']['gold']==4169224835 and f['world']['map']=='114' and f['world']['player']['cell']==[64,194]
assert (source/'report.json').read_bytes()==rb and (source/'packets.ndjson').read_bytes()==raw
print(json.dumps(dict(review='finite_lv2_single_actual_target_cancel_recovery_accepted',source_commit=r['source_commit'],report_sha256=sha(rb),raw_sha256=sha(raw),source_files=len(tracked)+len(generated),tracked_source_matches=len(tracked),generated_cache_matches=generated,raw_packets=len(rows),http_posts=len(r['requests']),actual_list=[actual],normal_offline=480,owner_mp=[915,815,837],owner_hp=[39543,39054,39120],monster_hp=dict(before=13785,actual95_damage=2250,later_absolute_BD=12024,recovered=12024),timer_paths=sorted(set(timer_paths)),full_asset_differences=full_diff,protected_assets='Complete inventory/equipment/pet records/skills/SP/GP/44/quests/techniques matched except listed vitals and known timers',limits=['One actual target only; no real multi-target/lv1/random-failure/rejection/uncertain-cut/PK/Windows evidence','Later BD monster HP override and owner HP loss are observed; cause of additional combat change is not attributed','Active-pet HP/MP reentry regression remains T874 debt, not fixed or accepted persistence','No new live action or SQL by this offline review; original report status unchanged']),ensure_ascii=False,indent=2))
