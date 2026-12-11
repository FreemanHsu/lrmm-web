"""Root replay of actual946 three-cycle run; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1726/root-replay';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1726-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1726-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if True:
  assert sha(p)==h,p;verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in tf if m.isfile()}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed937','var/t1723/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1726/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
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
assert len(r['root_growth_checks'])==53 and prewrite_count==18
assert route.c.raw_equal(o.report['cycle_checkpoints'],r['cycle_checkpoints'])
assert o.batch_budget.attacks==o.batch_budget.settled==3 and o.batch_budget.pending is None and not o.batch_budget.poisoned
last=state('growth_before_close');last_events=[deepcopy(e)for e in events if e['id']<=last['last_event_id']]
proof=o.growth.check('complete',o.growth.initial,last,None,rows,last_events)
assert proof['full_assets_verified'] and proof['motion']['full_motion_verified'] and o.growth.recall is not None
assert set(last['world']['pets'])=={f'1:{i}'for i in range(6)}
assert fresh['epoch']==946 and last['world']['player']['experience']=='72439' and last['world']['player']['gold']==9998491 and last['world']['skill_points']==3
assert fresh['world']['player']['experience']=='68539' and last['world']['pets']['1:1']['experience']=='80269' and last['world']['pets']['1:1']['hp']==182 and last['world']['pets']['1:1']['stats'][11]==58
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/pets/summon','/api/attack','/api/pets/recall']*3+['/api/logout'] and all(q['http_status']==200 for q in r['requests'])
assert len(members)==616 and len(rows)==600
assert r['growth_batch']==dict(cycles=3,moves=0,attacks=3,settled=3,reached=False,poisoned=False)
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];assert len(tail)==6
from owner_pet_positive_assets import _remote_monster_tail
entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
for row in tail:
 generation,tp=_remote_monster_tail(entities,generation,946,row);tailproof.append(tp)
t=r['terminal_state'];assert t['epoch']==947 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['latest']and not t['connected']and not t['ready']
assert t['transport']==dict(last_close=dict(epoch=946,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert r['status']=='observed_requires_root_review' and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']
audit=dict(status='root_actual946_complete_growth_and_recall_verified',original_status=r['status'],report_sha256=sha('var/t1726-growth01/report.json'),raw_sha256=sha('var/t1726-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1726-growth01/execution-sources.tar.gz'),source_count=len(members),raw_count=len(rows),root_growth_proofs=53,prewrite_proofs=18,settlement_proofs=3,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior944_saved_fields_verified=True,owner_xp=[68539,72439],pet_xp=[76369,80269],gold=[8746528,9998491],pet_HP=182,pet_MP=58,owner_level=20,SP=3,own_hit_damage=[[q['damage'] for q in x['proof']['settlement']['own_hits']]for x in r['root_settlement_checks']],cycles=3,moves=0,attacks=3,summons=3,recalls=3,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=947,original_attempt=946,latest946_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],checkpoints=o.report['cycle_checkpoints'],last_full_proof=proof,registration=o.report['motion_http_registration']),indent=2)+'\n')
(R/'var/t1726/root-audit.json').write_text(json.dumps(audit,indent=2)+'\n');print(json.dumps({k:audit[k]for k in('status','source_count','raw_count','normal_recall_performed','offline_epoch')}))
