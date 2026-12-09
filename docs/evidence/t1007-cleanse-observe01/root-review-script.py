import sys,json,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from owner_weaken_assets import check
from entry import map_entry
from live_owned_session import source_hashes
from observe_owned_session import EXTRA
out=ROOT/'var/t1007-cleanse-observe01';r=json.loads((out/'report.json').read_text());prev=json.loads((ROOT/'var/t1007-cleanse-actual02/report.json').read_text())
assert r['status']=='observed_normal_entry_and_close' and all(r[k] is True for k in ('normal_close_verified','ended_offline','source_hashes_stable','zero_business_intents')) and not r['errors']
assert r['source_sha256']==source_hashes(EXTRA)
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout']
assert hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
rows=[json.loads(x) for x in (out/'packets.ndjson').read_text().splitlines()];initial=next(x['state'] for x in prev['steps'] if x['step']=='cleanse_before_close');last=initial;review={}
for label in ('fresh_entry','recovered','final_assets'):
 s=next(x['state'] for x in r['steps'] if x['step']==label);w=s['world'];record=check(initial,last,s,prepared=True,skill=9,cast=False,observation_limit_seconds=600)
 assert record['safe'] and not record['protected_differences']
 assert all(reason=='cross_entry_pet_equipment_seconds' or reason.endswith(':cross_entry_vitals_requires_root_review') for reason in record['requires_root_review'])
 assert w['skill_operation']==dict(initial['world']['skill_operation'],prior_session=True)
 assert w['owner_motion_eligibility']['kind']=='entry' and not w['owner_motion_eligibility']['confirmed']
 assert {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:') and k!='zone:send:None'}=={'zone:send:100':1,'zone:send:105':1}
 packets=[bytes.fromhex(x['data']) for x in rows if x['epoch']==s['epoch']]
 raw66=[p for p in packets if p[0]==0x66];assert len(raw66)==1
 entry=map_entry(raw66[0],0);assert entry['map']==w['map']=='003'
 assert all(entry['player'][k]==w['player'][k] for k in ('name','type','entity_id','cell','effects'))
 for key,p in w['pets'].items():
  orig=bytes.fromhex(p['origin']['record_hex']);assert hashlib.sha256(orig).hexdigest()==p['origin']['raw_hash']
  assert len([raw for raw in packets if raw==b'\x67'+orig])==1
 record.update(old650_receipt_only=True,raw66_hex=raw66[0].hex(),all8_original67_match=True,owner_saved_cell=entry['player']['cell'],vitals_accepted_as_persistence=False)
 review[label]=record;last=s
result=dict(status='accepted_independent_zero_business_protected_loading',epochs=[review[k]['crossed_epoch'] for k in review],fresh_epoch=652,recovered_epoch=653,offline_epoch=654,old_skill_epoch=650,zero_business=True,full_persistence_verified=False,pet_vital_rollback_fixed=False,asset_reviews=review,limits=['Only protected assets, original66/67 and historical receipt isolation accepted.','Owner/pet HPMP natural evolution and cross-entry changes remain observations, not full persistence.','No new25 or poison removal evidence in this observer.'])
(out/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('independent652/653 zero business/raw66+8raw67/assets/historical650 receipt accepted; HPMP persistence unaccepted')
