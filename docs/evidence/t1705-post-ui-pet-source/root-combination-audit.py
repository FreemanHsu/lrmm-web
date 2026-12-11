"""Root replay of actual939 one-cycle run; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1705/root-combination';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1703-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1703-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if p!='tests/browser/fireball_growth_once.py':
  assert sha(p)==h,p;verified.append(p)
 else:
  assert sha(p)=='2f2c443a4b6f74d6433f61d5550aa02b5678d559f164bb19089baad639e30b5e';verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in tf if m.isfile()}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed937','var/t1702/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1703/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
o=SimpleNamespace(assets=route_guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
paths={'summon':'/api/pets/summon','attack':'/api/attack','recall':'/api/pets/recall'}
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
prewrite_count=0
for ci,ops in enumerate(r['growth_cycles']):
 initial=state(f'growth_cycle_{ci}_fresh_candidate_unvalidated');o.report['growth_cycles'].append({})
 hooks=ns['growth_hooks'](o,initial,cycle_index=ci);o.hooks=hooks
 timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])if x['cycle_index']==ci]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])if x['cycle_index']==ci];timeline.sort(key=lambda x:x[:3]);seen=set()
 for t,_,i,kind,item in timeline:
  clock[0]=t
  if kind=='prewrite':
   proof=o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events)
   assert route.c.raw_equal(proof,item['proof']);prewrite_count+=1;continue
  stage=item['stage'];after=states[t];body=None;before=after
  if stage in('fresh','complete'):before=initial
  elif stage=='before_recall':
   before=after;body=dict(epoch=after['epoch'],active_slot=0,expected_source=deepcopy(after['world']['pets']['0:0']))
  elif stage in('summon','before_summon','recall'):
   which='summon'if 'summon'in stage else'recall';before=ops[which]['before'];body=deepcopy(ops[which]['body'])
   if stage.startswith('before_'):body.pop('request_id',None)
  elif stage in('before_attack','attack_observation','settled'):before=ops['attack']['before'];body=ops['attack']['body']
  phase='attack'if stage=='attack_observation'else stage if stage in('summon','recall')else None
  if phase and phase not in seen:
   d=deepcopy(next(x for x in r['dispatch_business']if x['kind']==phase and x['cycle_index']==ci))
   q=deepcopy(next(x for x in r['requests']if x['path']==paths[phase]and route.c.raw_equal(x['body'],d['body'])))
   o.report.setdefault('dispatch_business',[]).append(d);o.report['requests'].append(q);o.report['growth_cycles'][ci][phase]=deepcopy(ops[phase]);seen.add(phase)
  if stage=='settled':hooks.settle(before,after,body,rows,[deepcopy(e)for e in events if e['id']<=after['last_event_id']])
  hooks.check(stage,before,after,body)
 o.report['growth_cycles'][ci].update(status=ops['status'],attack_count=ops['attack_count'])
assert route.c.raw_equal(o.report['root_growth_checks'],r['root_growth_checks'])
assert route.c.raw_equal(o.report['root_settlement_checks'],r['root_settlement_checks'])
assert route.c.raw_equal(o.report['motion_http_registration'],r['motion_http_registration'])
from collections import Counter
from datetime import datetime
assert len(r['root_growth_checks'])==17 and prewrite_count==4
assert o.batch_budget.attacks==o.batch_budget.settled==1 and o.batch_budget.pending is None and not o.batch_budget.poisoned
last=state('root_failed_current_candidate_unvalidated');before_recall=state('growth_cycle_0_before_recall_candidate_unvalidated')
last_events=[deepcopy(e)for e in events if e['id']<=last['last_event_id']]
last_proof=o.growth.check('recall_eligibility',last,last,None,rows,last_events)
assert last_proof['full_assets_verified']is True and last_proof['motion']['full_motion_verified']is True
assert before_recall['world']['pets']['0:0']['hp']==178 and last['world']['pets']['0:0']['hp']==180
stale=dict(epoch=939,active_slot=0,expected_source=deepcopy(before_recall['world']['pets']['0:0']))
try:o.growth.prewrite('recall',last,stale,rows,last_events)
except AssertionError as e:assert str(e)==r['failure']['message']=='Current full pet prewrite selection differs'
else:raise AssertionError('Old complete source accepted')
window=[v for v in rows if before_recall['bridge_ms']<v['received_ms']<=last['bridge_ms']and v['data'].startswith('bd')]
assert len(window)==1 and window[0]['data']=='bd000ab400'
assert not any(q['path']=='/api/pets/recall'for q in r['requests'])and o.growth.recall is None
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']==dict(epoch=939,selection_id=15,slot=2,name='1707120702')
assert r['requests'][3]['body']==dict(epoch=939,target='4:170',expected_target=dict(resource=197,entry_generation=1),actor=0,generation=7)
assert r['approach_moves']==0 and not r.get('dispatch_moves')
batch=r['root_settlement_checks'][0]['proof']['settlement'];assert [v['damage']for v in batch['own_hits']]==[42,48]and batch['complete']is True and batch['death']['key']=='4:170'
assert int(fresh['world']['player']['experience'])==65939 and int(last['world']['player']['experience'])==67239
assert int(fresh['world']['pets']['1:1']['experience'])==73769 and int(last['world']['pets']['0:0']['experience'])==75069
assert fresh['world']['player']['gold']==8004624 and last['world']['player']['gold']==8375576
assert last['world']['pets']['0:0']['stats'][11]==58 and last['world']['pets']['0:0']['resource']==208
assert set(last['world']['pets'])=={'1:0','1:2','1:3','1:4','1:5','0:0'}
logical=route.c.logical_rows(rows);counts=Counter(int(v['data'][:2],16)for v in logical)
assert len(rows)==77 and len(members)==615
assert [q['data']for q in logical if q['data'].startswith('b6')]==['b603a706010000000000','b6003d25010000000000']
assert [q['data']for q in logical if q['data'].startswith('be')]==['be18cd7f00']
tail=[x for x in rows if x['received_ms']>last['bridge_ms']];assert len(tail)==1 and tail[0]['data']=='78a58002b69db69dc8e11b20'
visibility=route.old.remote_visibility(939,rows);assert tail[0]in visibility['proved78']
t=r['terminal_state'];assert t['epoch']==940 and t['phase']=='offline'and t['world']is None and not t['ready']and not t['connected']and not t['latest']and t['pending']is None
assert t['transport']==dict(last_close=dict(epoch=939,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']and not r['root_action_required']
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':1,'zone:send:122':1}
rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
missing={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}
assert missing=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1703-lease01-active.json').read_text());runtime=json.loads((R/'var/t1703-runtime01.json').read_text())
assert sha('var/t1703-lease01-active.json')==r['root_lease_sha256']and sha('var/t1703-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1703/growth_root.py')==r['source_sha256']['var/t1703/growth_root.py']
assert runtime['driver_source_sha256']==r['source_sha256']and lease['runtime_sha256']==sha('var/t1703-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['before_offline_epoch']==938
assert lease['before_last_close']==dict(epoch=937,complete=True,roles=['login','manager','zone'])
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<=datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=939,retry=fresh['retry'],last_close=lease['before_last_close'])and auth[0]['selection_id']==15 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
sources=['var/t1703-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1703/growth_root.py','var/t1702/reentry_assets.py','var/t1702/pins.json','var/t1703-lease01-active.json','var/t1703-runtime01.json']
result=dict(status='root_actual939_growth_settlement_and_unsent_recall_verified',original_status=r['status'],failure=r['failure'],source_sha256={p:sha(p)for p in sources},source_member_count=len(members),current_reducer_files_verified=len(verified),opaque_evidence_external_only=r['opaque_evidence_sha256'],raw_count=len(rows),logical_rows=len(logical),uncaptured_rx={hex(k):v for k,v in missing.items()},raw_opcode_counts={hex(k):v for k,v in sorted(counts.items())},fresh_mapping_equal=True,initial_route_proofs=4,root_growth_proofs=17,prewrite_proofs=4,settlement_proofs=1,actual_http_count=5,moves=0,summons=1,attacks=1,recalls=0,own_hit_damage=[42,48],target='4:170',target_resource=197,target_generation=1,owner_xp=[65939,67239],pet_xp=[73769,75069],gold=[8004624,8375576],original_recall_before_hp=178,actual_natural_hp_packet=window[0],last_active_pet_hp=180,last_active_pet_mp=58,failed_arm_state_independently_saved=False,stale_source_rejection_reproduced_on_actual_last=True,active208_remains=True,last_full_asset_motion_replayed=True,tail=tail,tail_owned_assets_changed=False,full_world_after_tail_verified=False,offline_epoch=940,close_epoch=939,normal_close_verified=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],release_binding='pending root record',persistence_verified=False,global_vital_rollback_resolved=False)
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,root_growth_checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],last_full_proof=last_proof),ensure_ascii=False,indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('source_sha256','failure')},ensure_ascii=False,indent=2))

current_body=dict(epoch=939,active_slot=0,expected_source=deepcopy(last['world']['pets']['0:0']))
proof=o.growth.check('before_recall',last,last,current_body,rows,last_events)
arm=o.growth.prewrite('recall',last,current_body,rows,last_events)
assert proof['full_assets_verified'] and arm['full_assets_verified'] and proof['motion']['full_motion_verified'] and arm['motion']['full_motion_verified']
(D/'post-ui-full-guard.json').write_text(json.dumps(dict(status='actual939_full_guard_accepts_complete_post_BD_source_offline',actual_recall=False,proof=proof,arm=arm),indent=2)+'\n')
