from pathlib import Path
import sys,json,hashlib
from copy import deepcopy
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')];import test_pet_target_live as d
from gameplay import inventory_delta
out=R/'var/t1021-pet18-actual01';r=json.loads((out/'report.json').read_text());ss={x['step']:x['state']for x in r['steps']};rows=[json.loads(x)for x in (out/'packets.ndjson').read_text().splitlines()]
assert r['status']=='failed'and r['actual_outcome']=='failed'and not r['errors']and r['normal_close_verified']and r['ended_offline']
assert all(hashlib.sha256((R/p).read_bytes()).hexdigest()==h for p,h in r['source_sha256'].items())
before=ss['before_revival'];after=ss['revival_result'];body=next(x['body']for x in r['requests']if x['path']==d.REVIVE_PATH)
assert before['world']['inventory']['pocket']['2']['count']==8 and after['world']['inventory']['pocket']['2']['count']==7
assert after['world']['pets']['1:5']==d.revived_projection(before['world']['pets']['1:5'])
expected=deepcopy(before['world']);expected['pets']['1:5']=deepcopy(after['world']['pets']['1:5']);expected['inventory']['pocket']['2']=d.consumed_scroll(body)
assert d.full_assets(expected)==d.full_assets(after['world'])
revival=[x for x in rows if x['epoch']==698 and x['received_ms']>=before['bridge_ms']and bytes.fromhex(x['data'])[0]in(0xa4,0x85)];assert len(revival)==2 and revival[0]['data']=='a405'and inventory_delta(bytes.fromhex(revival[1]['data']))==(2,d.consumed_scroll(body))
fresh=ss['revival_recovered'];raw67=[x for x in rows if x['epoch']==699 and bytes.fromhex(x['data'])==b'\x67'+d.origin_bytes(fresh['world']['pets']['1:5'])];assert len(raw67)==1 and fresh['world']['pets']['1:5']['variant']==0
b=ss['before_summon'];a=ss['summon_result'];req=next(x['body']for x in r['requests']if x['path']=='/api/pets/summon');life=d.preparation_lifecycle(b,[x for x in rows if x['received_ms']<=b['bridge_ms']]);summon=d.positive_lifecycle(b,a,req,req['request_id'],life,[x for x in rows if x['received_ms']>b['bridge_ms']and x['received_ms']<=a['bridge_ms']],summon=True);assert summon['receipt']['status']=='confirmed'
b=ss['before_cast'];a=ss['cast_result'];req=next(x['body']for x in r['requests']if x['path']==d.POSITIVE_PATH);op=r['cast_receipt'];proof=d.positive_proof(b,req,req['request_id'],rows,op);assert d.positive_verify(op,req,req['request_id'],proof)=='failed'and op['raw_result']==0 and not op['mp_observed']and not op['effect_observed'];d.send_delta(b,a,0x98)
assert d.full_assets(b['world'])==d.full_assets(a['world'])==d.full_assets(ss['failed_current']['world'])
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select',d.REVIVE_PATH,'/api/resync','/api/pets/summon',d.POSITIVE_PATH,'/api/logout']and all(x['http_status']==200 for x in r['requests'])
t=r['terminal_state'];assert t['phase']=='offline'and t['epoch']==700 and t['world']is None and t['pending']is None and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=699,complete=True,roles=['login','manager','zone'])
review=dict(status='verified_first_real_pet18_result0_after_revive_and_summon',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),raw_sha256=hashlib.sha256((out/'packets.ndjson').read_bytes()).hexdigest(),source_commit=r['source_commit'],source_unchanged=True,revival=dict(epoch=698,item=8115,slot=2,before=8,after=7,pet=278,pocket=5,new67_epoch=699),summon=dict(epoch=699,resource=278,level=35,owner_level=20,active_slot=0,actual_success=True),cast=dict(epoch=699,skill=18,level=3,raw_result=0,outcome='failed',pet_mp_before=65,pet_mp_after=65,owner_effect5=False,unique_send98=True,raw_alarm=proof['evidence']['alarms']),full_other_assets_verified=True,normal_close_verified=True,offline_epoch=700,active_pet_remains=True,hard_refresh='Unaccepted: Error during page evaluation after reload; latest failed_current obtained same complete state, no extra POST. Exact browser exception text unavailable.',next='Only fresh full assets/active278 recall and recovery; never repeat revival or unknown actions',save_claim=False)
(out/'root-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n');print('Verified actual8115 8→7, new69967 alive278, real8F/BC atowner20, unique18/99result0, MP65same, fullassets same, normaloffline700; no recall/save accepted')
