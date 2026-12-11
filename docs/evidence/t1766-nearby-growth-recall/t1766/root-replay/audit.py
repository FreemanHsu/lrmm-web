"""Root actual T1766 recorded-prefix replay; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1766/root-replay';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1766-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
assert r['status']!='running'and 'terminal_state'in r,'Final original report required'
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1766-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if True:
  assert sha(p)==h,p;verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 files=tf.getmembers();assert all(m.isfile()for m in files)and len(files)==len({m.name for m in files})
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in files}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed952','var/t1766/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
moves=[]
for item in r['root_asset_checks']:
 p=item['proof']
 if p.get('kind')=='ordinary_route72':
  actual=route_guard.accept_move(item['state'],p['body'],r['requests'],rows,p['geometry']);moves.append(actual)
 else:actual=route_guard.observe(item['state'],rows)
 assert route.c.raw_equal(actual,p)
assert route.c.raw_equal(moves,r['route_proofs'])and len(moves)==len(r['dispatch_moves'])==2
assert len(r['move_prewrite_checks'])==4
for i,d in enumerate(r['dispatch_moves']):
 assert d['budget_moves']==i+1 and d['final_gate']is False and route.c.raw_equal(d['body'],moves[i]['body'])
 for q in r['move_prewrite_checks'][2*i:2*i+2]:
  route.intent(q['before'],q['body'],q['geometry'],allow_terminal_interior=True);assert route.c.raw_equal(q['body'],d['body'])
 assert route.c.raw_equal(r['move_prewrite_checks'][2*i+1]['before'],d['before'])

clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1766/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
o=SimpleNamespace(assets=route_guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:4]),'growth_cycles':[]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
for d in r['dispatch_moves']:o.batch_budget.reserve_move(d['before']['bridge_ms'])
paths={'summon':'/api/pets/summon','attack':'/api/attack','recall':'/api/pets/recall'}
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
prewrite_count=0;contexts=[];budgets=[]
for ops in r['growth_cycles']:
 for k in ('summon','attack','recall'):
  for st in ('before','after'):
   if st in ops.get(k,{}):v=ops[k][st];states[v['bridge_ms']]=v
 for item in ops.get('passive_recovery_observations',[]):v=item['state'];states[v['bridge_ms']]=v
for ci,ops in enumerate(r['growth_cycles']):
 initial=state(f'growth_cycle_{ci}_fresh_candidate_unvalidated');o.report['growth_cycles'].append({})
 hooks=ns['growth_hooks'](o,initial,cycle_index=ci);o.hooks=hooks
 timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])if x['cycle_index']==ci]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])if x['cycle_index']==ci];timeline.sort(key=lambda x:x[:3]);seen=set()
 for t,_,i,kind,item in timeline:
  clock[0]=t
  if kind=='prewrite':
   proof=o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events)
   assert route.c.raw_equal(proof,item['proof']);prewrite_count+=1;continue
  stage=item['stage'];after=states[t];body=None;before=states[item['proof']['motion']['before_ms']]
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
 contexts.append(o.cycle_context);budgets.append(dict(cycle=ci,attacks=o.batch_budget.attacks,settled=o.batch_budget.settled,moves=o.batch_budget.moves,pending=o.batch_budget.pending,poisoned=o.batch_budget.poisoned,request_floor=o.cycle_context.request_floor,registered=sorted(o.cycle_context.registered),wounded023_growth=o.growth.wounded023_growth))
assert route.c.raw_equal(o.report['root_growth_checks'],r['root_growth_checks'])
assert route.c.raw_equal(o.report.get('root_settlement_checks',[]),r.get('root_settlement_checks',[]))
assert route.c.raw_equal(o.report['motion_http_registration'],r['motion_http_registration'])
assert route.c.raw_equal(o.report.get('cycle_checkpoints',[]),r.get('cycle_checkpoints',[]))

(D/'recorded-replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report.get('root_settlement_checks',[]),registration=o.report['motion_http_registration'],checkpoints=o.report.get('cycle_checkpoints',[]),budgets=budgets),indent=2)+'\n')
print(json.dumps(dict(recorded_proofs=len(r['root_growth_checks']),prewrite_count=prewrite_count,original_status=r['status'],sources=len(members),raw=len(rows),recorded_prefix_only=True)))
from collections import Counter
from dye807_assets import command_writes
from owner_pet_positive_assets import _remote_monster_tail
same=route.c.raw_equal;last=state('growth_before_close');w=last['world'];terminal=r['terminal_state']
assert r['status']=='observed_requires_root_review'and not r.get('failure')and not r['errors']and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert last['epoch']==fresh['epoch']==972 and len(rows)==323 and len(members)==615
assert len(r['growth_cycles'])==2 and [q['attack_count']for q in r['growth_cycles']]==[1,0]and all(q['status']=='business_segment_observed'and q['candidate_max_distance']==8 for q in r['growth_cycles'])
assert r['growth_cycles'][1]['no_current_reachable_target']is True and all(not q['diagnostic']['candidates']for q in r['growth_cycles'][1]['candidate_wait'])
assert r['growth_batch']==dict(cycles=2,moves=2,attacks=1,settled=1,reached=False,poisoned=False)
assert prewrite_count==10 and len(r['root_growth_checks'])==30 and len(r['root_settlement_checks'])==1 and len(r['cycle_checkpoints'])==1
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/move','/api/move','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert o.batch_budget.attacks==o.batch_budget.settled==1 and o.batch_budget.moves==2 and o.batch_budget.pending is None and not o.batch_budget.poisoned
proof=o.growth.check('complete',o.growth.initial,last,None,rows,[e for e in events if e['id']<=last['last_event_id']]);assert proof['full_assets_verified']and proof['motion']['full_motion_verified']and o.growth.recall is not None and o.growth.attack is None
assert w['player']['level']==21 and w['player']['experience']=='85439'and w['player']['gold']==14542653 and w['skill_points']==4
assert set(w['pets'])=={f'1:{i}'for i in range(6)}and w['pets']['1:1']['experience']=='93269'and w['pets']['1:1']['stats'][10:14]==[196,60,196,60]
assert last['latest'][0]['target']==[196,135]and w['player']['cell']==[187,130]
assert len(r['attack_geometry_candidates'])==2
for item,actual in zip(r['attack_geometry_candidates'],[q for q in r['business_prewrite_checks']if q['kind']=='attack']):
 assert all(same(item[k],actual[k])for k in('cycle_index','dispatch','before','body'))and same(item['diagnostic'],actual['geometry'])
 d=item['diagnostic'];assert len(d['candidates'])==1 and all(not q['action']and not q['route']and q['segment']is None for q in d['actors'])
 assert all(0<=v<=8 for v in d['candidates'][0]['distances'])and len(d['candidates'][0]['distances'])==4
boundary=r['growth_journal_boundary'];assert boundary['epoch']==972 and boundary['through_id']==last['last_event_id']and not boundary['unknown']and boundary['offset']==r['authentication_journal_offset']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256'];indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==972 and e.get('id',0)<=last['last_event_id']}
for e in events:assert same(e,indexed[e['id']])
root=module('actual972_root','var/t1766/growth_root.py');nav=[e for e in indexed.values()if e['type']in('request','attack_stopped')]
navproof=root.nav_events.validate_navigation_prefix(r['navigation_boundary'],nav,r['dispatch_moves'],r['route_proofs'],r['requests'],rows,max_moves=4);assert same(navproof,r['growth_navigation_boundary'])
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,972,row);tailproof.append(pf)
assert terminal['epoch']==973 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=972,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:114':2,'zone:send:141':2,'zone:send:122':1,'zone:send:140':2}
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1766-lease01-active.json').read_text());runtime=json.loads((R/'var/t1766-runtime01.json').read_text());assert sha('var/t1766-lease01-active.json')==r['root_lease_sha256']and sha('var/t1766-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1766/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual972_bounded_growth_and_no_target_recall_verified',original_status=r['status'],report_sha256=sha('var/t1766-growth01/report.json'),raw_sha256=sha('var/t1766-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1766-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),root_growth_proofs=30,prewrite_proofs=10,settlement_proofs=1,checkpoints=1,http_count=10,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,complete_six_pockets=True,prior970_saved_fields_verified=True,owner_xp=[84139,85439],pet_xp=[91969,93269],gold=[14032594,14542653],pet_HP=196,pet_MP=60,owner_level=21,SP=4,cycles=2,moves=2,attacks=1,summons=2,recalls=2,geometry_samples=2,candidate_max_distance=8,last_cycle_no_current_reachable_target=True,navigation=navproof,last75=moves[-1]['raw75'],expected_saved_cell=[196,135],server_arrival_verified=False,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=973,original_attempt=972,latest972_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],checkpoints=o.report['cycle_checkpoints'],registration=o.report['motion_http_registration'],last_full_proof=proof,route_checks=r['root_asset_checks'],moves=moves,navigation=navproof),indent=2)+'\n');(R/'var/t1766/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','moves','attacks','owner_xp','pet_xp','gold','offline_epoch')}))
