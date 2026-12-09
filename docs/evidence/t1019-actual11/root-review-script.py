import sys,json,hashlib
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
n=sys.argv[1];out=R/f'var/t1019-actual{n}';r=json.loads((out/'report.json').read_text());ss={x['step']:x['state']for x in r['steps']};a=json.loads((R/f'var/t1019-args{n}.json').read_text());initial_epoch=r['authentication_boundaries'][0]['epoch'];recovery_epoch=r['authentication_boundaries'][-1]['epoch']
extra=False
for boundary in r['authentication_boundaries']:
 closes={}
 for snap in boundary['snapshots']:
  state=dict(snap,mode='standalone',world=ss.get('entry_'+str(snap['epoch']),{}).get('world')if snap['ready']else None)
  auth=d.q.auth_progress(state,r['events'],closes,start_epoch=boundary['start_epoch'],start_retry=boundary['start_retry'],origin_close=boundary['origin_close'],extra_available=not extra,goal=boundary['goal'])
 assert auth['accepted'] and all(boundary[k]==v for k,v in auth.items())
 extra=extra or auth['extra_used']
rows=read_rows(R/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert {x['epoch']for x in rows}=={initial_epoch,recovery_epoch}
data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
assert r['status']in ('passed','partial') and r['stop_reason']in ('bounded_growth_observed','no_current_safe_bounded_joint_route','pet_half_health_or_death_stop') and 1<=r['kills_verified']<=3 and r['kills_verified']==len(r['fights']) and not r['errors']
for fight in r['fights']:
 before,after=fight['before'],fight['after'];ref=d.growth_reference(before);ref['_battle_binding']=fight['target'];ref['_battle_floor']=before['last_event_id'];d.growth_raw_proof(after,r['events'],rows);d.growth_assets(ref,after,r['events']);batch=d.settlement_batch(after,r['events'],binding=fight['target'],floor=before['last_event_id'],initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points']);assert batch['complete'] and fight['kill_verified']
 assert int(after['world']['player']['experience'])-int(before['world']['player']['experience'])==2600
 assert int(after['world']['pets']['0:0']['experience'])-int(before['world']['pets']['0:0']['experience'])==2600
before=ss['before_pet_recall'];recalled=ss['pet_recall_result'];end=ss['before_normal_close']
d.growth_recall_sequence(before,recalled,r['events'],rows);d.growth_raw_proof(end,r['events'],rows);d.original_cross(recalled['world']['pets'],end['world']['pets']);ref=d.growth_reference(recalled);ref['pets']=end['world']['pets'];ref['_event_floor']=end['last_event_id'];ref['_roster_revision']=end['world']['pet_roster_revision'];d.growth_assets(ref,end)
assert r['normal_close_verified'] and r['ended_offline'] and r['growth_save_verified'] and all(x['status']==200 for x in r['responses'])
terminal=r['terminal_state'];assert terminal['epoch']==recovery_epoch+1 and terminal['world']is None and terminal['pending']is None and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']==dict(epoch=recovery_epoch,complete=True,roles=['login','manager','zone'])
p=end['world']['player'];pet=end['world']['pets']['1:1'];entry=ss[f'entry_{initial_epoch}']['world'];delta=r['kills_verified']*2600
assert int(p['experience'])-int(entry['player']['experience'])==delta and int(pet['experience'])-int(entry['pets']['1:1']['experience'])==delta
assert pet['hp']==pet['max_hp'] and pet['stats'][11]==pet['stats'][13]
proof=dict(status='verified_slot2_growth_baseline',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),source_commit=r['source_commit'],baseline_step='before_normal_close',baseline_state_sha256=d.digest(end),full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,raw_sha256=hashlib.sha256(data).hexdigest(),kills_verified=r['kills_verified'],owner_level=p['level'],owner_xp=p['experience'],pet_level=pet['level'],pet_xp=pet['experience'],pet_stats=pet['stats'][10:14],xp_delta_owner_and_pet=delta,normal_recall=True,recovery_epoch=recovery_epoch,offline_epoch=recovery_epoch+1,stop_reason=r['stop_reason'],save_claim='Bounded current full growth/assets/208 vitals after recall and owned recovery only; general prior cross-entry vitals debt remains')
if r.get('natural_wait'):
 w=r['natural_wait'];assert w['zero_POST'] and w['reason']=='actual_full_hp_mp' and w['elapsed_seconds']<=120
 proof['natural_wait']={k:w[k]for k in ('seconds_limit','elapsed_seconds','reason','zero_POST','healing_inferred')}
for file in ('root-review.json','growth-baseline-proof.json'):(out/file).write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:proof[k]for k in ('kills_verified','owner_level','owner_xp','pet_level','pet_xp','pet_stats','offline_epoch','stop_reason')}))
