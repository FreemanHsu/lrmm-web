import sys,json,hashlib
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
r=json.loads((R/'var/t1019-actual04/report.json').read_text());ss={x['step']:x['state']for x in r['steps']};rows=read_rows(R/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert {x['epoch']for x in rows}=={673,674}
out=R/'var/t1019-actual04';data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
entry=ss['entry_673'];wait=ss['after_natural_wait'];before=ss['before_pet_recall'];recalled=ss['pet_recall_result'];end=ss['before_normal_close']
for s in (entry,wait,recalled,end):d.growth_raw_proof(s,r['events'],rows)
d.growth_assets(d.growth_reference(entry),wait,r['events']);d.growth_recall_sequence(before,recalled,r['events'],rows)
d.original_cross(recalled['world']['pets'],end['world']['pets']);expected=d.growth_reference(recalled);expected['pets']=end['world']['pets'];expected['_event_floor']=end['last_event_id'];expected['_roster_revision']=end['world']['pet_roster_revision'];d.growth_assets(expected,end)
assert r['status']=='passed' and r['recall_only_completed'] and r['normal_close_verified'] and r['ended_offline'] and not r['initial_current_vital_differences']
assert r['natural_wait']['zero_POST'] and r['natural_wait']['reason']=='actual_full_hp_mp' and 0<r['natural_wait']['elapsed_seconds']<=120
assert wait['world']['pets']['0:0']['stats'][10:14]==[143,52,143,52] and end['world']['pets']['1:1']['stats'][10:14]==[143,52,143,52]
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/resync','/api/logout']
assert all(x['status']==200 for x in r['responses']);t=r['terminal_state'];assert t['epoch']==675 and t['world'] is None and t['pending'] is None and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=674,complete=True,roles=['login','manager','zone'])
assert end['world']['player']['experience']=='25700' and end['world']['pets']['1:1']['experience']=='31869'
proof=dict(status='verified_slot2_growth_baseline',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),source_commit=r['source_commit'],baseline_step='before_normal_close',baseline_state_sha256=d.digest(end),full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,recall_confirmed=True,owned_recovery_verified=True,natural_wait=dict(elapsed=r['natural_wait']['elapsed_seconds'],zero_POST=True,actual_final_stats=[143,52,143,52]),raw_sha256=hashlib.sha256(data).hexdigest(),owner_level=16,owner_xp='25700',pet_level=17,pet_xp='31869',pet_stats=[143,52,143,52],owner_cell=end['world']['player']['cell'],fresh_epoch=673,recovery_epoch=674,offline_epoch=675,save_claim='Only these actual full assets/current208 HPMP at this recall and owned recovery; prior cross-entry vitals debt remains unresolved')
(out/'root-review.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');(out/'growth-baseline-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print('Root raw/full assets/natural BD/recall/recovery verified; new growth baseline Lv16/XP25700,208Lv17 full143/52; offline675')
