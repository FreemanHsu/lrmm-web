import sys,json,hashlib
from pathlib import Path
from copy import deepcopy
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from owner_weaken_assets import check
from entry import map_entry
out=ROOT/'var/t1013-observe01';r=json.loads((out/'report.json').read_text());old=json.loads((ROOT/'var/t1013-selected-attack03/report.json').read_text());proof=json.loads((ROOT/'var/t1013-selected-attack03/root-review.json').read_text());assert proof['status']=='accepted_two_selected_member_attacks'
assert r['status']=='observed_normal_entry_and_close'and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','zero_business_intents'))and not r['errors']and not r.get('cleanup_error')
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout'];assert hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
initial=deepcopy(next(x['state']for x in old['steps']if x['step']=='hard_refreshed'));first=next(x['state']for x in old['steps']if x['step']=='fresh_entry');rows=[json.loads(l)for l in (out/'packets.ndjson').read_text().splitlines()]
# Comparison-only baseline: timers were read at fresh659, not newly sampled by hard refresh.
# Preserve actual snapshots; use first observation for elapsed bounds. Known B6 updated
# projected XP, while origin is still old67; reconcile only proven XP bytes in comparison.
adjustments=dict(timer_bound_start='actual659 fresh_entry bridge_ms',original_end_snapshot_ms=initial['bridge_ms'],bound_start_ms=first['bridge_ms'],raw67_experience=[])
initial['bridge_ms']=first['bridge_ms']
for key in('0:1','0:2'):
 p=initial['world']['pets'][key];b=bytearray.fromhex(p['origin']['record_hex']);before=int.from_bytes(b[37:45],'little');assert int(p['experience'])==before+600
 adjustments['raw67_experience'].append(dict(actor=key,offset=37,length=8,before=str(before),after=p['experience'],proof='two original B6 +300, separately root-verified'))
 b[37:45]=int(p['experience']).to_bytes(8,'little');p['record_hex']=p['origin']['record_hex']=b.hex();p['raw_hash']=p['origin']['raw_hash']=hashlib.sha256(b).hexdigest()
last=initial;review={}
for label in('fresh_entry','recovered','final_assets'):
 s=next(x['state']for x in r['steps']if x['step']==label);w=s['world'];a=check(initial,last,s,prepared=True,skill=9)
 assert a['safe']and not a['protected_differences']and all(reason=='cross_entry_pet_equipment_seconds'or reason.endswith(':cross_entry_vitals_requires_root_review')for reason in a['requires_root_review'])
 assert s['pending']is None and w['combat']['target']is None and w['owner_motion_eligibility']['kind']=='entry'and not w['owner_motion_eligibility']['confirmed']
 assert {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'}=={'zone:send:100':1,'zone:send:105':1}
 packets=[bytes.fromhex(q['data'])for q in rows if q['epoch']==s['epoch']];raw66=[b for b in packets if b[0]==0x66];assert len(raw66)==1;entry=map_entry(raw66[0],0)
 assert entry['map']==w['map']=='003'and entry['player']['cell']==w['player']['cell']==[47,168]and entry['player']['experience']==w['player']['experience']==initial['world']['player']['experience']
 for key,p in w['pets'].items():
  orig=bytes.fromhex(p['origin']['record_hex']);assert hashlib.sha256(orig).hexdigest()==p['origin']['raw_hash']and len([b for b in packets if b==b'\x67'+orig])==1
  assert str(int.from_bytes(orig[37:45],'little'))==p['experience']==initial['world']['pets'][key]['experience']
 a.update(raw66_hex=raw66[0].hex(),all8_original67_match=True,experience_loaded_from_original_packets=True,owner_saved_cell=[47,168],vitals_accepted_as_persistence=False);review[label]=a;last=s
result=dict(status='accepted_independent_protected_experience_and_owner_position_loading',fresh_epoch=661,recovered_epoch=662,offline_epoch=663,comparison_only_adjustments=adjustments,asset_reviews=review,zero_business=True,hpmp_persistence_verified=False,pet_vital_rollback_fixed=False,limits=['Comparison anchor uses earliest actual observation of timers; saved actual snapshots remain unchanged.','Only XP bytes independently proved by two B6 are reconciled in old raw-origin comparator copy; fresh original67 independently matched.','Pet1/2 MP769 before logout became712 fresh then natural recovery; not fixed or accepted as persistence.','No new attacks, no replay, no Windows/full combat claim.'])
(out/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('Independent661/662 original66+all8raw67 protected/XP/owner47,168 accepted, MP rollback remains')
