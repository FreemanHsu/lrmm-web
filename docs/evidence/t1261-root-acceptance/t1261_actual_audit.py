"""Root read-only finite1027 actual receipt/full-assets audit; no game write or SQL."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys,tarfile
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
import synergy_upgrade_assets as assets
from pet_summon_session import strict_equal
P=ROOT/'var/t1255-actual01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def one(r,name):
 a=[q['state'] for q in r['steps'] if q['step']==name];assert len(a)==1,(name,len(a));return a[0]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
m=module('t1261_audit_envelope','var/t1255_root_runner.py')
r=read(P/'report.json');rows=[json.loads(x)for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Only known bounded fresh-entry timer decrease')
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
paths=['/api/login','/api/characters/select','/api/equipment/unequip','/api/inventory/synergy-upgrade','/api/equipment/equip','/api/resync','/api/logout']
assert [q['path']for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert sha(P/'packets.ndjson')==r['raw_sha256']
archive=ROOT/'docs/evidence/t1255-blessed-synergy-actual01/execution-sources.tar.gz'
with tarfile.open(archive,'r:gz')as tar:
 members=tar.getmembers();assert len(members)==len(r['source_sha256']) and {v.name for v in members}==set(r['source_sha256'])
 for member in members:assert member.isfile() and hashlib.sha256(tar.extractfile(member).read()).hexdigest()==r['source_sha256'][member.name]
changed={n:dict(executed=h,current=sha(ROOT/n))for n,h in r['source_sha256'].items()if sha(ROOT/n)!=h}
assert changed==read(ROOT/'var/t1261-reviewed-source-changes.json'),'Exact root-reviewed changes only'
initial,last,recovered=one(r,'synergy_fresh'),one(r,'root_failed_current'),one(r,'synergy_recovered')
entries={initial['epoch']:f.refined_entry_proof(rows,initial),recovered['epoch']:f.refined_entry_proof(rows,recovered)}
assert entries[initial['epoch']]==r['synergy_upgrade_fresh_raw']==r['root_fresh_raw']
assert entries[recovered['epoch']]==r['synergy_upgrade_recovery_raw']==r['root_recovery_raw']
records=r['synergy_upgrade_receipts'];assert [e['kind']for e in records]==['unequip','synergy_upgrade','equip']
proofs=[]
for i,e in enumerate(records):
 assert strict_equal(e['body'],r['requests'][i+2]['body'])
 proof=(assets.synergy_upgrade_proof(e['before'],e['after'],e['body'],rows,material_item=1027)if i==1 else assets.synergy_equipment_proof(e['before'],e['after'],e['body'],rows,e['kind'],material_item=1027))
 assert strict_equal(proof['receipt'],e['receipt'])
 assert m.json_equal(proof,r['synergy_upgrade_raw_proofs'][e['kind']]) and m.json_equal(proof,r['root_transaction_raw'][i]['proof'])
 proofs.append(proof)
observations=[]
for q in r['steps']+r['root_write_preimages']+r['synergy_upgrade_observations']:
 state=q['state']
 if not state.get('world') or not state['ready']:continue
 completed=[e for e in records if e['after']['bridge_ms']<=state['bridge_ms']]
 v=assets.synergy_asset_observation(initial,initial,state,completed,rows,material_item=1027)
 observations.append(dict(label=q.get('step',q.get('stage','driver_observation')),proof=v))
full=assets.synergy_asset_observation(initial,initial,last,records,rows,material_item=1027)
selection=assets.synergy_selection(initial,material_item=1027);op=records[1]['receipt'];code=op['observed']['result']['result']
outcome='rejected_restored'if op['status']=='rejected'else'upgraded'if code==0 else'downgraded'
assert outcome=='upgraded' and code==0 and r.get('synergy_upgrade_outcome') is None
assert strict_equal(last['world']['inventory']['equipment']['2'],dict(op['expected_after']['target'],slot=2))
assert strict_equal(last['world']['inventory']['pocket'].get(str(selection['material_slot'])),op['expected_after']['material'])
assert last['world']['player']['gold']==initial['world']['player']['gold']==4164079835
assert f.writes(records[-1]['after'])=={'zone:send:100':1,'zone:send:105':1,'zone:send:137':1,'zone:send:195':1,'zone:send:136':1}
assert f.writes(last)=={'zone:send:100':1,'zone:send:105':1}
assert last['epoch']==recovered['epoch'] and initial['epoch']<last['epoch']<=initial['epoch']+2
assert not any(bytes.fromhex(v['data'])[0]in(0x75,0xb0,0x45,0xbe,0x9c)for v in rows)
tail=[v for v in rows if v['received_ms']>last['bridge_ms']]
role=deepcopy(last['world']['player'])
for row in tail:
 assert row['epoch']==last['epoch'] and row['received_ms']<=r['terminal_state']['bridge_ms']
 b=bytes.fromhex(row['data']);assert b[:2]==b'\xbd\x03';assets._bd(role,b)
close_tail=dict(raw=tail,derived_player_after_raw=role,actual_snapshot_after_tail_available=False)

bounds=[x for x in r['root_boundaries']if x['stage']=='post_resync'];assert len(bounds)==1 and bounds[0]['proof']['accepted'] is True and bounds[0]['proof']['epoch']==last['epoch']
cross=module('t1227_audit_cross',m.CROSS)
prior,audit=m.predecessor();entry=cross.unique(prior,'synergy_recovered');before=cross.unique(prior,'root_failed_current')
anchor=cross.raw_anchor(prior,ROOT/'var/t1227-actual01/packets.ndjson',entry,'synergy_upgrade_recovery_raw')
saved=r['predecessor_fresh_mapping'];clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+saved['duration_budget']['monotonic_seconds']*1000)
replayed=cross.compare_fresh(before,entry,initial,anchor_68_received_ms=anchor,historical_intervals=[dict(start=prior['observed_start_utc'],end=prior['observed_end_utc'],source='audited1018_actual01')],current_start=r['clock_start'],current_fresh=clock_end)
oldtail=audit['close_tail']['derived_player_after_raw']
assert oldtail['stats'][10:12]==[37873,915]
replayed.update(reference_sha256=deepcopy(m.PINS),selected_sql_verified_separately=True,wire_serial_verified=False,
 last_complete_snapshot='root_failed_current',actual_tail_vital_floor=dict(hp=oldtail['stats'][10],mp=oldtail['stats'][11]),actual_complete_snapshot_after_tail=False)
assert m.json_equal(saved,replayed)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==last['epoch']+1 and s['transport']['last_close']==dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])
result=dict(status='root_synergy_upgrade_verified',report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entries=entries,transaction_proofs=proofs,asset_observations=observations,full_assets=full,predecessor_mapping=replayed,outcome=outcome,normal_close_verified=True,no_moves=True,no_purchase=True,one_upgrade_attempt=True,hard_refresh_no_replay=True,recovery_no_replay=True,selected_sql_verified=False,benefit_verified=False)
result.update(original_status=r['status'],original_failure=r['failure'],execution_source_archive_sha256=sha(archive),reviewed_helper_changes=changed,close_tail=close_tail,
    acceptance='three_original_transactions_and_completed_recovery_with_exact_raw_inventory_timer_origins_and_vitals; original_driver_failure_retained')
previous_offline=read(ROOT/'var/t1255-actual01-offline-after.json')
assert all(m.json_equal(previous_offline[k],s[k])for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
ind=read(ROOT/'var/t1258/audit.json')
assert ind['report_sha256']==sha(P/'report.json') and ind['raw_sha256']==r['raw_sha256']
assert len(ind['checks'])==83 and all(v is True for v in ind['checks'].values())
assert role['stats'][10:12]==[38397,915] and len(tail)==1
result.update(independent_audit_sha256=sha(ROOT/'var/t1258/audit.json'),material_item=1027,equipment_slot=2)
put(P/'root-audit.json',result)
print(json.dumps({k:result[k]for k in ('status','source_count','raw_rows','normal_close_verified','outcome')}))
