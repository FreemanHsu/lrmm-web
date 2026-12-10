"""T1180 completed original artifact audit. No live main/services/network."""
import sys,json,hashlib,struct,collections,subprocess
from pathlib import Path
from copy import deepcopy
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof,refined_enchant_proof
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
from test_map113_live import assets
from equipment_enchant import EquipmentEnchant,enchant_result
from gameplay import inventory_delta
from skill_effects import skill_effects,reset_skill_effect_state,apply_skill_effect_snapshot,reduce_skill_effects
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text())
rp=ROOT/'var/t1176-prepared02/report.json';rawp=rp.parent/'packets.ndjson';r=read(rp);pin=sha(rp);rows=[json.loads(x) for x in rawp.read_text().splitlines()];checks=[]
def check(n,c):assert c,n;checks.append(n)
s={x['step']:x['state'] for x in r['steps']};fresh=s['refined_fresh'];before=s['refined_before_enchant'];after=s['refined_enchant_result'];reload=s['refined_reloaded'];recovery=s['refined_recovery_result'];last=s['root_failed_current'];end=r['terminal_state'];record=r['refined_attack_receipts'][0];body=r['requests'][2]['body']
check('original failed list guard remains nofinal',r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Protected asset list changed') and 'refined_before_close' not in s)
check('exact five200POST no repeats',[(q['path'],q['http_status']) for q in r['requests']]==[(p,200) for p in ['/api/login','/api/characters/select','/api/inventory/enchant','/api/resync','/api/logout']])
check('59 raw SHA',len(rows)==59 and sha(rawp)==r['raw_sha256'])
entries={label:refined_entry_proof(rows,state) for label,state in [('fresh803',fresh),('recovery804',recovery)]}
# Report recovery proof uses a file offset and therefore only804 rows; compare by matching actual prefix.
check('fresh complete entry exact',entries['fresh803']==r['refined_fresh_raw'])
check('recovery complete entry exact',entries['recovery804']==r['refined_recovery_raw'])
proof=refined_enchant_proof(before,after,body,rows);check('original85 C4 85 full actual proof equal',proof==r['refined_enchant_proof'] and proof['model']==record['receipt']==after['world']['inventory_operation'])
check('actual opcode sequence', [q['data'][:2] for q in proof['raw']]==['85','c4','85'])
model=EquipmentEnchant(body['request_id'],body['material_slot'],body['expected_material'],body['target_slot'],body['expected_target']);pocket=deepcopy(before['world']['inventory']['pocket']);stages=[model.public()]
for row in proof['raw']:
 b=bytes.fromhex(row['data'])
 if b[0]==0x85:
  slot,item=inventory_delta(b)
  if item is None:pocket.pop(str(slot),None)
  else:pocket[str(slot)]=item
  model.observe(pocket,slot)
 else:model.observe_result(pocket,enchant_result(b))
 stages.append(model.public())
check('nonoptimistic threeproof stages', [q['status'] for q in stages]==['pending','pending','pending','confirmed'] and stages[-1]==record['receipt'])
check('source876ten tonine target201 option2level1 complete',after['world']['inventory']['pocket']['15']==dict(slot=15,item=876,count=9,option=0,option_level=0,duration=0,synergy=0,synergy_level=0) and after['world']['inventory']['pocket']['19']==dict(slot=19,item=201,count=1,option=2,option_level=1,duration=0,synergy=0,synergy_level=0))
check('GP unchanged4169082335',all(q['world']['player']['gold']==4169082335 for q in (fresh,before,after,reload,recovery,last)))
check('cancel zero sends',s['refined_enchant_cancel']['packet_counts']==s['refined_cancelled']['packet_counts'])
check('hardreload zero replay same exact receipt',reload['packet_counts']==after['packet_counts'] and reload['world']['inventory_operation']==after['world']['inventory_operation'])
a1=asset_observation(fresh,before,after,[record]);a2=asset_observation(fresh,after,reload,[record]);a3=asset_observation(fresh,reload,recovery,[record])
check('full protected assets through completed recovery accepted',a1['receipts']==a2['receipts']==a3['receipts']==['enchant'] and r['root_assets'][-1]['stage']=='recovered')
check('all8 pet120B exact803to804',set(fresh['world']['pets'])=={f'1:{i}' for i in range(8)} and all(fresh['world']['pets'][k]['record_hex']==recovery['world']['pets'][k]['record_hex']==last['world']['pets'][k]['record_hex'] for k in fresh['world']['pets']))
# Original capture proves the only later full protected projection difference.
diffs=[]
def diff(a,b,p=''):
 if type(a)!=type(b):diffs.append(dict(path=p,before=a,after=b));return
 if isinstance(a,dict):
  for k in sorted(a.keys()|b.keys()):
   if k not in a or k not in b:diffs.append(dict(path=p+'/'+k,before=a.get(k),after=b.get(k)))
   else:diff(a[k],b[k],p+'/'+k)
 elif isinstance(a,list):
  if a!=b:diffs.append(dict(path=p,before=a,after=b))
 elif a!=b:diffs.append(dict(path=p,before=a,after=b))
diff(assets(recovery['world']),assets(last['world']))
check('only protected difference effect29 slot14 removal',diffs==[dict(path='/player/effects',before=[{'kind':29,'slot':14}],after=[])])
tail=[q for q in rows if q['received_ms']>recovery['bridge_ms']];check('tail exactly80445 thenBC',len(tail)==2 and [q['data'][:2] for q in tail]==['45','bc'] and all(q['epoch']==804 for q in tail))
event=skill_effects(bytes.fromhex(tail[0]['data']));player=recovery['world']['player'];check('original45 actual owner effectend',event==dict(kind=3,entity=player['entity_id'],action=1,effects=[dict(skill=29,effect=14)]))
effect_state=apply_skill_effect_snapshot(reset_skill_effect_state(804,player['entity_id']),bytes([1,29,14]),epoch=804,entity=player['entity_id']);reduced=reduce_skill_effects(effect_state,event,epoch=804)
check('real reducer exactly failed skill_effects',reduced.public()==last['world']['skill_effects'])
bc=bytes.fromhex(tail[1]['data']);stats=list(struct.unpack_from('<14H',bc,2));points=int.from_bytes(bc[30:32],'little');budget=bc[32]
check('originalBC33 stats freepoints unchanged explicit budget7to5',len(bc)==33 and bc[1]==3 and stats==player['stats']==last['world']['player']['stats'] and points==player['free_points']==last['world']['player']['free_points'] and player['budget']==7 and budget==5==last['world']['player']['budget'])
replayed_world=deepcopy(recovery['world']);replayed_latest=deepcopy(recovery['latest'])
replayed_world['skill_effects']=reduced.public();replayed_world['player']['effects']=[{'kind':q['skill'],'slot':q['effect']} for q in reduced.public()['effects']]
replayed_world['player'].update(stats=stats,free_points=points,budget=budget,hp=stats[10],max_hp=stats[12])
for actor in replayed_latest:
 if actor['slot']==0:actor['budget']=budget
check('whole actual world and latest replay exactly45 BC nootherdiff',replayed_world==last['world'] and replayed_latest==last['latest'])
try:asset_observation(fresh,recovery,last,[record])
except AssertionError as e:check('original guard failure reproduced without relaxation',str(e)=='Protected asset list changed')
else:raise AssertionError('original guard failed to reject effect list')
check('posteffect target andsource preserved newentry',all(recovery['world']['inventory']['pocket'][k]==last['world']['inventory']['pocket'][k]==after['world']['inventory']['pocket'][k] for k in ('15','19')))
proof_auth=r['root_boundaries'][0]['proof'];check('one trusted804 recovery803 fullyclosed manager1',len(r['root_boundaries'])==1 and proof_auth['accepted'] is True and proof_auth['epoch']==804 and proof_auth['retry']==1 and proof_auth['extra_used'] is False and proof_auth['actual_closes']=={'803':dict(epoch=803,complete=True,roles=['login','manager','zone'])} and [q['result'] for q in proof_auth['manager_results']]==[1])
check('fresh recovery zero business send',{k:v for k,v in recovery['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1} and recovery['world']['inventory_operation'] is None)
check('normal805 completeattempt804',r['normal_close_verified'] is True and r['ended_offline'] is True and not r['root_action_required'] and not r['errors'] and end['epoch']==805 and end['retry']==1 and end['phase']=='offline' and end['world'] is None and end['pending'] is None and end['latest']==[] and not end['ready'] and not end['connected'] and end['transport']['zone_connections']==0 and end['transport']['last_close']==dict(epoch=804,complete=True,roles=['login','manager','zone']))
check('lastcapturedtail beforefailed no laterRX throughclose',tail[-1]['received_ms']<last['bridge_ms'] and last['packet_counts']==end['packet_counts'])
auth=r['authentication_boundaries'];check('initial803 slot0 currentauth',len(auth)==1 and auth[0]['context']['epoch']==803 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0 and r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707')
rtp=ROOT/'var/t1176-prepared02-runtime.json';lp=ROOT/'var/t1176-prepared02-lease-active.json';rt=read(rtp);lease=read(lp);dp=ROOT/'var/t1169-deployment01.json';dep=read(dp)
check('runtime lease source binding',sha(rtp)==r['root_runtime_sha256']==lease['runtime_sha256'] and sha(lp)==r['root_lease_sha256'] and rt['driver_source_sha256']==r['source_sha256'] and rt['execution_source_commit']==lease['source_commit']==r['source_commit'] and rt['deployment_sha256']==sha(dp))
check('574 execution files independently sameSHA',len(r['source_sha256'])==574 and all(sha(ROOT/n)==h for n,h in r['source_sha256'].items()))
check('loaded212 exact0e735beb gitobjects',dep['source_commit']=='0e735bebb7d0582b368fb73e17f9586eed5b03f7' and len(dep['source_sha256'])==212 and all(hashlib.sha256(subprocess.check_output(['git','show',dep['source_commit']+':'+n],cwd=ROOT)).hexdigest()==h for n,h in dep['source_sha256'].items()))
check('original report unchanged',sha(rp)==pin)
result=dict(status='verified_enchant_threeproof_original_flow_failed_after_effect_end',checks=checks,report_sha256=pin,raw_sha256=sha(rawp),raw_counts={str(e):dict(collections.Counter(q['data'][:2] for q in rows if q['epoch']==e)) for e in (803,804)},complete_entries=entries,actual_enchant=proof,model_stages=stages,asset_enchant=a1,asset_reload=a2,asset_recovery=a3,late_protected_diff=diffs,tail_packets=tail,parsed_effect_end=event,parsed_owner_BC=dict(stats=stats,free_points=points,budget_before=player['budget'],budget_after=budget),normal_close=dict(epoch=805,last_close=end['transport']['last_close']),execution_source_count=574,execution_commit=r['source_commit'],loaded_commit=dep['source_commit'],limitations=['Original report failed; no refined_before_close and existing save tool cannot directly accept.','876 application observed once; never replay, even though entire driver acceptance failed.','Original45 says effect-end, not duration or proven cause/relationship to enchant.','No broad asset-normalization relaxation; exact effect change is separately documented.','No selected SQL/save or global vital rollback closure; restored68 is entry observation only.','Missingplaywright earlier launch not inspected here; audit concerns actual report/raw and no additional business inferred.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_sha256','late_protected_diff','parsed_effect_end','parsed_owner_BC','normal_close')},ensure_ascii=False,indent=2));print('checks',len(checks))
