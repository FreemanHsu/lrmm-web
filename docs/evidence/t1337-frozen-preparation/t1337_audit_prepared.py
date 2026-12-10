"""Root read-only first881 proof/recovery/asset audit, no game writes or SQL."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys,tarfile
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from refined_attack_assets import asset_observation
from pet_summon_session import strict_equal
P=ROOT/'var/t1337-prepared01';PROFILE='refined-wisdom-stone-881-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def one(r,name):
 a=[q['state'] for q in r['steps'] if q['step']==name];assert len(a)==1;return a[0]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
r=read(P/'report.json');rows=[json.loads(x) for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_refined_prepared_requires_root_review' and r['mode']=='prepared'
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
assert r['refined_profile_id']==PROFILE and r['refined_phase']=='prepared'
paths=['/api/login','/api/characters/select','/api/inventory/enchant','/api/resync','/api/logout']
assert [q['path'] for q in r['requests']]==paths and all(q['http_status']==200 for q in r['requests'])
assert sha(P/'packets.ndjson')==r['raw_sha256']
for n,h in r['source_sha256'].items():assert sha(ROOT/n)==h,n
archive=ROOT/'docs/evidence/t1337-prepared01/execution-sources.tar.gz'
with tarfile.open(archive,'r:gz') as tar:
 assert len(tar.getmembers())==len(r['source_sha256']) and set(tar.getnames())==set(r['source_sha256'])
 for n,h in r['source_sha256'].items():assert hashlib.sha256(tar.extractfile(n).read()).hexdigest()==h

initial,last,recovered=one(r,'refined_fresh'),one(r,'refined_before_close'),one(r,'refined_recovered')
entries={initial['epoch']:f.refined_entry_proof(rows,initial),recovered['epoch']:f.refined_entry_proof(rows,recovered)}
assert entries[initial['epoch']]==r['refined_fresh_raw']==r['root_fresh_raw'] and entries[recovered['epoch']]==r['refined_recovery_raw']
records=r['refined_attack_receipts'];assert len(records)==1 and records[0]['kind']=='enchant';e=records[0]
before,after,op=e['before'],e['after'],e['receipt'];body=r['requests'][2]['body']
proof=f.refined_enchant_proof(before,after,body,rows,profile_id=PROFILE)
assert proof==r['refined_enchant_proof']==r['root_transaction_raw'][0]['proof']
material_slot,target_slot=body['material_slot'],body['target_slot']
assert before['world']['inventory']['pocket'][str(material_slot)]==f.ordinary(material_slot,881)
assert after['world']['inventory']['pocket'].get(str(material_slot)) is None
assert after['world']['inventory']['pocket'][str(target_slot)]==dict(f.ordinary(target_slot,201),option=64,option_level=1)
observations=[]
for q in r['steps']+r['root_write_preimages']+r['refined_asset_observations']:
 state=q['state']
 if state.get('world') and state['ready']:
  completed=[e] if state['bridge_ms']>=after['bridge_ms'] else []
  assert type(state['world']['player']['budget']) is int and state['world']['player']['budget']==5
  v=asset_observation(initial,initial,state,completed,mode='prepared',profile_id=PROFILE)
  observations.append(dict(label=q.get('step',q.get('stage','driver_observation')),proof=v))
full=asset_observation(initial,initial,last,records,mode='prepared',profile_id=PROFILE)
for slot in ('1','13','14','15','19','20','21','22','23'):assert strict_equal(initial['world']['inventory']['pocket'][slot],last['world']['inventory']['pocket'][slot])
assert last['world']['player']['gold']==initial['world']['player']['gold']==one(read(ROOT/'var/t1337-acquire01/report.json'),'refined_before_close')['world']['player']['gold']
assert f.writes(after)=={'zone:send:100':1,'zone:send:105':1,'zone:send:195':1}
assert f.writes(last)=={'zone:send:100':1,'zone:send:105':1}
assert last['epoch']==recovered['epoch']==initial['epoch']+1
assert last['world']['player']['effects']==[] and last['world']['skill_effects']['effects']==[]
assert not any(bytes.fromhex(v['data'])[0] in (0x75,0xb0,0xbc,0x45,0xbe,0x9c) for v in rows)
tail=[v for v in rows if v['received_ms']>last['bridge_ms']];role=deepcopy(last['world']['player'])
from synergy_upgrade_assets import _bd
for row in tail:
 assert row['epoch']==last['epoch'] and row['received_ms']<=r['terminal_state']['bridge_ms']
 _bd(role,bytes.fromhex(row['data']))
close_tail=dict(raw=tail,derived_player_after_raw=role,actual_snapshot_after_tail_available=False)
bounds=[x for x in r['root_boundaries'] if x['stage']=='post_resync'];assert len(bounds)==1 and bounds[0]['proof']['accepted'] is True
pre=[q['state'] for q in r['steps'] if q['step']=='refined_before_resync'];assert len(pre)==2 and pre[0]==pre[1]
m=module('t1337_prepared_audit_envelope','var/t1337_root_runner.py');cross=module('t1337_prepared_audit_cross',m.CROSS)
a=read(ROOT/'var/t1337-acquire01/report.json');audit=read(ROOT/'var/t1337-acquire01/root-audit.json');saved=r['acquisition_fresh_mapping']
clock_end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+saved['duration_budget']['monotonic_seconds']*1000)
replayed=m.acquisition_fresh(a,audit,initial,current_start=r['clock_start'],current_fresh=clock_end);assert m.json_equal(saved,replayed)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==last['epoch']+1 and s['transport']['last_close']==dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])
result=dict(status='root_prepared_enchant_verified',report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entry=entries[initial['epoch']],recovery=entries[recovered['epoch']],enchant_proof=proof,asset_observations=observations,prepared_assets=full,acquisition_mapping=replayed,normal_close_verified=True,no_scroll=True,no_moves=True,no_purchase=True,one_enchant=True,hard_refresh_no_replay=True,recovery_no_replay=True,final_step='refined_before_close',original_status=r['status'],selected_sql_verified=False)
result.update(close_tail=close_tail,execution_source_archive_sha256=sha(archive),material_item=881,material_slot=material_slot,target_slot=target_slot)
put(P/'root-audit.json',result);put(ROOT/'var/t1337-prepared01-offline-after.json',s)
lease=read(ROOT/'var/t1337-prepared01-lease-active.json');lease.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=result['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc'])
put(ROOT/'var/t1337-prepared01-lease.json',lease)
print(json.dumps({k:result[k] for k in ('status','source_count','raw_rows','normal_close_verified','one_enchant','recovery_no_replay')}))
