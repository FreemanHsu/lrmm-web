from pathlib import Path
import sys,json,hashlib
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')];import test_pet_target_live as d
out=R/'var/t1021-pet18-recall01';r=json.loads((out/'report.json').read_text());ss={x['step']:x['state']for x in r['steps']};rows=[json.loads(x)for x in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='completed_recall_requires_root_review'and r['source_hashes_stable']and r['exact_close_verified']and r['normal_close_verified']and r['ended_offline']and not r['errors']and not r.get('cleanup_error')
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/resync','/api/logout']and all(x['http_status']==200 for x in r['requests'])
assert r['hard_refresh_zero_POST']and ss['fresh_active']['epoch']==ss['hard_refreshed']['epoch']==701 and d.writes(ss['fresh_active'])==d.writes(ss['hard_refreshed'])=={'zone:send:100':1,'zone:send:105':1}
b=ss['before_recall'];a=ss['recall_result'];req=next(x['body']for x in r['requests']if x['path']=='/api/pets/recall');life=d.preparation_lifecycle(b,[x for x in rows if x['received_ms']<=b['bridge_ms']]);proof=d.positive_lifecycle(b,a,req,req['request_id'],life,[x for x in rows if b['bridge_ms']<x['received_ms']<=a['bridge_ms']],summon=False)
assert proof['receipt']['status']=='confirmed'and proof['receipt']['pocket_slot']==5
fresh=ss['fresh_active'];end=ss['final_assets'];expected=d.full_assets(fresh['world']);pet=expected['pets'].pop('0:0');pet.update(storage=1,slot=5);expected['pets']['1:5']=pet
assert expected==d.full_assets(a['world'])==d.full_assets(end['world']) and end['epoch']==702
for state in (a,end):
 key='1:5';assert state['world']['pets'][key]['stats'][10:14]==[610,65,610,65]and state['world']['inventory']['pocket']['2']['count']==7 and state['world']['player']['gold']==8004676
for key,p in a['world']['pets'].items():assert d.origin_bytes(p)==d.origin_bytes(end['world']['pets'][key])
assert d.writes(end)=={'zone:send:100':1,'zone:send:105':1}and not any(bytes.fromhex(x['data'])[0]==0x99 for x in rows)
t=r['terminal_state'];assert t['phase']=='offline'and t['epoch']==703 and t['world']is None and t['pending']is None and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=702,complete=True,roles=['login','manager','zone'])
review=dict(status='verified_current278_recall_refresh_and_recovery',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest(),source_commit=r['source_commit'],full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,hard_refresh_zero_POST=True,recall_epoch=701,recovery_epoch=702,offline_epoch=703,owner_level=20,owner_xp='67300',gold=8004676,revive_scroll=7,pet_vitals=[610,65,610,65],current_full_assets_after_recall_and_recovery_equal=True,global_prior_vital_debt_resolved=False,limits='Specific current278 recall/recovery full assets incl vitals verified; no additional18/revival/summon, no SQL or general save claim')
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n')
base=dict(status='verified_slot2_pet18_baseline',report_sha256=review['report_sha256'],source_commit=r['source_commit'],baseline_step='final_assets',baseline_state_sha256=d.positive_digest(end),full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True)
(R/'var/t1021-pet18-baseline02.json').write_text(json.dumps(base,indent=2)+'\n');print('Verified701 one recall/refresh0POST,702 all6raw67/fullassets/61065exact,offline703; baseline for next independent sample ready')
