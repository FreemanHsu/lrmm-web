from pathlib import Path
import sys,json,hashlib
from copy import deepcopy
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')];import test_pet_target_live as d
out=R/'var/t1021-pet18-actual02';r=json.loads((out/'report.json').read_text());ss={x['step']:x['state']for x in r['steps']};rows=[json.loads(x)for x in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_confirmed_requires_root_review'and r['actual_outcome']=='confirmed'and r['source_hashes_stable']and r['normal_close_verified']and r['ended_offline']and not r['errors']and not r.get('cleanup_error')
assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
paths=[x['path']for x in r['requests']];assert paths==['/api/login','/api/characters/select','/api/pets/summon',d.POSITIVE_PATH,'/api/pets/recall','/api/resync','/api/logout']and all(x['http_status']==200 for x in r['requests'])
assert r['revival_skipped_already_alive']and r['cancel_zero_POST']and r['hard_refresh_zero_POST']
for name,summon in [('summon',True),('recall',False)]:
 b=ss['before_'+name];a=ss[name+'_result'];req=next(x['body']for x in r['requests']if x['path']=='/api/pets/'+name);life=d.preparation_lifecycle(b,[x for x in rows if x['received_ms']<=b['bridge_ms']]);proof=d.positive_lifecycle(b,a,req,req['request_id'],life,[x for x in rows if b['bridge_ms']<x['received_ms']<=a['bridge_ms']],summon=summon);assert proof['receipt']['status']=='confirmed'
b=ss['before_cast'];a=ss['cast_result'];req=next(x['body']for x in r['requests']if x['path']==d.POSITIVE_PATH);op=r['cast_receipt'];proof=d.positive_proof(b,req,req['request_id'],rows,op);assert d.positive_verify(op,req,req['request_id'],proof)=='confirmed';d.send_delta(b,a,0x98)
cast_stats=[x['data'] for x in proof['evidence']['mp'] if x['received_ms'] <= a['bridge_ms']]
assert cast_stats==['bd000b3100']
assert [x['data']for x in proof['evidence']['mp']]==['bd000b3100','bc0000005c001d005300370007000700080020000e00620231006202410000']and [x['data']for x in proof['evidence']['alarms']]==['99160c0112000000']and [x['data']for x in proof['evidence']['effects']]==['4503160000011205']
assert b['world']['pets']['0:0']['stats'][11]==65 and a['world']['pets']['0:0']['stats'][11]==49
expected=d.full_assets(b['world']);expected['pets']['0:0']['stats'][11]=49;expected['player']['effects']=[{'kind':18,'slot':5}]
assert expected==d.full_assets(a['world'])==d.full_assets(ss['hard_refreshed']['world'])
assert d.writes(a)==d.writes(ss['hard_refreshed'])and a['epoch']==ss['hard_refreshed']['epoch']==704 and ss['hard_refreshed']['pet_positive_operation']==op
pet=expected['pets'].pop('0:0');pet.update(storage=1,slot=5);expected['pets']['1:5']=pet
assert expected==d.full_assets(ss['recall_result']['world'])==d.full_assets(ss['final_assets']['world'])
for key,p in ss['recall_result']['world']['pets'].items():assert d.origin_bytes(p)==d.origin_bytes(ss['final_assets']['world']['pets'][key])
end=ss['final_assets'];assert end['epoch']==705 and end['world']['pets']['1:5']['stats'][10:14]==[610,49,610,65]and end['world']['inventory']['pocket']['2']['count']==7 and end['world']['player']['gold']==8004676
assert end['world']['skill_effects']['effects']==[dict(skill=18,effect=5)]and d.writes(end)=={'zone:send:100':1,'zone:send:105':1}
t=r['terminal_state'];assert t['epoch']==706 and t['phase']=='offline'and t['world']is None and t['pending']is None and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=705,complete=True,roles=['login','manager','zone'])
review=dict(status='verified_first_successful_pet18_owner_three_proofs',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest(),source_commit=r['source_commit'],source_unchanged=True,epoch=704,pet_resource=278,pet_level=35,skill=18,level=3,pet_mp=[65,49],owner_mp_unchanged=15,raw_result=1,owner_effect_start=dict(skill=18,effect=5),unique_send98=True,revival_count=0,revive_scroll_count=7,gold=8004676,preview_cancel_zero_POST=True,hard_refresh_zero_POST=True,normal_recall_pocket=5,recovery_epoch=705,all_six_raw67_equal=True,complete_assets_expected_changes_only=True,current_pet_vitals_saved=[610,49,610,65],owner_effect_in_fresh66=True,normal_close_verified=True,offline_epoch=706,limits=['Specific recalled pet HPMP and complete protected assets equal after705 recovery; global active-pet cross-entry rollback unresolved.','705 still has effect5 at4603.97ms after write; no natural expiration or exact6000ms duration acceptance.','No resistance14, own-pet targets, coverage/benefit, independentSQL or Windows acceptance.'])
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');print('Root verified real18 MP65→49 +99(1)+45start, cancel/refresh0POST, recall5/705 sixorigins/fullassets/61049 saved, offline706')
