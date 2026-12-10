"""T1258 original1027 evidence audit. Disk only; original helper from archive."""
from pathlib import Path
from copy import deepcopy
import hashlib,json,sys,collections,math,tarfile,importlib.util,gzip,datetime
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
report_path=ROOT/'var/t1255-actual01/report.json';raw_path=report_path.with_name('packets.ndjson')
rb=report_path.read_bytes();pb=raw_path.read_bytes();r=json.loads(rb);rows=[json.loads(x)for x in pb.splitlines()if x]
assert sha(rb)=='3180a49cb1dc302b8b17f78028fe5d1e833e40a1a486e5b6276f3500b0a3d813'
assert sha(pb)=='d22b5ee2e1af0854f87b4ddaf779a1537511c67c8f3a75f563998344652498bb'
folder=ROOT/'docs/evidence/t1255-blessed-synergy-actual01';archive=folder/'execution-sources.tar.gz'
with tarfile.open(archive)as t:archived={m.name:t.extractfile(m).read()for m in t.getmembers()if m.isfile()}
sources={p:sha(b)for p,b in archived.items()};assert len(sources)==590 and sources==r['source_sha256']
drift=[p for p,h in sources.items()if not(ROOT/p).exists()or sha((ROOT/p).read_bytes())!=h]
assert set(drift)<= {'tests/browser/synergy_upgrade_assets.py','tests/unit/test_synergy_upgrade_assets.py'},drift
assert gzip.decompress((folder/'actual/report.json.gz').read_bytes())==rb
assert gzip.decompress((folder/'actual/packets.ndjson.gz').read_bytes())==pb
original=OUT/'original-helper.py';original.write_bytes(archived['tests/browser/synergy_upgrade_assets.py'])
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('t1258_original_helper',original);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
from test_equipment_enchant_live import refined_entry_proof
from tree_handoff_flow import asset_observation as protected_assets
from test_pet_heal_live import writes
from test_pet_target_live import snapshot_rx_prefix
from gameplay import inventory_entry,inventory_delta
from entry import map_entry
from pet_view import PetView
from test_quest2_return_submit_live import auth_progress
from test_storage_expansion_recovery import TIMED_TYPES,DURATION_PINS
def equal(x,y):
 if type(x)is not type(y):return False
 if type(x)is dict:return x.keys()==y.keys()and all(equal(x[k],y[k])for k in x)
 if type(x)is list:return len(x)==len(y)and all(equal(a,b)for a,b in zip(x,y))
 return x==y
result=dict(task='T1258',original_status=r['status'],original_failure=r['failure'],report_sha256=sha(rb),raw_sha256=sha(pb),source_count=len(sources),source_archive_sha256=sha(archive.read_bytes()),original_helper_sha256=sha(original.read_bytes()),source_drift=drift,checks={})
def check(name,ok):
 assert ok,name
 result['checks'][name]=True
check('original_failed_preserved',r['status']=='failed'and r['failure']==dict(type='AssertionError',message='Only known bounded fresh-entry timer decrease'))
check('all590_sources_and_lossless_archives',True);check('raw74_exact_hash',len(rows)==74 and r['raw_sha256']==sha(pb))
labels=collections.Counter(x['step']for x in r['steps']);states={}
for q in r['steps']:
 if q['step']in states:
  check('duplicate_'+q['step'],q['step']in ('synergy_before_resync','synergy_cancelled')and (q['step']=='synergy_cancelled'or equal(states[q['step']],q['state'])))
 states[q['step']]=q['state']
base=states['synergy_fresh'];last=states['synergy_before_resync'];rec=states['synergy_recovered'];failed=states['root_failed_current'];transactions=r['synergy_upgrade_receipts']
check('three_ordered_transactions',[x['kind']for x in transactions]==['unequip','synergy_upgrade','equip'])
paths=['/api/login','/api/characters/select','/api/equipment/unequip','/api/inventory/synergy-upgrade','/api/equipment/equip','/api/resync','/api/logout']
check('seven_unique_http200',[x['path']for x in r['requests']]==paths and all(x['http_status']==200 for x in r['requests']))
proofs=[]
for i,t in enumerate(transactions):
 p=(a.synergy_upgrade_proof(t['before'],t['after'],t['body'],rows,material_item=1027)if i==1 else a.synergy_equipment_proof(t['before'],t['after'],t['body'],rows,t['kind'],material_item=1027))
 check('body_uuid_model_'+t['kind'],equal(t['body'],r['requests'][i+2]['body'])and equal(p['receipt'],t['receipt']))
 proofs.append(p)
result['transaction_proofs']=proofs
op=transactions[1]['receipt']
check('fixed1027_actual0_87to86_24to25',op['profile_id']=='blessed-synergy-upgrade-1027-v1'and op['observed']['result']==dict(result=0,target_slot=21)and op['material']['item']==1027 and op['material']['count']==87 and op['expected_after']['material']['count']==86 and op['target']['item']==9003 and op['target']['synergy_level']==24 and op['expected_after']['target']['synergy_level']==25)
check('actual9003_dynamic21_back2',transactions[0]['receipt']['equipment_slot']==transactions[2]['receipt']['equipment_slot']==2 and transactions[0]['receipt']['pocket_slot']==transactions[2]['receipt']['pocket_slot']==21)
selected=[q for q in r['steps']if q['state']['epoch']==818 and q['state']['bridge_ms']>=base['bridge_ms']]+r['root_write_preimages']
verified=[]
for q in selected:
 s=q['state'];completed=[t for t in transactions if t['after']['bridge_ms']<=s['bridge_ms']]
 a.synergy_asset_observation(base,base,s,completed,rows,material_item=1027)
 verified.append(dict(label=q.get('step',q.get('stage')),bridge_ms=s['bridge_ms']))
result['business_snapshot_checks']=verified;check('all_business_snapshots_root_prewrite',len(verified)==27)
try:a.synergy_asset_observation(base,last,rec,transactions,rows,material_item=1027)
except AssertionError as e:check('original_timer_failure_reproduced',str(e)==r['failure']['message'])
else:raise AssertionError('Original helper unexpectedly passed')
# Bounded public journal only; never save authentication payloads.
with(ROOT/'var/standalone-events.ndjson').open('rb')as f:
 f.seek(r['authentication_journal_offset']);journal=f.read(16*1024*1024+1)
check('journal16MiB_bound',len(journal)<=16*1024*1024)
allowed={'phase','protocol','login_status','equipment_operation','inventory_operation','inventory_delta','equipment_delta','player_stats','vitals','speed'}
events=[];prefix=bytearray()
for line in journal.splitlines(keepends=True):
 x=json.loads(line)
 if x.get('id',0)>r['terminal_state']['last_event_id']:break
 prefix.extend(line)
 if x.get('epoch')in (818,819,820)and x['type']in allowed:events.append(x)
(OUT/'public-events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2)+'\n')
result['journal_window']=dict(offset=r['authentication_journal_offset'],bytes=len(prefix),sha256=sha(prefix),last_event_id=r['terminal_state']['last_event_id'])
for t in transactions:
 ev=[x for x in events if x['type']in ('equipment_operation','inventory_operation')and x['epoch']==818 and x['operation']['request_id']==t['body']['request_id']]
 check('SSE_full_receipt_'+t['kind'],ev[0]['operation']['status']=='pending'and equal(ev[-1]['operation'],t['receipt'])and t['before']['last_event_id']<ev[0]['id']<ev[-1]['id']<=t['after']['last_event_id'])
 result.setdefault('sse_receipt_ids',{})[t['kind']]=[x['id']for x in ev]
pocket=deepcopy(base['world']['inventory']['pocket'])
for row in rows:
 if row['epoch']!=818 or not row['data'].startswith('85'):continue
 slot,item=inventory_delta(bytes.fromhex(row['data']));before=pocket.get(str(slot))
 ev=[x for x in events if x['type']=='inventory_delta'and x['epoch']==818 and x['slot']==slot and row['received_ms']<=x['bridge_ms']<row['received_ms']+5 and equal(x['item'],item)]
 check('85_actual_before_'+str(row['received_ms']),len(ev)==1 and equal(ev[0]['before'],before))
 if item is None:pocket.pop(str(slot),None)
 else:pocket[str(slot)]=item
check('fresh_entry_raw',equal(refined_entry_proof(rows,base),r['synergy_upgrade_fresh_raw']))
check('recovery_entry_raw',equal(refined_entry_proof(rows,rec),r['synergy_upgrade_recovery_raw']))
for s,prior in ((base,None),(rec,last)):
 prefix_rows=snapshot_rx_prefix(s,rows);first66=next(x for x in prefix_rows if x['data'].startswith('66'))
 player=map_entry(bytes.fromhex(first66['data']),first66['received_ms'])['player']
 if prior is not None:check('recovery66_full_owner_no_rollback',all(equal(v,prior['world']['player'][k])for k,v in player.items()))
 player.update(hp=player['stats'][10],max_hp=player['stats'][12])
 for row in prefix_rows:
  if row['data'].startswith('bd'):a._bd(player,bytes.fromhex(row['data']))
 check('full_raw66_BD_player_'+str(s['epoch']),equal(player,s['world']['player']))
for s in (rec,failed):
 a._state(s,material_item=1027);a._owner_segment(last,s,transactions,rows)
 check('original_owner66_BD_full_history_'+str(s['bridge_ms']),True)
 check('recovery_auth_only_'+str(s['bridge_ms']),writes(s)=={'zone:send:100':1,'zone:send:105':1})
check('recovered_failed_fullworld_identical',equal(rec['world'],failed['world']))
# Independent original68 clock/accounting. No later helper or widened live rule.
entry68={epoch:next(x for x in rows if x['epoch']==epoch and x['data'].startswith('68'))for epoch in (818,819)}
inv68={epoch:inventory_entry(bytes.fromhex(row['data']))for epoch,row in entry68.items()}
check('raw68_complete_inventory_exact_fresh',equal(inv68[818],base['world']['inventory']))
check('raw68_complete_inventory_exact_recovered',equal(inv68[819],rec['world']['inventory']))
gap=(entry68[819]['received_ms']-entry68[818]['received_ms'])/1000
snapshotgap=(rec['bridge_ms']-base['bridge_ms'])/1000
timers=[]
normalized=a._normalize(rec,transactions);basecopy=deepcopy(base)
for group,items in base['world']['inventory'].items():
 for slot,old in items.items():
  new=normalized['world']['inventory'][group][slot]
  if old['duration']==new['duration']:continue
  check('known_timer_identity_'+group+slot,(group,old['item'])in a.EXISTING_TIMERS and equal({k:v for k,v in old.items()if k!='duration'},{k:v for k,v in new.items()if k!='duration'})and type(new['duration'])is int and 0<new['duration']<old['duration'])
  delta=old['duration']-new['duration'];kind=2 if group=='pocket'else 1
  check('timer_actual_decrement_'+group+slot,delta==(19 if kind==2 else 17))
  timers.append(dict(group=group,slot=slot,item=old['item'],duration_type=kind,before=old['duration'],after=new['duration'],decrease=delta,raw68_elapsed_seconds=gap,original_snapshot_bound=math.ceil(snapshotgap)+1))
  normalized['world']['inventory'][group][slot]['duration']=old['duration']
check('all_exact_nine_timers',len(timers)==9 and sum(t['duration_type']==2 for t in timers)==6)
result['timers']=timers
timerprofile='docs/evidence/t489-timed-profile-source.json'
check('original_timer_type_profile_bound',sha((ROOT/timerprofile).read_bytes())==DURATION_PINS[timerprofile]and all(TIMED_TYPES[t['item']]==t['duration_type']for t in timers))
result['clock_evidence']=dict(initial68=entry68[818],recovery68=entry68[819],raw68_elapsed_seconds=gap,initial_snapshot=base['bridge_ms'],recovered_snapshot=rec['bridge_ms'],snapshot_elapsed_seconds=snapshotgap,initial_raw68_to_snapshot_seconds=(base['bridge_ms']-entry68[818]['received_ms'])/1000,recovery_raw68_to_snapshot_seconds=(rec['bridge_ms']-entry68[819]['received_ms'])/1000,original_bound=math.ceil(snapshotgap)+1,type1_exact_online_duration_proven=False)
# Only independently proved business, owner and nine timer differences normalized in copies.
for field in (*a.PLAYER_FIELDS,'mp'):
 if field in basecopy['world']['player']:normalized['world']['player'][field]=deepcopy(basecopy['world']['player'][field])
result['protected_assets_after_exact_reviewed_normalization']=protected_assets(basecopy,basecopy,normalized)
check('full_other_protected_assets',True)
transient={'origin','record_hex','raw_hash','generation','projection_revision','provenance'}
for key,pet in base['world']['pets'].items():
 other=rec['world']['pets'][key]
 check('pet_full120_exact_'+key,pet['record_hex']==other['record_hex']and len(bytes.fromhex(pet['record_hex']))==120)
 check('pet_full_decoded_'+key,equal({k:v for k,v in pet.items()if k not in transient},{k:v for k,v in other.items()if k not in transient}))
check('old1018_and_9004_protected',equal(base['world']['inventory']['pocket']['14'],rec['world']['inventory']['pocket']['14'])and equal(base['world']['inventory']['equipment']['6'],rec['world']['inventory']['equipment']['6']))
result['owner_boundaries']={name:dict(epoch=s['epoch'],stats=s['world']['player']['stats'],hp=s['world']['player']['hp'],max_hp=s['world']['player']['max_hp'],budget=s['world']['player']['budget'],free_points=s['world']['player']['free_points'],appearance=s['world']['player']['appearance'])for name,s in states.items()if name in ('synergy_fresh','synergy_unequip_confirmed','synergy_synergy_confirmed','synergy_equip_confirmed','synergy_before_resync','synergy_recovered','root_failed_current')}
tail=[x for x in rows if x['received_ms']>failed['bridge_ms']]
check('post_snapshot_tail_only_one_ownerBD',len(tail)==1 and tail[0]['epoch']==819 and tail[0]['data']=='bd030afd95')
role=deepcopy(failed['world']['player']);a._bd(role,bytes.fromhex(tail[0]['data']))
ev=[x for x in events if x['type']=='vitals'and x['epoch']==819 and x.get('actor_kind')==3 and x.get('index')==10 and x.get('value')==role['hp']]
offline=[x for x in events if x['type']=='phase'and x['epoch']==820 and x.get('phase')=='offline']
check('tail_applied_before_offline',len(ev)==len(offline)==1 and tail[0]['received_ms']<=ev[0]['bridge_ms']<offline[0]['bridge_ms']<=r['terminal_state']['bridge_ms'])
result['close_tail']=dict(raw=tail,before_hp=failed['world']['player']['hp'],after_hp=role['hp'],sse_id=ev[0]['id'],offline_id=offline[0]['id'],actual_complete_online_snapshot_after_tail=False)
check('auth_manager818_819_both1',[(x['epoch'],x['result'])for x in events if x['type']=='login_status']==[(818,1),(819,1)])
auth=auth_progress(rec,[x for x in events if x['id']<=rec['last_event_id']],{},start_epoch=819,start_retry=1,origin_close=dict(epoch=818,complete=True,roles=['login','manager','zone']),extra_available=True,expected_map='057',expected_character='arlen1707')
check('independent_public_metadata_auth_progress',equal(auth,r['recovery_observations'][-1]['proof']))
check('recovery_predecessor_close818',r['recovery_observations'][-1]['proof']['accepted']is True and r['recovery_observations'][-1]['proof']['predecessor_close']==dict(epoch=818,complete=True,roles=['login','manager','zone']))
terminal=r['terminal_state']
check('normal_offline820_close819',r['normal_close_verified']is True and r['ended_offline']is True and r['root_action_required']is False and terminal['epoch']==820 and terminal['world']is None and terminal['ready']is False and terminal['connected']is False and terminal['transport']==dict(last_close=dict(epoch=819,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))
check('actual_lease_released',json.loads((ROOT/'var/t1255-actual01-lease.json').read_text())['status']=='released')
leasebytes=(folder/'t1255-actual01-lease-active.json').read_bytes();lease=json.loads(leasebytes)
runtimebytes=(folder/'t1255-actual01-runtime.json').read_bytes();runtime=json.loads(runtimebytes)
check('execution_runtime_lease_hash_binding',sha(leasebytes)==r['root_lease_sha256']and sha(runtimebytes)==r['root_runtime_sha256']and runtime['execution_source_commit']==lease['source_commit']==r['source_commit']and lease['wrapper_sha256']==r['root_script_sha256']==sources['var/t1255_root_runner.py'])
utc=datetime.datetime.fromisoformat
check('actual_execution_inside600second_lease',type(lease['slot'])is int and lease['slot']==0 and lease['character']=='arlen1707'and type(lease['max_seconds'])is int and lease['max_seconds']==600 and utc(lease['issued_at_utc'])<=utc(r['observed_start_utc'])<=utc(r['observed_end_utc'])<utc(lease['expires_at_utc'])and (utc(lease['expires_at_utc'])-utc(lease['issued_at_utc'])).total_seconds()==600)
check('no_late_economic_packet',not any(x['epoch']==819 and bytes.fromhex(x['data'])[0]in (0x85,0xbc,0xc4,0x8a,0x8b,0xbe,0x45)for x in rows))
result['zone_protocol_send_metadata']=dict(collections.Counter(str(x['opcode'])for x in events if x['type']=='protocol'and x['role']=='zone'and x['direction']=='send'))
check('source_inputs_unchanged',sha(report_path.read_bytes())==sha(rb)and sha(raw_path.read_bytes())==sha(pb)and all(sha((ROOT/p).read_bytes())==h for p,h in sources.items()if p not in drift))
result['conclusion']='Original failed preserved. Three actual operations confirmed; nine exact timer decreases explain original snapshot-clock rejection. Remaining protected assets and owner raw lifecycle verified within captured boundaries; no new SQL/effect/Windows/vital-debt claim.'
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(checks=len(result['checks']),sources=len(sources),raw_rows=len(rows),business_snapshots=len(verified),clocks=result['clock_evidence'],timers=timers,tail=result['close_tail']),ensure_ascii=False,indent=2))
