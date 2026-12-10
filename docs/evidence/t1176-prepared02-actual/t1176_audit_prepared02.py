"""Root actual876 audit. Original failed report is immutable; no game write."""
from pathlib import Path
from copy import deepcopy
import hashlib,importlib.util,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
from skill_effects import SelfSkillEffects,skill_effects,reduce_skill_effects
P=ROOT/'var/t1176-prepared02'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
r=read(P/'report.json');rows=[json.loads(x) for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Protected asset list changed')
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/inventory/enchant','/api/resync','/api/logout']
assert all(q['http_status']==200 for q in r['requests'])
assert sha(P/'packets.ndjson')==r['raw_sha256']
for n,h in r['source_sha256'].items():assert sha(ROOT/n)==h,n
states={}
for q in r['steps']:
 if q['step'] in states:assert q['step']=='refined_before_resync' and q['state']==states[q['step']]
 states[q['step']]=q['state']
assert sum(q['step']=='refined_before_resync' for q in r['steps'])==2
initial,before,after,reloaded,pre,recovered,last=[states[n] for n in ('refined_fresh','refined_before_enchant','refined_enchant_confirmed','refined_reloaded','refined_before_resync','refined_recovered','root_failed_current')]
assert len(r['refined_attack_receipts'])==1;e=r['refined_attack_receipts'][0]
assert e==dict(kind='enchant',before=before,after=after,receipt=after['world']['inventory_operation'])
body=next(q['body'] for q in r['requests'] if q['path']=='/api/inventory/enchant')
proof=f.refined_enchant_proof(before,after,body,rows);assert proof==r['refined_enchant_proof']
assert [bytes.fromhex(x['data'])[0] for x in proof['raw']]==[0x85,0xc4,0x85]
entry=f.refined_entry_proof(rows,initial);recovery=f.refined_entry_proof(rows,recovered)
assert recovery==r['refined_recovery_raw']
assert f.writes(initial)==f.writes(states['refined_cancelled'])=={'zone:send:100':1,'zone:send:105':1}
assert f.writes(after)==f.writes(reloaded)==f.writes(pre)=={'zone:send:100':1,'zone:send:105':1,'zone:send:195':1}
assert reloaded['world']['inventory_operation']==pre['world']['inventory_operation']==e['receipt']
assert recovered['epoch']==initial['epoch']+1 and recovered['entry_generation']>initial['entry_generation']
assert f.writes(recovered)==f.writes(last)=={'zone:send:100':1,'zone:send:105':1}
assert recovered['world']['inventory_operation'] is None and recovered['world']['inventory_previous']==pre['world']['inventory_previous']
assert any(q['stage']=='recovered' for q in r['root_assets'])
observations=[]
for q in r['steps']+r['root_write_preimages']:
 s=q['state']
 if not s.get('ready') or not s.get('world') or s['bridge_ms']>recovered['bridge_ms']:continue
 receipts=[e] if s['bridge_ms']>=after['bridge_ms'] else []
 observations.append(dict(label=q.get('step',q.get('stage')),evidence=asset_observation(initial,initial,s,receipts)))
tail=[x for x in rows if x['received_ms']>recovered['bridge_ms']]
assert len(tail)==2 and [bytes.fromhex(x['data'])[0] for x in tail]==[0x45,0xbc]
assert all(x['epoch']==last['epoch']==recovered['epoch'] and x['received_ms']<=last['bridge_ms'] for x in tail)
start=recovered['world']['skill_effects'];end=last['world']['skill_effects'];event=skill_effects(bytes.fromhex(tail[0]['data']))
assert start==dict(epoch=recovered['epoch'],kind=3,entity=recovered['world']['player']['entity_id'],complete=True,effects=[dict(skill=29,effect=14)],known_absent=[])
assert event==dict(kind=3,entity=start['entity'],action=1,effects=[dict(skill=29,effect=14)])
model=SelfSkillEffects(start['epoch'],start['entity'],((14,29),),(),True);ended=reduce_skill_effects(model,event,epoch=tail[0]['epoch']).public()
assert ended==end and last['world']['player']['effects']==[] and recovered['world']['player']['effects']==[dict(kind=29,slot=14)]
bc=bytes.fromhex(tail[1]['data']);assert len(bc)==33 and bc[1]==3
assert list(struct.unpack_from('<14H',bc,2))==last['world']['player']['stats']==recovered['world']['player']['stats']
assert int.from_bytes(bc[30:32],'little')==last['world']['player']['free_points']==recovered['world']['player']['free_points']
assert bc[32]==last['world']['player']['budget']==5 and recovered['world']['player']['budget']==7
replayed_world=deepcopy(recovered['world']);replayed_world['player']['effects']=[];replayed_world['player']['budget']=bc[32];replayed_world['skill_effects']=ended
assert replayed_world==last['world']
replayed_latest=deepcopy(recovered['latest'])
for actor in replayed_latest:
 if actor['slot']==0:actor['budget']=bc[32]
assert replayed_latest==last['latest']
# Only a verified current-owner effect end is isolated in a copy. Originals untouched.
normalized=deepcopy(last);normalized['world']['player']['effects']=deepcopy(recovered['world']['player']['effects'])
tail_assets=protected_assets(recovered,recovered,normalized)
full_assets=asset_observation(initial,recovered,normalized,[e])
loading=read(ROOT/'var/t1176-prepared01/report.json');anchor=next(q['state'] for q in loading['steps'] if q['step']=='refined_fresh')
link=protected_assets(anchor,anchor,initial);assert link==r['acquisition_fresh_mapping']['evidence']
assert last['world']['inventory']['pocket']['15']==proof['expected_after']['material'] and last['world']['inventory']['pocket']['19']==proof['expected_after']['target']
assert last['world']['player']['gold']==4169082335 and last['world']['inventory']['pocket']['1']['count']==93
spec=importlib.util.spec_from_file_location('prepared_envelope',ROOT/'var/t1176_root_runner02.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==805 and s['transport']['last_close']==dict(epoch=804,complete=True,roles=['login','manager','zone'])
result=dict(status='root_prepared_enchant_verified',original_status='failed',original_failure=r['failure'],report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entry=entry,recovery=recovery,
 enchant_proof=proof,asset_observations=observations,acquisition_mapping=r['acquisition_fresh_mapping'],loading_to_fresh=link,
 post_recovery_effect_end=dict(classification='current_owner29_slot14_authoritative_end_after_completed_recovery',raw=tail,event=event,model=ended,budget_before=7,budget_after=5,entire_world_and_latest_replayed=True,asset_observation=tail_assets,full_asset_observation=full_assets),
 final_step='root_failed_current',normal_close_verified=True,no_scroll=True,no_moves=True,no_purchase=True,one_enchant=True,hard_refresh_no_replay=True,recovery_no_replay=True,selected_sql_verified=False,
 limits=['Original failed report remains failed; recovered assets passed before later authoritative45 owner effect end triggered strict list guard.', 'No effect29 duration, combat benefit, random/denial, Windows, crash durability or active-pet vital persistence claim.'])
put(P/'root-audit.json',result);put(ROOT/'var/t1176-prepared02-offline-after.json',s)
lease=read(ROOT/'var/t1176-prepared02-lease-active.json');lease.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=result['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc'])
put(ROOT/'var/t1176-prepared02-lease.json',lease)
print(json.dumps({k:result[k] for k in ('status','original_status','source_count','raw_rows','normal_close_verified','one_enchant','hard_refresh_no_replay','recovery_no_replay')}))
