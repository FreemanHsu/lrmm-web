import sys,json,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_self_effect_family_live import CLEANSE_EXTRA,cleanse_rows,cleanse_receipt,cleanse_progress
from live_owned_session import source_hashes
from owner_weaken_assets import check
out=ROOT/'var/t1007-cleanse-actual02';r=json.loads((out/'report.json').read_text())
assert r['status']=='observed_cleanse_confirmed' and all(r[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','cancel_zero_POST','hard_refresh_zero_POST','protected_assets_verified')) and not r['errors']
assert r['source_sha256']==source_hashes(CLEANSE_EXTRA)
assert [x['path'] for x in r['requests']]==['/api/login','/api/characters/select','/api/skill/owner-cleanse','/api/logout']
assert hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest()==r['raw_sha256']
full=[json.loads(l) for l in (out/'packets.ndjson').read_text().splitlines()]
rows=[x for x in cleanse_rows(ROOT/'var/transition-packets.ndjson',r['cast_capture_offset']) if x['epoch']==650];assert rows and all(x in full for x in rows)
(out/'cast-packets.ndjson').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows))
states={x['step']:x['state'] for x in r['steps']};body=r['requests'][2]['body'];before=states['before_cleanse_cast'];previous=None
for label in ('cleanse_cast_result','cleanse_hard_refreshed','cleanse_before_close'):
 s=states[label];proof=cleanse_receipt(s,before,body,body['request_id'],[x for x in rows if x['received_ms']<=s['bridge_ms']])
 if previous:cleanse_progress(previous,proof['receipt'])
 previous=proof['receipt'];assert s['packet_counts']['zone:send:152']==1
assert previous==r['raw_proofs']['receipt'] and previous['target']==dict(kind=0,id=22,generation=1,resource=543)
assert previous['effects_complete'] is False and not previous['expected_effects_all_ended_observed'] and previous['ended_effects_observed']==[dict(skill=25,effect=10)]
assert [x['data'] for x in rows if bytes.fromhex(x['data'])[0]==0x99]==['9916600119000000']
assert proof['adjacent_mp_debits']==[dict(before=899,after=839,packet='bd030b4703')]
assert not any(x['action']==0 for x in proof['target_effect_packets45'])
assert all(x['report']['safe'] and not x['report']['protected_differences'] for x in r['asset_checks'])
old=json.loads((ROOT/'var/t1007-cleanse-actual01/report.json').read_text());oldstate=next(x['state'] for x in old['steps'] if x['step']=='cleanse_before_close');fresh=states['fresh_cleanse_entry']
assert fresh['world']['skill_operation']==dict(oldstate['world']['skill_operation'],prior_session=True)
asset=check(oldstate,oldstate,fresh,prepared=True,skill=9,cast=False,observation_limit_seconds=600)
assert asset['safe'] and not asset['protected_differences']
assert all(reason=='cross_entry_pet_equipment_seconds' or reason.endswith(':cross_entry_vitals_requires_root_review') for reason in asset['requires_root_review'])
result=dict(status='accepted_finite_owned_pet25_consumption_only',actual_epoch=650,offline_epoch=651,source_commit=r['source_commit'],actual_target=previous['target'],raw99='9916600119000000',rawMP='bd030b4703',pet_start45_observed=False,only_end45=previous['ended_effects_observed'],effects_complete=False,poison_removal_verified=False,full_persistence_verified=False,six_protected_asset_checks=True,hard_refresh_zero_POST=True,prior_self648_receipt_display_only=True,self_to_pet_fresh_protected_loading=asset,limits=['Pet effect table remains unknown; no poison preimage/all-clear claim.','Fresh650 protects assets and shows prior648 receipt before any new business; this session later casts pet25, so not called zero-business observer.','All cross-entry HPMP remain unaccepted as persistence; independent zero-business recovery still pending.'])
(out/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('pet650 actual60MP+99/end45 only accepted; self648 prior receipt and protected loading checked')
