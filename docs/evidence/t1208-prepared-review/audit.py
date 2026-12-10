"""Independent offline T1208 original-receipt/entry/asset verification; no live calls."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof,refined_enchant_proof,refined_interval,writes
from refined_attack_assets import asset_observation
from equipment_enchant import EquipmentEnchant,enchant_result,enchant_request
from gameplay import inventory_delta
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
p=ROOT/'var/t1201-prepared01';r=read(p/'report.json');a=read(p/'root-audit.json');runtime=read(ROOT/'var/t1201-prepared01-runtime.json');active=read(ROOT/'var/t1201-prepared01-lease-active.json');lease=read(ROOT/'var/t1201-prepared01-lease.json');offline=read(ROOT/'var/t1201-prepared01-offline-after.json')
inputs=[p/'report.json',p/'packets.ndjson',p/'root-audit.json',ROOT/'var/t1201-prepared01-runtime.json',ROOT/'var/t1201-prepared01-lease-active.json',ROOT/'var/t1201-prepared01-lease.json',ROOT/'var/t1201-prepared01-offline-after.json',ROOT/'var/t1201_cross_entry.py']
pins={str(x.relative_to(ROOT)):sha(x) for x in inputs}
assert r['status']=='observed_refined_prepared_requires_root_review' and r['mode']=='prepared' and r['refined_profile_id']=='refined-evasion-stone-877-v1'
assert r['actual_game_server'] is True and r['synthetic_events'] is False and r['errors']==[]
assert a['status']=='root_prepared_enchant_verified' and a['report_sha256']==lease['report_sha256']==sha(p/'report.json')
assert a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==sha(p/'packets.ndjson')
assert r['source_hashes_stable'] is True and len(r['source_sha256'])==585
assert all(sha(ROOT/n)==v for n,v in r['source_sha256'].items())
assert runtime['driver_source_sha256']==r['source_sha256']
assert r['source_commit']==active['source_commit']==runtime['execution_source_commit'] and r['source_commit'].startswith('28ecff0c')
assert runtime['source_commit'].startswith('eb73db8c')
assert r['root_runtime_sha256']==active['runtime_sha256']==sha(ROOT/'var/t1201-prepared01-runtime.json')
assert r['root_lease_sha256']==sha(ROOT/'var/t1201-prepared01-lease-active.json')
assert r['root_script_sha256']==active['wrapper_sha256']==sha(ROOT/'var/t1201_root_runner01.py')
assert runtime['deployment_sha256']==sha(ROOT/'var/t1199-deployment01.json')
rows=[json.loads(x) for x in (p/'packets.ndjson').read_text().splitlines()];assert len(rows)==57
assert set(x['epoch'] for x in rows)=={809,810} and all(x['received_ms']<=y['received_ms'] for x,y in zip(rows,rows[1:]))
def one(name):
 ss=[q['state'] for q in r['steps'] if q['step']==name];assert len(ss)==1;return ss[0]
initial,last,recovered=one('refined_fresh'),one('refined_before_close'),one('refined_recovered')
entry=refined_entry_proof(rows,initial);recovery=refined_entry_proof(rows,recovered)
assert entry==r['refined_fresh_raw']==r['root_fresh_raw']==a['entry'] and recovery==r['refined_recovery_raw']==a['recovery']
paths=['/api/login','/api/characters/select','/api/inventory/enchant','/api/resync','/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert len(r['refined_attack_receipts'])==1;record=r['refined_attack_receipts'][0];assert record['kind']=='enchant'
before,after,op=record['before'],record['after'],record['receipt'];body=r['requests'][2]['body']
assert body==dict(epoch=809,request_id=op['request_id'],material_slot=21,expected_material=before['world']['inventory']['pocket']['21'],target_slot=20,expected_target=before['world']['inventory']['pocket']['20'])
assert enchant_request(body['target_slot'],body['material_slot'])==bytes.fromhex('c3001415')
interval=refined_interval(rows,before,after);economic=[q for q in interval if bytes.fromhex(q['data'])[0] in (0x85,0xc4,0xbe)]
assert [q['data'] for q in economic]==['851500','c4010014','851401c90001000401000000000000']
model=EquipmentEnchant(op['request_id'],21,body['expected_material'],20,body['expected_target']);pocket=deepcopy(before['world']['inventory']['pocket']);trajectory=[]
for i,raw in enumerate(economic):
 b=bytes.fromhex(raw['data'])
 if b[0]==0x85:
  slot,row=inventory_delta(b)
  if row is None:pocket.pop(str(slot))
  else:pocket[str(slot)]=row
  model.observe(pocket,slot=slot)
 else:model.observe_result(pocket,enchant_result(b))
 trajectory.append(model.public());assert model.public()['status']==('confirmed' if i==2 else 'pending')
assert model.public()==op==after['world']['inventory_operation'] and pocket==after['world']['inventory']['pocket']
proof=refined_enchant_proof(before,after,body,rows,profile_id=r['refined_profile_id'])
assert proof==r['refined_enchant_proof']==r['root_transaction_raw'][0]['proof']==a['enchant_proof']
assert '21' not in pocket and pocket['20']==dict(slot=20,item=201,count=1,option=4,option_level=1,duration=0,synergy=0,synergy_level=0)
for slot in ('1','15','19'):assert initial['world']['inventory']['pocket'][slot]==last['world']['inventory']['pocket'][slot]
assert '21' not in last['world']['inventory']['pocket'] and last['world']['inventory']['pocket']['20']==pocket['20']
# Recovery refreshes the nine known timers; complete remaining inventory is
# checked below by the actual bounded asset helper, never erased or ignored.
base_writes={'zone:send:100':1,'zone:send:105':1};cast_writes=base_writes|{'zone:send:195':1}
assert writes(initial)==writes(one('refined_cancelled'))==base_writes
reload=one('refined_reloaded');pre=[q['state'] for q in r['steps'] if q['step']=='refined_before_resync'];assert len(pre)==2 and pre[0]==pre[1]
assert writes(after)==writes(reload)==writes(pre[0])==cast_writes
assert reload['world']['inventory_operation']==pre[0]['world']['inventory_operation']==op
assert writes(recovered)==writes(last)==base_writes and recovered['world']['inventory_operation'] is None
assert recovered['world']['inventory_previous']==pre[0]['world']['inventory_previous']
assert recovered['epoch']==last['epoch']==810 and initial['epoch']==809 and recovered['entry_generation']>initial['entry_generation']
observations=[]
for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']:
 s=q['state']
 if not s.get('world') or not s['ready']:continue
 completed=[record] if s['bridge_ms']>=after['bridge_ms'] else []
 result=asset_observation(initial,initial,s,completed,mode='prepared',profile_id=r['refined_profile_id'])
 assert s['world']['player']['budget']==5 and s['world']['player']['effects']==[] and s['world']['skill_effects']['effects']==[]
 assert s['world']['player']['gold']==4164079835
 observations.append(dict(label=q.get('step',q.get('stage','driver')),proof=result))
full=asset_observation(initial,initial,last,[record],mode='prepared',profile_id=r['refined_profile_id']);assert full==a['prepared_assets']
assert not any(bytes.fromhex(q['data'])[0] in (0x75,0xb0,0xbc,0x45,0xbe,0x9c) for q in rows)
assert not [q for q in rows if q['received_ms']>last['bridge_ms']]
# Recheck actual acquisition pins and pure mapping, without wrapper/attest.
acq=ROOT/'var/t1201-acquire01';ar,aa=read(acq/'report.json'),read(acq/'root-audit.json');ref=runtime['acquisition_reference']
assert ref['report_sha256']==sha(acq/'report.json')==aa['report_sha256'] and ref['audit_sha256']==sha(acq/'root-audit.json')
assert aa['raw_sha256']==ar['raw_sha256']==sha(acq/'packets.ndjson')
spec=importlib.util.spec_from_file_location('cross',ROOT/'var/t1201_cross_entry.py');cross=importlib.util.module_from_spec(spec);spec.loader.exec_module(cross)
saved=r['acquisition_fresh_mapping'];clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+1000*saved['duration_budget']['monotonic_seconds'])
mapping=cross.from_acquisition(ar,aa,initial,current_start=r['clock_start'],current_fresh=clock_end);assert mapping==saved==a['acquisition_mapping']
# Captured authentication/close evidence; no new auth or network request.
bounds=[x for x in r['root_boundaries'] if x['stage']=='post_resync'];assert len(bounds)==1;bp=bounds[0]['proof']
assert bp['accepted'] is True and bp['epoch']==810 and bp['retry']==1 and bp['extra_used'] is False
assert bp['actual_closes']=={'809':dict(epoch=809,complete=True,roles=['login','manager','zone'])}
assert bp['predecessor_close']==bounds[0]['origin_close']==bp['actual_closes']['809']
assert bp['manager_results']==[dict(epoch=810,id=269,result=1)] and bp==r['recovery_observations'][-1]['proof']
assert recovered['transport']['last_close']==bp['predecessor_close'] and recovered['transport']['manager_login_result']==1
assert recovered['transport']['zone_connections']==1 and recovered['transport']['handoffs']==[]
assert r['normal_close_verified'] is r['ended_offline'] is True and r['root_action_required'] is False
for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'):assert r['terminal_state'][k]==offline[k]
assert offline['epoch']==811 and offline['phase']=='offline' and offline['ready'] is offline['connected'] is False and offline['world'] is offline['pending'] is None
assert offline['transport']['last_close']==dict(epoch=810,complete=True,roles=['login','manager','zone'])
assert lease['status']=='released' and lease['offline_epoch']==811 and lease['normal_close_verified'] is True
assert active['before_offline_epoch']==runtime['offline_state']['epoch']==808 and active['slot']==0
assert all(sha(ROOT/n)==v for n,v in r['source_sha256'].items()) and all(sha(ROOT/n)==v for n,v in pins.items())
out=dict(status='independent_first877_prepared_verified',source_count=585,source_commit=r['source_commit'],loaded_commit=runtime['source_commit'],raw_count=57,posts=5,report_sha256=sha(p/'report.json'),raw_sha256=r['raw_sha256'],model_trajectory=trajectory,economic_raw=economic,entry=entry,recovery=recovery,asset_observations=observations,prepared_assets=full,acquisition_mapping=mapping,recovery_auth=bp,offline_epoch=811,lease_released=True,source_stable=True,no_tail_rx_after_final=True,no_replay=True,GP=4164079835,input_sha256=pins,selected_sql_verified=False,vital_rollback_resolved=False)
(ROOT/'var/t1208/audit.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('status','source_count','raw_count','posts','offline_epoch','lease_released','source_stable')}))
