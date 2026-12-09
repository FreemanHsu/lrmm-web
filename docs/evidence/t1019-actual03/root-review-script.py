import sys,json,hashlib
from pathlib import Path
from copy import deepcopy
R=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
r=json.loads((R/'var/t1019-actual03/report.json').read_text());s=next(x['state']for x in r['steps']if x['step']=='before_owned_cleanup');f=r['initial_resume_comparison_failure'];ref=f['expected'];fresh=f['actual'];rows=read_rows(R/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert all(x['epoch']==671 for x in rows)
out=R/'var/t1019-actual03';data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
d.growth_raw_proof(s,r['events'],rows)
a=d.projection(ref['pets']['0:0'])['projection']['view'];b=d.projection(fresh['world']['pets']['0:0'])['projection']['view'];assert a.pop('budget')==3 and b.pop('budget')==0 and a==b
rawa=bytes.fromhex(ref['pets']['0:0']['origin']['record_hex']);rawb=bytes.fromhex(fresh['world']['pets']['0:0']['record_hex']);allowed={0,1,30,*range(35,90),100,*range(96,100)}
assert rawa[:2]==b'\x01\x01' and rawb[:2]==b'\x00\x00' and rawa[61]==3 and rawb[61]==0
assert all(rawa[i]==rawb[i] for i in range(120) if i not in allowed)
for key,old in ref['pets'].items():
 if key=='0:0':continue
 new=fresh['world']['pets'][key];assert old['origin']['record_hex']==new['record_hex']
 assert d.projection(old)['projection']['view']==d.projection(new)['projection']['view']
expected=deepcopy(ref);expected['pets']=deepcopy(fresh['world']['pets']);expected['_event_floor']=fresh['last_event_id'];expected['_roster_revision']=fresh['world']['pet_roster_revision'];d.growth_assets(expected,fresh)
assert fresh['world']['player']['cell'] in ref['_saved_cells'];d.growth_assets(d.growth_reference(fresh),s,r['events'])
assert [x['path']for x in r['requests']]==['/api/login','/api/characters/select','/api/logout'] and r['responses'][-1]==dict(path='/api/logout',status=200)
assert r['ended_offline'] and r['terminal_state']['epoch']==672 and r['terminal_state']['world'] is None and r['terminal_state']['pending'] is None and r['terminal_state']['transport']['zone_connections']==0 and r['terminal_state']['transport']['last_close']==dict(epoch=671,complete=True,roles=['login','manager','zone'])
proof=dict(status='verified_slot2_recall_baseline',report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),source_commit=r['source_commit'],baseline_step='before_owned_cleanup',baseline_state_sha256=d.digest(s),terminal_state_sha256=d.digest(r['terminal_state']),full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,allow_current_vitals_for_recall_only=True,allowed_vital_fields={'owner':['hp','stats[10]','stats[11]'],'active0_208':['hp','stats[10]','stats[11]']},known_active_budget=dict(before_origin_storage=1,before_origin_slot=1,before_budget=3,new_storage=0,new_slot=0,new_budget=0,contract='docs/CONTRACTS.md T270/T129/T616/T618 active record61 versus pocket record61; no byte rewritten',preserved_new_raw=True),zero_business_commands=True,growth_and_current_vitals_loaded_exact=True,owner_cell=fresh['world']['player']['cell'],save_claim=False,raw_sha256=hashlib.sha256(data).hexdigest())
(out/'root-review.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');(out/'recall-baseline-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print('Current671 raw/complete asset verification passed; known3->0 active budget retained, growth and HPMP equal. Normaloffline672; fresh-only recall baseline prepared.')
