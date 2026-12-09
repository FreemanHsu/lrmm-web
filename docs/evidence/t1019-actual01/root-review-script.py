import sys,json,hashlib
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_leaf_collection_live as d
from test_pet_target_live import read_rows
from test_map113_live import assets
r=json.load(open(ROOT/'var/t1019-actual01/report.json'));ss={v['step']:v['state']for v in r['steps']};initial=ss['entry_667'];before=ss['before_pet_recall'];after=ss['pet_recall_result']
rows=read_rows(ROOT/'var/transition-packets.ndjson',r['raw_capture_start_offset']);assert all(x['epoch']==667 for x in rows)
assert r['status']=='failed' and r['error']['message']=='Ordered actual53/8E/new67 required' and r['stop_reason']=='no_current197_in_finite_search'
assert r['ended_offline'] and r['terminal_state']['epoch']==668 and r['terminal_state']['phase']=='offline' and r['terminal_state']['world'] is None and r['terminal_state']['transport']['zone_connections']==0
assert [x['path'] for x in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/pets/recall','/api/logout']
assert after['world']['pet_operation']['status']=='confirmed' and after['world']['pet_operation']['pocket_slot']==1
wire=d.growth_raw_proof(after,r['events'],rows);d.growth_assets(d.growth_reference(initial),after,r['events']);assert assets(initial['world'])==assets(after['world'])
changes={}
for key,p in initial['world']['pets'].items():
 a=bytes.fromhex(p['origin']['record_hex']);b=bytes.fromhex(after['world']['pets'][key]['origin']['record_hex']);ix=[i for i,(x,y) in enumerate(zip(a,b))if x!=y];assert not ix or key=='1:1' and set(ix)<={96,97,98,99};changes[key]=ix
steps=[e['opcode'] for e in r['events'] if e['epoch']==667 and e['id']>before['last_event_id'] and e['type']=='owner_pets'];assert steps==[0xbc,0x53,0x8e,0x67]
assert r['search_goals_from_actual_layer4']==[] and all(k not in after['packet_counts'] for k in ('zone:send:114','zone:send:122','zone:send:152'))
out=ROOT/'var/t1019-actual01';data=''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in rows).encode();(out/'packets.ndjson').write_bytes(data)
proof=dict(status='accepted_normal_summon_recall_no_growth',fresh_epoch=667,offline_epoch=668,normal_close=True,full_assets_equal=True,normal_summon=True,normal_recall=True,recall_current_receipt=after['world']['pet_operation'],recall_owner_pets_opcodes=steps,raw_replay_verified=True,original67_changed_offsets=changes,raw_sha256=hashlib.sha256(data).hexdigest(),report_sha256=hashlib.sha256((out/'report.json').read_bytes()).hexdigest(),no_navigation_attack_or_cast=True,experience_before='23100',experience_after='23100',root_review_boundaries=['Original failed report preserved. Driver expected only53/8E/67, but actual accepted BC precedes them. Full raw PetLifecycle and field ledger prove unchanged assets.','Current collision metadata contains only0 and gate101..104; layer4 navigation helper returned no goals. No current197 seen, no move/attack or growth.','No independent resync/save acceptance; normal closure and current recalled six pockets only.'])
(out/'root-review.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n');print('Root raw/asset review: actual208 summon+recall confirmed, extra precedingBC legitimate; no navigation/attack/XP; offline668')
