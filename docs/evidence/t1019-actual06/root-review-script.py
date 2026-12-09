import sys,json,hashlib
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
r=json.loads((R/'var/t1019-actual06/report.json').read_text());ss={x['step']:x['state']for x in r['steps']};rows=read_rows(R/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert {x['epoch']for x in rows}=={679,680}
out=R/'var/t1019-actual06';data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
assert r['status']=='partial' and r['stop_reason']=='pet_half_health_or_death_stop' and r['kills_verified']==2 and len(r['fights'])==2 and not r['errors']
for fight in r['fights']:
 before,after=fight['before'],fight['after'];ref=d.growth_reference(before);ref['_battle_binding']=fight['target'];ref['_battle_floor']=before['last_event_id'];d.growth_raw_proof(after,r['events'],rows);d.growth_assets(ref,after,r['events']);batch=d.settlement_batch(after,r['events'],binding=fight['target'],floor=before['last_event_id'],initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points']);assert batch['complete'] and fight['kill_verified']
 assert int(after['world']['player']['experience'])-int(before['world']['player']['experience'])==2600
 assert int(after['world']['pets']['0:0']['experience'])-int(before['world']['pets']['0:0']['experience'])==2600
before=ss['before_pet_recall'];recalled=ss['pet_recall_result'];end=ss['before_normal_close']
d.growth_recall_sequence(before,recalled,r['events'],rows);d.growth_raw_proof(end,r['events'],rows);d.original_cross(recalled['world']['pets'],end['world']['pets']);ref=d.growth_reference(recalled);ref['pets']=end['world']['pets'];ref['_event_floor']=end['last_event_id'];ref['_roster_revision']=end['world']['pet_roster_revision'];d.growth_assets(ref,end)
assert r['normal_close_verified'] and r['ended_offline'] and r['growth_save_verified'] and all(x['status']==200 for x in r['responses'])
assert r['terminal_state']['epoch']==681 and r['terminal_state']['world'] is None and r['terminal_state']['pending'] is None and r['terminal_state']['transport']['zone_connections']==0 and r['terminal_state']['transport']['last_close']==dict(epoch=680,complete=True,roles=['login','manager','zone'])
assert end['world']['player']['level']==17 and end['world']['player']['experience']=='36100' and end['world']['pets']['1:1']['experience']=='42269' and end['world']['pets']['1:1']['stats'][10:14]==[155,54,155,54]
proof=dict(status='verified_slot2_growth_baseline',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),source_commit=r['source_commit'],baseline_step='before_normal_close',baseline_state_sha256=d.digest(end),full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,raw_sha256=hashlib.sha256(data).hexdigest(),kills_verified=2,owner_level=17,owner_xp='36100',pet_level=18,pet_xp='42269',pet_stats=[155,54,155,54],xp_delta_owner_and_pet=5200,normal_recall=True,recovery_epoch=680,offline_epoch=678,stop_reason=r['stop_reason'],save_claim='Bounded current full growth/assets/208 vitals after recall and owned recovery only; general prior cross-entry vitals debt remains')
assert r['natural_wait']['zero_POST'] and r['natural_wait']['reason']=='actual_full_hp_mp' and r['natural_wait']['elapsed_seconds']<=120
proof['natural_wait']={k:r['natural_wait'][k]for k in ('seconds_limit','elapsed_seconds','reason','zero_POST','healing_inferred')}
(out/'root-review.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');(out/'growth-baseline-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print('Root verified2 current197 kills, double+5200, owner17, pet18 full155/54 recalled/saved, normaloffline681')
