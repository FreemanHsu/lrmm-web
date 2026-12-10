"""T1235 one actual read-only disk audit; preserves original failed and helper."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,sys,collections,struct,math,tarfile,importlib.util
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
archive=ROOT/'docs/evidence/t1227-synergy-actual01/execution-sources.tar.gz'
with tarfile.open(archive) as tar:
 archived={m.name:tar.extractfile(m).read()for m in tar.getmembers()if m.isfile()}
helper=OUT/'original-helper.py';helper.write_bytes(archived['tests/browser/synergy_upgrade_assets.py'])
spec=importlib.util.spec_from_file_location('t1235_original_assets',helper);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
from test_equipment_enchant_live import refined_entry_proof
from tree_handoff_flow import asset_observation as protected_assets,assets
from test_pet_target_live import snapshot_rx_prefix
from entry import map_entry
from gameplay import inventory_entry,inventory_delta
def equal(x,y):
 if type(x)is not type(y):return False
 if type(x)is dict:return x.keys()==y.keys() and all(equal(x[k],y[k])for k in x)
 if type(x)is list:return len(x)==len(y)and all(equal(a,b)for a,b in zip(x,y))
 return x==y
from test_pet_heal_live import writes
sha=lambda b:hashlib.sha256(b).hexdigest()
path=ROOT/'var/t1227-actual01/report.json';rawpath=path.with_name('packets.ndjson')
raw_report=path.read_bytes();raw_bytes=rawpath.read_bytes();r=json.loads(raw_report);rows=[json.loads(x)for x in raw_bytes.splitlines()if x]
result=dict(original_status=r['status'],original_failure=r['failure'],report_sha256=sha(raw_report),raw_sha256=sha(raw_bytes),checks={})
def check(name,value):
 assert value,name
 result['checks'][name]=True
check('original_failed_preserved',r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Unexpected economic/stat/effect packet in recovery entry'))
check('raw_hash',r['raw_sha256']==sha(raw_bytes))
source={p:sha(b)for p,b in archived.items()}
check('all578_archived_execution_sources_match',len(source)==578 and source==r['source_sha256'])
archive_sha=sha(archive.read_bytes())
current={p:sha((ROOT/p).read_bytes())for p in source}
drift=[p for p in source if source[p]!=current[p]]
check('only_later_helper_test_changed',set(drift)<=set(('tests/browser/synergy_upgrade_assets.py','tests/unit/test_synergy_upgrade_assets.py')))
result['post_actual_disk_drift']=dict(files=drift,original_helper_loaded_from_archive=True,archive_sha256=archive_sha)
result['source_sha256']=source
states={};labels=collections.Counter()
for row in r['steps']:
 labels[row['step']]+=1
 if row['step'] in states and row['step']=='synergy_before_resync':check('duplicate_before_resync_full_object_equal',equal(states[row['step']],row['state']))
 states[row['step']]=row['state']
base=states['synergy_fresh'];last=states['synergy_before_resync'];recovered=states['synergy_recovered'];failed=states['root_failed_current'];receipts=r['synergy_upgrade_receipts']
check('three_ordered_receipts',[x['kind']for x in receipts]==['unequip','synergy_upgrade','equip'])
expected_paths=['/api/login','/api/characters/select','/api/equipment/unequip','/api/inventory/synergy-upgrade','/api/equipment/equip','/api/resync','/api/logout']
check('seven_unique_http200_order',[x['path']for x in r['requests']]==expected_paths and all(x['http_status']==200 for x in r['requests']))
proofs=[]
for index,rec in enumerate(receipts):
 proof=(a.synergy_upgrade_proof(rec['before'],rec['after'],rec['body'],rows)if index==1 else a.synergy_equipment_proof(rec['before'],rec['after'],rec['body'],rows,rec['kind']))
 check('full_body_uuid_receipt_'+rec['kind'],equal(rec['body'],r['requests'][index+2]['body']) and equal(proof['receipt'],rec['receipt']))
 proofs.append(proof)
result['transaction_proofs']=proofs
selected=[x for x in r['steps']if x['state']['epoch']==813 and x['state']['bridge_ms']>=base['bridge_ms']]+r['root_write_preimages']
verified=[]
for row in selected:
 s=row['state'];completed=[x for x in receipts if x['after']['bridge_ms']<=s['bridge_ms']]
 a.synergy_asset_observation(base,base,s,completed,rows);verified.append(dict(label=row.get('step',row.get('stage')),bridge_ms=s['bridge_ms']))
result['complete_business_snapshot_checks']=verified
check('all_business_snapshots_and_root_preimages',len(verified)==27)
check('selected_actual_success',receipts[1]['receipt']['observed']['result']==dict(result=0,target_slot=21) and receipts[1]['receipt']['material']['count']==94 and receipts[1]['receipt']['expected_after']['material']['count']==93 and receipts[2]['receipt']['item']['synergy_level']==25)
try:a.synergy_asset_observation(base,last,recovered,receipts,rows)
except AssertionError as e:check('original_failure_reproduced',str(e)==r['failure']['message'])
else:raise AssertionError('Original helper unexpectedly passed')
# Save only bounded public/metadata event kinds, never authentication payloads.
with (ROOT/'var/standalone-events.ndjson').open('rb')as f:
 f.seek(r['authentication_journal_offset']);journal=f.read(16*1024*1024+1)
check('bounded_original_journal',len(journal)<=16*1024*1024)
allowed={'phase','protocol','login_status','equipment_operation','inventory_operation','inventory_delta','equipment_delta','player_stats','vitals','speed'}
events=[];prefix=bytearray()
for line in journal.splitlines(keepends=True):
 x=json.loads(line)
 if x.get('id',0)>r['terminal_state']['last_event_id']:break
 prefix.extend(line)
 if x.get('epoch')in(813,814,815,816) and x['type']in allowed:events.append(x)
(OUT/'public-events.json').write_text(json.dumps(events,indent=2,ensure_ascii=False)+'\n')
result['journal_window']=dict(path='var/standalone-events.ndjson',offset=r['authentication_journal_offset'],bytes=len(prefix),sha256=sha(prefix),last_event_id=r['terminal_state']['last_event_id'])
for i,rec in enumerate(receipts):
 ev=[x for x in events if x['type']in('equipment_operation','inventory_operation')and x['epoch']==813 and x['operation']['request_id']==rec['body']['request_id']]
 check('sse_current_full_receipt_'+rec['kind'],ev[0]['operation']['status']=='pending' and equal(ev[-1]['operation'],rec['receipt']) and rec['before']['last_event_id']<ev[0]['id']<ev[-1]['id']<=rec['after']['last_event_id'])
 result.setdefault('sse_ids',{})[rec['kind']]=[x['id']for x in ev]
# Check each original85 against actual SSE before-image and projection.
pocket=deepcopy(base['world']['inventory']['pocket'])
for row in rows:
 if row['epoch']!=813 or bytes.fromhex(row['data'])[0]!=0x85:continue
 slot,item=inventory_delta(bytes.fromhex(row['data']));before=pocket.get(str(slot))
 ev=[x for x in events if x['type']=='inventory_delta' and x['epoch']==813 and x['slot']==slot and row['received_ms']<=x['bridge_ms']<row['received_ms']+5 and equal(x['item'],item)]
 check('85_before_'+str(row['received_ms']),len(ev)==1 and equal(ev[0]['before'],before))
 if item is None:pocket.pop(str(slot),None)
 else:pocket[str(slot)]=item
# Reconstruct every old-entry tail BD BEFORE comparing next66; no snapshot forgery.
oldrole=deepcopy(last['world']['player']);timeline=[]
old_phase=next(x for x in events if x['type']=='phase'and x['epoch']==813 and x['phase']=='reconnecting')['bridge_ms']
for row in rows:
 if row['epoch']==813 and row['received_ms']>last['bridge_ms']:
  b=bytes.fromhex(row['data']);check('old_tail_before_closing',row['received_ms']<old_phase and b[:3]==b'\xbd\x03\x0a')
  before=oldrole['hp'];a._bd(oldrole,b);timeline.append(dict(epoch=813,raw=row,before_hp=before,after_hp=oldrole['hp'],classification='late_old_entry_natural_BD'))
entry_rows=snapshot_rx_prefix(recovered,rows);one66=[x for x in entry_rows if x['data'].startswith('66')]
check('one_recovery66',len(one66)==1)
entry=map_entry(bytes.fromhex(one66[0]['data']),one66[0]['received_ms']);entryrole=entry['player']
check('raw66_no_vital_or_other_owner_rollback',all(equal(entryrole[k],oldrole[k])for k in entryrole))
refined_entry_proof(rows,recovered);check('full_recovery_entry_original_sections',True)
role=deepcopy(entryrole);role.update(hp=role['stats'][10],max_hp=role['stats'][12])
for row in entry_rows:
 b=bytes.fromhex(row['data'])
 if b[0]==0xbd:
  check('BD_after66',row['received_ms']>one66[0]['received_ms']);before=role['hp'];a._bd(role,b)
  timeline.append(dict(epoch=815,raw=row,before_hp=before,after_hp=role['hp'],classification='post66_natural_BD'))
 else:check('allowed_recovery_prefix_'+str(row['received_ms'])+'_'+row['data'][:2],b[0]in a.VISIBILITY|{0x66,0x67,0x68,0x43,0x44,0x4a,0x46})
check('exact_full_recovered_player',equal(role,recovered['world']['player']))
check('failed_current_fullworld_matches_recovered',equal(failed['world'],recovered['world']))
check('real_recovery_history',recovered['world']['inventory_operation']is None and equal(recovered['world']['inventory_previous'],last['world']['inventory_previous']) and equal(recovered['equipment_operation'],dict(receipts[-1]['receipt'],prior_session=True)))
check('new_entry_only64_69',writes(recovered)=={'zone:send:100':1,'zone:send:105':1})
# Fully evidenced owner values now allow comparison-only normalization; do not alter report/model.
norms=[]
for s in (base,last,recovered):
 n=a._normalize(s,receipts)
 for key in a.PLAYER_FIELDS:n['world']['player'][key]=deepcopy(base['world']['player'][key])
 norms.append(n)
result['full_recovery_asset_audit']=protected_assets(*norms)
check('full_recovery_protected_assets',True)
check('effects_position_budget_identity',equal(last['world']['skill_effects']|{'epoch':815},recovered['world']['skill_effects']) and all(equal(last['world']['player'][k],recovered['world']['player'][k])for k in ('entity_id','name','type','cell','budget','effects')) and equal(last['latest'][0]['cell'],recovered['latest'][0]['cell']) and equal(last['latest'][0]['target'],recovered['latest'][0]['target']))
for key,pet in base['world']['pets'].items():
 transient={'origin','record_hex','raw_hash','generation','projection_revision','provenance'}
 check('full_pet_decoded_'+key,equal({k:v for k,v in pet.items()if k not in transient},{k:v for k,v in recovered['world']['pets'][key].items()if k not in transient}))
result['timer_deltas']=[]
for group,items in base['world']['inventory'].items():
 for slot,item in items.items():
  if (group,item['item'])not in a.EXISTING_TIMERS:continue
  new=recovered['world']['inventory'][group][slot];delta=item['duration']-new['duration'];maximum=math.ceil((recovered['bridge_ms']-base['bridge_ms'])/1000)+1
  check('timer_'+group+slot,0<=delta<=maximum and new['duration']>0)
  result['timer_deltas'].append(dict(group=group,slot=slot,item=item['item'],before=item['duration'],after=new['duration'],decrease=delta,observed_maximum_seconds=maximum,duration_type=2 if group=='pocket'else 1))
# Last actual BD occurs AFTER last online snapshot; preserve it as raw+SSE tail,
# never manufacture a final online snapshot or before_close label.
tail=[x for x in rows if x['epoch']==815 and x['received_ms']>failed['bridge_ms']]
check('unique_post_snapshot_tail_BD',len(tail)==1 and tail[0]['data']=='bd030af193')
finalrole=deepcopy(failed['world']['player']);a._bd(finalrole,bytes.fromhex(tail[0]['data']))
ev=[x for x in events if x['type']=='vitals' and x['epoch']==815 and x.get('actor_kind')==3 and x.get('index')==10 and x.get('value')==finalrole['hp']]
offline=[x for x in events if x['type']=='phase' and x['epoch']==816 and x.get('phase')=='offline']
check('tail_applied_before_normal_close',len(ev)==len(offline)==1 and tail[0]['received_ms']<=ev[0]['bridge_ms']<offline[0]['bridge_ms']<=r['terminal_state']['bridge_ms'])
check('no_tail_economic_send',not any(x['type']=='protocol'and x['role']=='zone'and x['direction']=='send'and x['bridge_ms']>last['bridge_ms'] and x['opcode']not in(100,105,None)for x in events))
timeline.append(dict(epoch=815,raw=tail[0],before_hp=failed['world']['player']['hp'],after_hp=finalrole['hp'],sse_id=ev[0]['id'],offline_event_id=offline[0]['id'],classification='post_snapshot_natural_BD_before_normal_close',final_online_snapshot_exists=False))
result['recovery_vital_timeline']=timeline
result['stats_by_boundary']={name:dict(epoch=states[name]['epoch'],stats=states[name]['world']['player']['stats'],hp=states[name]['world']['player']['hp'],max_hp=states[name]['world']['player']['max_hp'])for name in ('synergy_fresh','synergy_unequip_confirmed','synergy_synergy_confirmed','synergy_equip_confirmed','synergy_before_resync','synergy_recovered','root_failed_current')}
result['raw66_player']=entryrole
terminal=r['terminal_state'];check('normal_close816',r['normal_close_verified']is True and r['ended_offline']is True and terminal['epoch']==816 and terminal['world']is None and terminal['ready']is False and terminal['connected']is False and terminal['transport']==dict(last_close=dict(epoch=815,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))
check('authentication_814_rejected815_accepted',[(x['epoch'],x['result'])for x in events if x['type']=='login_status'and x['epoch']in(814,815)]==[(814,0),(815,1)])
check('artifacts_not_modified',sha(path.read_bytes())==result['report_sha256'] and sha(rawpath.read_bytes())==result['raw_sha256'] and archive_sha==sha(archive.read_bytes()) and all(sha((ROOT/p).read_bytes())==source[p]for p in source if p not in drift))
result['conclusion']='Actual三笔completed; failed remains failed; recovery guard omitted evidenced old-tail/66/new-tail natural BD lifecycle; no unexplained protected loss found in captured boundary; no SQL/vital debt claim'
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='finite_audit_passed',checks=len(result['checks']),sources=len(source),timer_deltas=result['timer_deltas'],timeline=timeline),ensure_ascii=False,indent=2))
