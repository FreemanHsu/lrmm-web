import sys,json,hashlib
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
r=json.loads((R/'var/t1019-actual02/report.json').read_text());ss={x['step']:x['state']for x in r['steps']};initial=ss['entry_669'];before=ss['before_attack_1'];after=ss['before_owned_cleanup'];rows=read_rows(R/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert all(x['epoch']==669 for x in rows)
out=R/'var/t1019-actual02';data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
ref=d.growth_reference(initial);ref['_battle_binding']=r['fights'][0]['target'];ref['_battle_floor']=before['last_event_id']
wire=d.growth_raw_proof(after,r['events'],rows);d.growth_assets(ref,after,r['events'])
batch=d.settlement_batch(after,r['events'],binding=r['fights'][0]['target'],floor=before['last_event_id'],initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'])
assert batch['complete'];print('batch',json.dumps(batch,ensure_ascii=False))
assert r['ended_offline'] and r['terminal_state']['epoch']==670 and r['terminal_state']['world'] is None and r['terminal_state']['pending'] is None and r['terminal_state']['transport']['zone_connections']==0 and r['terminal_state']['transport']['last_close']==dict(epoch=669,complete=True,roles=['login','manager','zone'])
assert [x['path'] for x in r['requests']].count('/api/attack')==1 and r['responses'][-1]==dict(path='/api/logout',status=200)
proof=dict(status='verified_one_current197_kill_growth_requires_recall_recovery',source_commit=r['source_commit'],report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),raw_sha256=hashlib.sha256(data).hexdigest(),raw_replay_verified=True,full_other_assets_verified=True,normal_close_verified=True,fresh_epoch=669,offline_epoch=670,settlement_batch=batch,owner_before={k:before['world']['player'][k] for k in ('level','experience','stats')},owner_after={k:after['world']['player'][k] for k in ('level','experience','stats')},pet_before={k:before['world']['pets']['0:0'][k] for k in ('level','experience','stats')},pet_after={k:after['world']['pets']['0:0'][k] for k in ('level','experience','stats')},health_stop=d.growth_health(ref,after,r['events']),normal_recall=False,recovery=False,save_claim=False)
(out/'root-review.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print('verified',proof['health_stop'])
