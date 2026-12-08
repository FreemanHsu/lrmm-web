"""Offline posthoc root review. Original T867 report/raw are immutable inputs."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,struct,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_area_stun_live as driver
source=ROOT/'docs/evidence/t867-area-heal-actual01'
raw=(source/'packets.ndjson').read_bytes(); report_bytes=(source/'report.json').read_bytes();r=json.loads(report_bytes)
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(raw)==r['raw_sha256']=='c540f4cdcb6486705d5e81dcf831dfabe971ad5e2690b27ca64ca7bcd0591391'
tracked=[];generated=[]
for p,h in r['source_sha256'].items():
 q=subprocess.run(['git','show',r['source_commit']+':'+p],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 if q.returncode:
  assert p.startswith('web/') and sha((ROOT/p).read_bytes())==h,p
  generated.append(p)
 else:
  assert sha(q.stdout)==h,p
  tracked.append(p)
states={t['step']:t['state'] for t in r['steps']};a=states['fresh_entry'];b=states['before_cast'];c=states['cast_result'];d=states['recovered']
assert [a['epoch'],b['epoch'],c['epoch'],d['epoch']]==[468,468,468,469]
assert [x['path'] for x in r['requests']]==['/api/login','/api/characters/select','/api/skill/area-heal','/api/resync','/api/logout']
assert all(x['http_status']==200 for x in r['requests']) and not r['errors'] and r['cancel_zero_POST']
driver.check_cast_counts(b,c)
assert driver.writes(d)=={'zone:send:100':1,'zone:send:105':1}
assert r['terminal_state']['epoch']==470 and r['terminal_state']['phase']=='offline' and not r['terminal_state']['connected'] and r['terminal_state']['world'] is None
rows=[json.loads(x) for x in raw.splitlines()];packets=[bytes.fromhex(x['data']) for x in rows]
assert all(p[0] in (0xbc,0x66,0x43,0x67,0x68,0x4a,0x46,0x44,0xce,0xbd,0x95) for p in packets)
idx=[i for i,p in enumerate(packets) if p[0]==0x95];assert idx==[59]
p=packets[59];assert len(p)==36 and p[:12].hex()=='951660031600010c00020400'
actual=[]
for offset in range(12,len(p),6):
 raw_result,identity,value,duplicate=struct.unpack_from('<BHHB',p,offset)
 assert raw_result==duplicate==1
 actual.append(dict(kind=identity>>13,id=identity&8191,raw_result=raw_result,value=value))
assert actual==[{k:v for k,v in x.items() if k in ('kind','id','raw_result','value')} for x in r['cast_receipt']['results']]
assert [p.hex() for p in packets[54:59]]==['bd000a05a9','bd010affff','bd020affff','bd030a779a','bd030b2f03']
proof=driver.heal12_proofs(rows[54:60],468,r['cast_receipt']['target'],r['frozen_owned_targets'],915)
assert proof==r['raw_proofs'];driver.verify_heal12_proofs(proof,r['cast_receipt'],r['frozen_owned_targets'])
# Recompute from complete steps with the fixed difference-copy behavior. No rewrite of historical report.
corrected=[driver.heal12_assets(a,x,prev,360) for x,prev in ((b,a),(c,b),(d,c))]
assert corrected[2]['crossed_epoch'] and corrected[2]['vitals']==r['asset_observations'][2]['vitals']
# Independent whole player and stable pet record comparisons, preserving every non-vital stat.
base=a['world']; final=d['world']
for w in (b['world'],c['world'],d['world']):
 for k in ('map','skills','skill_points','quests','synthesis_techniques'):
  assert w[k]==base[k],k
 assert w['initial_sections']['0x44']==base['initial_sections']['0x44']
 for k,v in base['player'].items():
  if k in ('hp','stats'):continue
  assert w['player'][k]==v,k
 assert w['player']['stats'][:10]+w['player']['stats'][12:]==base['player']['stats'][:10]+base['player']['stats'][12:]
 for key,pet in base['pets'].items():
  current=w['pets'][key]
  for k in ('storage','slot','resource','name','level','sex','variant','record91','experience','base_experience','next_experience','synergy','equipment_slots','equipment_items','equipment_durations'):
   assert current[k]==pet[k],(key,k)
  assert current['stats'][:10]+current['stats'][12:]==pet['stats'][:10]+pet['stats'][12:]
# Fresh recovery raw67 HP already regressed; this is not a renderer cache claim.
q=packets[98];assert q[:5].hex()=='6700002605' and len(q)==121
assert list(struct.unpack_from('<4H',q,83))==[41289,334,60724,705]
result=dict(review='finite_normal_cast_cancel_and_no_replay_accepted_persistence_open',source_commit=r['source_commit'],report_sha256=sha(report_bytes),raw_sha256=sha(raw),source_files=len(tracked)+len(generated),tracked_source_matches=len(tracked),generated_cache_matches=generated,raw_packets=len(rows),posthoc_review=True,original_report_unchanged=True,http_posts=5,normal_offline=470,actual_list=actual,corrected_asset_observations=corrected,first_pet_hp=[b['world']['pets']['0:0']['hp'],c['world']['pets']['0:0']['hp'],d['world']['pets']['0:0']['hp']],owner_mp=[b['world']['player']['stats'][11],c['world']['player']['stats'][11],d['world']['player']['stats'][11]],protected_assets='matched_except_explicit_vitals_and_known_countdown_timers',limits=['No new live operation by this review','Active-pet HP gain regressed in recovery raw67; persistence NOT accepted','No fresh SQL, normal-logout-first, Windows, lv1, multiplayer, rejection or uncertain-cut validation'])
assert (source/'report.json').read_bytes()==report_bytes and (source/'packets.ndjson').read_bytes()==raw
print(json.dumps(result,ensure_ascii=False,indent=2))
