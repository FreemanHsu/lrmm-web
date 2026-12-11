"""Root replay of actual944 one-cycle run; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1721';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1718-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1718-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if p.startswith(('tests/browser/','gateway/','var/t1717/')):
  assert sha(p)==h,p;verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 files=tf.getmembers();assert all(m.isfile()for m in files)and len(files)==len({m.name for m in files})
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in files}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed942','var/t1717/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1718/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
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
from owner_pet_positive_assets import _remote_monster_tail
from gameplay import attack_event
assert len(r['root_asset_checks'])==4 and len(r['root_growth_checks'])==19 and prewrite_count==6
assert len(r['growth_cycles'])==1 and len(r['dispatch_business'])==3
assert o.batch_budget.attacks==o.batch_budget.settled==1 and o.batch_budget.pending is None and not o.batch_budget.poisoned and not o.batch_budget.reached and o.batch_budget.moves==0
assert r['growth_batch']==dict(cycles=1,moves=0,attacks=1,settled=1,reached=False,poisoned=False,stop_reason='checkpoint_not_full_health_or_mp')
last=state('growth_before_close');a=state('growth_cycle_0_fresh_candidate_unvalidated')
p0=a['world']['player'];p1=last['world']['player'];pet0=a['world']['pets']['1:1'];pet1=last['world']['pets']['1:1']
assert(p0['experience'],p1['experience'],pet0['experience'],pet1['experience'])==('67239','68539','75069','76369')
assert(p0['gold'],p1['gold'])==(8375576,8746528)and p0['stats']==p1['stats']
assert pet0['hp']==182 and pet1['hp']==177 and pet1['max_hp']==182 and pet1['stats'][11]==pet1['stats'][13]==58
assert p0['level']==p1['level']==pet0['level']==pet1['level']==20 and a['world']['skill_points']==last['world']['skill_points']==3
assert o.growth.recall is not None and o.growth.attack is not None and o.growth.summon is not None
assert set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and len(last['latest'])==1
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']==dict(epoch=944,selection_id=17,slot=2,name='1707120702')
assert r['growth_cycles'][0]['attack']['body']==dict(epoch=944,target='4:166',expected_target=dict(resource=197,entry_generation=5),actor=0,generation=7)
assert r['approach_moves']==0 and not r.get('dispatch_moves')
batch=r['root_settlement_checks'][0]['proof']['settlement'];assert [v['damage']for v in batch['own_hits']]==[44,36]and batch['complete']is True and batch['death']['key']=='4:166'
combat=[dict(raw=x,decoded=attack_event(bytes.fromhex(x['data']),p0['entity_id']))for x in rows if x['data'][:2]in('7b','7c')]
logical=route.c.logical_rows(rows);counts=Counter(int(v['data'][:2],16)for v in logical)
assert len(rows)==86 and len(members)==619
assert [q['data']for q in logical if q['data'].startswith('b6')]==['b603bb0b010000000000','b600512a010000000000']
be=[q for q in logical if q['data'].startswith('be')];assert len(be)==1 and len(bytes.fromhex(be[0]['data']))==5 and int.from_bytes(bytes.fromhex(be[0]['data'])[1:],'little')==8746528
# Closed original current combat/vital history, no mask of the -5HP observed result.
health=o.report['root_growth_checks'][-1]['proof']['health_history']
pet_bd=[x for x in logical if x['data'].startswith('bd000a')];assert [int.from_bytes(bytes.fromhex(x['data'])[3:],'little')for x in pet_bd]==[173,175,177]
assert [x['decoded']['damage']for x in combat if x['decoded']['opcode']==0x7c]==[1]
tail=[x for x in rows if x['received_ms']>last['bridge_ms']];assert len(tail)==3 and all(x['data'].startswith('78')for x in tail)
entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
for row in tail:
 generation,proof=_remote_monster_tail(entities,generation,944,row);assert proof['kind']=='remote_monster_motion';tailproof.append(proof)
t=r['terminal_state'];assert t['epoch']==945 and t['phase']=='offline'and t['world']is None and not t['ready']and not t['connected']and not t['latest']and t['pending']is None
assert t['transport']==dict(last_close=dict(epoch=944,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert r['status']=='observed_requires_root_review'and all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']and not r['root_action_required']and 'failure'not in r
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':1,'zone:send:122':1,'zone:send:140':1}
rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
missing={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}
assert missing=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1718-lease01-active.json').read_text());runtime=json.loads((R/'var/t1718-runtime01.json').read_text())
assert sha('var/t1718-lease01-active.json')==r['root_lease_sha256']and sha('var/t1718-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1718/growth_root.py')==r['source_sha256']['var/t1718/growth_root.py']
assert runtime['driver_source_sha256']==r['source_sha256']and lease['runtime_sha256']==sha('var/t1718-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['before_offline_epoch']==943
assert lease['before_last_close']==dict(epoch=942,complete=True,roles=['login','manager','zone'])
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<=datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=944,retry=fresh['retry'],last_close=lease['before_last_close'])and auth[0]['selection_id']==17 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
sources=['var/t1718-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1718/growth_root.py','var/t1717/reentry_assets.py','var/t1717/pins.json','var/t1718-lease01-active.json','var/t1718-runtime01.json']
result=dict(status='independent_actual944_growth_settlement_recall_verified',original_status=r['status'],source_sha256={p:sha(p)for p in sources},source_member_count=len(members),current_reducer_files_verified=len(verified),opaque_evidence_external_only=r['opaque_evidence_sha256'],raw_count=len(rows),logical_rows=len(logical),uncaptured_rx={hex(k):v for k,v in missing.items()},raw_opcode_counts={hex(k):v for k,v in sorted(counts.items())},fresh_mapping_equal=True,prior_epoch=942,fresh_epoch=944,root_route_proofs=4,root_growth_proofs=19,prewrite_proofs=6,settlement_proofs=1,actual_http_registrations=3,actual_http_count=6,moves=0,summons=1,attacks=1,recalls=1,cycle_count=1,stop_reason=r['growth_batch']['stop_reason'],shared_budget=dict(attacks=o.batch_budget.attacks,settled=o.batch_budget.settled,pending=o.batch_budget.pending,poisoned=o.batch_budget.poisoned,moves=o.batch_budget.moves),own_hit_damage=[44,36],target='4:166',target_resource=197,target_generation=5,owner_xp=[67239,68539],pet_xp=[75069,76369],gold=[8375576,8746528],pet_hp=[182,177],pet_mp=58,health_history=health,pet_hp_authoritative_bd=pet_bd,combat=combat,display_damage_not_used_to_derive_hp=True,final_six_pockets=True,last_full_asset_motion_replayed=True,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,offline_epoch=945,close_epoch=944,normal_close_verified=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],release_binding='pending root record',persistence_scope='strict942 to944 fresh only; current944 end persistence untested',global_vital_rollback_resolved=False)
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,root_growth_checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],registration=o.report['motion_http_registration']),ensure_ascii=False,indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('source_sha256','combat','health_history')},ensure_ascii=False,indent=2))
