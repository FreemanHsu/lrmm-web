"""Read-only root audit of zero-consumption strength loading/recovery."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,sys,tarfile
ROOT=Path.cwd();sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def put(p,v):assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def one(r,label):
 s=[q['state'] for q in r['steps'] if q['step']==label];assert len(s)==1;return s[0]
import test_equipment_enchant_live as f
from synergy_upgrade_assets import _bd,_player_equal
from tree_handoff_flow import asset_observation
m=module('t1290_audit','var/t1290_observe_strength.py');p=ROOT/'var/t1290-loading01';r=read(p/'report.json')
rows=[json.loads(x) for x in (p/'packets.ndjson').read_text().splitlines()]
assert r['status']=='observed_normal_entry_and_close' and r['actual_game_server'] is True and r['synthetic_events'] is False
assert r['source_hashes_stable'] is r['zero_business_intents'] is r['normal_close_verified'] is r['ended_offline'] is r['hard_refresh_no_replay'] is True
assert not r['errors'] and not r.get('failure') and not r.get('cleanup_error') and not r.get('automatic_recovery_cleanup')
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/resync','/api/logout'] and all(q['http_status']==200 for q in r['requests'])
assert sha(p/'packets.ndjson')==r['raw_sha256']
assert all(sha(ROOT/n)==h for n,h in r['source_sha256'].items())
archive=ROOT/'docs/evidence/t1290-loading01/execution-sources.tar.gz'
with tarfile.open(archive,'r:gz') as tar:
 assert len(tar.getmembers())==len(r['source_sha256']) and set(tar.getnames())==set(r['source_sha256'])
 for n,h in r['source_sha256'].items():assert hashlib.sha256(tar.extractfile(n).read()).hexdigest()==h
initial,reloaded,recovered,last=[one(r,n) for n in ('fresh_entry','hard_reloaded','recovered','final_assets')]
entries={s['epoch']:f.refined_entry_proof(rows,s) for s in (initial,recovered)}
assert entries[initial['epoch']]==r['fresh_raw'] and entries[recovered['epoch']]==r['recovery_raw']
assert recovered['epoch']==initial['epoch']+1 and recovered['entry_generation']>initial['entry_generation']
assert all(bytes.fromhex(q['data'])[0] in (0x66,0x43,0x67,0x68,0x4a,0x46,0x44,0x6a,0xbd) for q in rows)
assert all(x['received_ms']<=y['received_ms'] for x,y in zip(rows,rows[1:]))
states=[q['state'] for q in r['steps'] if q['state'].get('world')]+[q['state'] for q in r['root_assets']]
proofs=[]
for state in states:
 epoch=state['epoch'];entry=entries[epoch];base=initial if epoch==initial['epoch'] else recovered
 player=deepcopy(base['world']['player']);player['stats']=deepcopy(entry['player66']['stats']);player['hp']=player['stats'][10]
 if 'mp' in player:player['mp']=player['stats'][11]
 for row in rows:
  if row['epoch']==epoch and row['received_ms']<=state['bridge_ms'] and bytes.fromhex(row['data'])[0]==0xbd:_bd(player,bytes.fromhex(row['data']))
 assert player==state['world']['player']
 assert state['world']['pets']==base['world']['pets'] and state['latest']==base['latest']
 assert state['world']['inventory']==base['world']['inventory'] and state['world']['player']['budget']==5
 assert state['world']['map']=='057' and state['world']['player']['cell']==initial['world']['player']['cell']
 assert f.writes(state)=={'zone:send:100':1,'zone:send:105':1}
 proofs.append(asset_observation(initial,initial,state))
# Prove the new66 preserves the last original owner vital, including old-entry tail.
role=deepcopy(initial['world']['player']);role['stats']=deepcopy(entries[initial['epoch']]['player66']['stats']);role['hp']=role['stats'][10]
if 'mp' in role:role['mp']=role['stats'][11]
for row in rows:
 if row['epoch']==initial['epoch'] and bytes.fromhex(row['data'])[0]==0xbd:_bd(role,bytes.fromhex(row['data']))
new=deepcopy(recovered['world']['player']);new['stats']=deepcopy(entries[recovered['epoch']]['player66']['stats']);new['hp']=new['stats'][10]
if 'mp' in new:new['mp']=new['stats'][11]
_player_equal(role,new)
assert not [q for q in rows if q['received_ms']>last['bridge_ms']]
tail=dict(raw=[],derived_player_after_raw=deepcopy(last['world']['player']),actual_snapshot_after_tail_available=False)
actual,audit,pins=m.predecessor();before=one(actual,'root_failed_current');entry=one(actual,'refined_fresh')
anchor=m.cross.raw_anchor(actual,m.P/'packets.ndjson',entry,'refined_fresh_raw');saved=r['predecessor_fresh_mapping']
end=dict(utc=saved['duration_budget']['intervals'][-1]['end'],monotonic_ms=r['clock_start']['monotonic_ms']+saved['duration_budget']['monotonic_seconds']*1000)
mapping=m.cross.compare_fresh(before,entry,initial,anchor_68_received_ms=anchor,
 historical_intervals=[dict(start=actual['observed_start_utc'],end=actual['observed_end_utc'],source='audited878_partial_actual')],current_start=r['clock_start'],current_fresh=end)
mapping['actual_tail_vital_floor']=m.prior.tail_floor(actual,audit,m.P/'packets.ndjson',before,initial);assert mapping==saved
bound=r['root_boundaries'];assert len(bound)==1 and bound[0]['stage']=='post_resync' and bound[0]['proof']['accepted'] is True and bound[0]['proof']['epoch']==recovered['epoch']
assert bound[0]['proof']['actual_closes']=={str(initial['epoch']):dict(epoch=initial['epoch'],complete=True,roles=['login','manager','zone'])}
assert reloaded['world']['inventory_operation']==initial['world']['inventory_operation'] is None
runtime=read(m.RUNTIME);active=read(m.LEASE);assert r['source_sha256']==runtime['driver_source_sha256']
assert r['root_runtime_sha256']==active['runtime_sha256']==sha(m.RUNTIME) and r['root_lease_sha256']==sha(m.LEASE)
assert r['observer_sha256']==active['observer_sha256']==sha(ROOT/m.SELF) and active['max_business']==0 and active['max_resync']==1
s=m.prior.attest(read(m.prior.DEPLOY));assert all(m.prior.json_equal(s[k],r['terminal_state'][k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==last['epoch']+1 and s['transport']['last_close']==dict(epoch=last['epoch'],complete=True,roles=['login','manager','zone'])
expected=dict(final_gold=last['world']['player']['gold'],expected_by_socket={'0:'+str(i):last['world']['inventory']['pocket'][str(i)] for i in (1,15,19,20,21)})
assert expected==read(ROOT/'var/t1289/expected-candidate-from-actual824.json') and not any(v['item']==878 for group in last['world']['inventory'].values() for v in group.values())
out=dict(status='root_zero_business_recovery_verified',report_sha256=sha(p/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),execution_source_archive_sha256=sha(archive),
 entries=entries,asset_observations=proofs,predecessor_fresh_mapping=mapping,close_tail=tail,normal_close_verified=True,hard_refresh_no_replay=True,one_recovery=True,zero_business_intents=True,
 owner_raw_recovery_preserved=True,selected_save_expected=expected,selected_sql_verified=False,active_pet_rollback_resolved=False,original_partial_report_unchanged=True)
put(p/'root-audit.json',out);put(ROOT/'var/t1290-offline-after.json',s)
active.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=out['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc']);put(ROOT/'var/t1290-lease01.json',active)
print(json.dumps({k:out[k] for k in ('status','source_count','raw_rows','normal_close_verified','hard_refresh_no_replay','zero_business_intents')}))
