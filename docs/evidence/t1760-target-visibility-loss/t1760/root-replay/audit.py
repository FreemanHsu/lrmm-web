"""Root actual T1760 recorded-prefix replay; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1760/root-replay';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1760-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
assert r['status']!='running'and 'terminal_state'in r,'Final original report required'
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1760-growth01/packets.ndjson')==r['raw_sha256']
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
ref=module('fixed952','var/t1759/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1760/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
o=SimpleNamespace(assets=route_guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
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
# Root full captured-asset/motion review; never accepts or retries second attack.
import fireball_growth_assets as ga
from owner_pet_positive_assets import _remote_monster_tail
from dye807_assets import command_writes
from protocol import decode_update
from collections import Counter
same=route.c.raw_equal
post=R/'var/t1760/post-failure-review';extended=json.loads((post/'growth-safe-events.json').read_text());collection=json.loads((post/'collection.json').read_text());boundary=json.loads((post/'growth_journal_boundary.json').read_text())
last=state('root_failed_current_candidate_unvalidated');before=r['growth_cycles'][1]['attack']['before'];w=last['world'];t=r['terminal_state']
assert last['epoch']==966 and last['last_event_id']==531 and len(rows)==349 and len(members)==615 and len(r['opaque_evidence_sha256'])==1
assert extended[:len(events)]==events and len(extended)==358 and len(events)==356
assert collection['original_report_sha256']==sha('var/t1760-growth01/report.json')and collection['original_events_sha256']==sha('var/t1760-growth01/growth-safe-events.json')and collection['synthetic_events']is False
assert not boundary['unknown']and boundary['through_id']==last['last_event_id']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256']
indexed={e['id']:e for e in map(json.loads,data.splitlines())if e.get('epoch')==966}
for e in extended:assert same(e,indexed[e['id']])
assert r['status']=='failed'and r['failure']['type']=='AssertionError'and r['failure']['message']=='Current monster identity required'and not r['errors']
assert all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert command_writes(last)==command_writes(t)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1}
assert prewrite_count==10 and len(r['root_growth_checks'])==22 and len(r['root_settlement_checks'])==1 and len(r['cycle_checkpoints'])==1
assert len(r['growth_cycles'])==2 and r['growth_cycles'][0]['status']=='business_segment_observed'and r['growth_cycles'][1]['status']=='failed_no_retry'
raw,logical,es=o.growth._raw(last,rows,extended);o.growth._context(last)
wire=ga._wire_events(last,es,logical,o.growth.initial['bridge_ms']);health=ga._health(o.growth.initial,last,logical)
assert same({k:before['world'][k]for k in ga.g.FIELDS},{k:w[k]for k in ga.g.FIELDS})
assert all(same(before['world'][k],w[k])for k in ga.g.GROWTH_EXTRA)and same(before['world']['initial_sections']['0x44'],w['initial_sections']['0x44'])
assert same(before['world']['pet_operation'],w['pet_operation'])and same(before['world']['combat'],w['combat'])
assert ga.g.growth_health(o.growth.reference,last,es)is None
ops=r['growth_cycles'][1]['attack'];body=ops['body'];key=body['target'];assert key=='4:175'and body['expected_target']==dict(resource=197,entry_generation=15)
suffix=[q for q in rows if q['received_ms']>before['bridge_ms']]
assert all(int(q['data'][:2],16)in(0x6a,0x6b,0x6c,0x6d,0x78,0x76)for q in suffix)
removed=[e for e in es if e['id']>before['last_event_id']and e['type']=='entity_removed'and e['key']==key];assert len(removed)==1 and key not in w['entities']
assert not any(e['id']>before['last_event_id']and e['type']in('combat','player_growth','gold','entity_state','owner_pets')for e in es)
d=next(v for v in r['dispatch_business']if v['cycle_index']==1 and v['kind']=='attack');q=next(q for q in r['requests']if q['path']=='/api/attack'and same(q['body'],d['body']))
assert same(d['body'],ops['body'])and ops['reply']['sent']is True
assert 'attack'in o.motion._registered # Original successful pre-removal poll already registered this real HTTP.
registration=deepcopy(r['motion_http_registration'][-1])
assert same(registration,o.report['motion_http_registration'][-1])
motion=o.motion.check('attack_observation',before,last,body,rows,es)
assert motion['full_motion_verified']and o.growth.recall is None and o.batch_budget.pending is not None
assert w['player']['level']==21 and w['player']['experience']=='84139'and w['player']['gold']==14032594 and w['skill_points']==4
assert set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}and w['pets']['0:0']['experience']=='91969'and w['pets']['0:0']['stats'][10:14]==[196,60,196,60]
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];assert [q['data'][:2]for q in tail]==['78','76']
entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:
 if row['data'].startswith('76'):
  update=decode_update(bytes.fromhex(row['data']));assert update['slot']==1 and update['cell']==[184,122]and update['target']==[180,118]
  actual=[e for e in indexed.values()if e.get('type')=='wire_update'and e.get('received_ms')==row['received_ms']]
  assert len(actual)==1 and actual[0]['id']>last['last_event_id']and actual[0]['epoch']==966 and actual[0]['generation']==w['pets']['0:0']['generation']
  assert all(same(actual[0][k],v)for k,v in update.items())
  tailproof.append(dict(kind='actual_owned_motion_after_final_snapshot',raw=row,decoded=update,event=actual[0],assets_changed=False,full_world_reconstructed=False))
 else:generation,pf=_remote_monster_tail(entities,generation,966,row);tailproof.append(pf)
assert t['epoch']==967 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and not t['ready']and not t['connected']and t['transport']==dict(last_close=dict(epoch=966,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1760-lease01-active.json').read_text());runtime=json.loads((R/'var/t1760-runtime01.json').read_text());assert sha('var/t1760-lease01-active.json')==r['root_lease_sha256']and sha('var/t1760-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1760/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual966_one_growth_then_target_visibility_loss_verified',original_status='failed',report_sha256=sha('var/t1760-growth01/report.json'),raw_sha256=sha('var/t1760-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1760-growth01/execution-sources.tar.gz'),source_count=len(members),opaque_count=1,raw_count=len(rows),recorded_proofs=22,prewrite_proofs=10,settlement_proofs=1,checkpoints=1,http_count=8,full_assets_verified=True,full_motion_verified=True,full_motion_scope='through original final snapshot; later owned76 separately decoded, no reconstructed world',prior964_saved_fields_verified=True,normal_recall_count=1,complete_six_pockets=False,second_attack_sent=True,second_target_visibility_lost=True,second_damage_or_reward_observed=False,second_cycle_accepted=False,unresolved_budget_not_reused=True,owner_XP=84139,pet_XP=91969,GP=14032594,owner_level=21,SP=4,pet_HP=196,pet_MP=60,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,tail_contains_owned_motion=True,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=967,original_attempt=966,latest966_persistence_verified=False,global_vital_rollback_resolved=False,historical961_missing_BA_preserved=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'postfailure-replayed.json').write_text(json.dumps(dict(wire=wire,health=health,motion=motion,registration=registration,protected_assets_unchanged_after_second_attack=True,removed=removed,tail=tailproof),indent=2)+'\n');(R/'var/t1760/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','source_count','raw_count','owner_level','SP','GP','offline_epoch')}))
