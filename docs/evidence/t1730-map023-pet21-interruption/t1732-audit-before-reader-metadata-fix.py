"""Root replay of actual948 accepted-prefix run; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1732';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1730-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1730-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if p.startswith(('tests/browser/','gateway/','var/t1729/')):
  assert sha(p)==h,p;verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 files=tf.getmembers();assert all(m.isfile()for m in files)and len(files)==len({m.name for m in files})
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in files}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed946','var/t1729/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1730/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
o=SimpleNamespace(assets=route_guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
paths={'summon':'/api/pets/summon','attack':'/api/attack','recall':'/api/pets/recall'}
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
prewrite_count=0;contexts=[];budgets=[]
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
 contexts.append(o.cycle_context);budgets.append(dict(cycle=ci,attacks=o.batch_budget.attacks,settled=o.batch_budget.settled,moves=o.batch_budget.moves,pending=o.batch_budget.pending,poisoned=o.batch_budget.poisoned,request_floor=o.cycle_context.request_floor,registered=sorted(o.cycle_context.registered),wounded023_growth=o.growth.wounded023_growth))
assert route.c.raw_equal(o.report['root_growth_checks'],r['root_growth_checks'])
assert route.c.raw_equal(o.report['root_settlement_checks'],r['root_settlement_checks'])
assert route.c.raw_equal(o.report['motion_http_registration'],r['motion_http_registration'])
assert route.c.raw_equal(o.report['cycle_checkpoints'],r['cycle_checkpoints'])
assert len(members)==617 and len(r['opaque_evidence_sha256'])==7
assert len(r['root_growth_checks'])==31 and prewrite_count==10 and len(r['motion_http_registration'])==5 and len(r['root_settlement_checks'])==1 and len(r['cycle_checkpoints'])==1
assert o.batch_budget.attacks==2 and o.batch_budget.settled==1 and o.batch_budget.pending is not None
failed=state('root_failed_current_candidate_unvalidated');polls=[x['state']for x in r['steps']if x['step']=='growth_cycle_1_attack_poll_candidate_unvalidated'];poll=polls[-1];accepted=polls[-2]
operation=r['growth_cycles'][1]['attack'];body=operation['body'];before=operation['before']
assert accepted['bridge_ms']==o.growth.previous['bridge_ms']==2378487930.010375
clock[0]=poll['bridge_ms']
try:hooks.check('attack_observation',before,poll,body)
except AssertionError as e:assert str(e)==r['failure']['message']=='Current monster identity required'
else:raise AssertionError('Original failed poll accepted')
assert body['target']=='4:162'and body['expected_target']==dict(resource=197,entry_generation=14)
assert poll['world']['entities'].get(body['target'])is None
# Exact raw/SSE and canonical lifecycle still available through failed poll, independently of settlement.
es=[deepcopy(e)for e in events if e['id']<=poll['last_event_id']]
o.growth._context(poll);raw,logical,es=o.growth._raw(poll,rows,es)
ga=o.growth_modules[0]
wire_poll=ga._wire_events(poll,es,logical,o.growth.initial['bridge_ms'])
motion_poll=o.motion.check('attack_observation',before,poll,body,rows,es)
assert motion_poll['full_motion_verified']is True
# Original raw owner/pet projections at final snapshot; no invented SSE.
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from player_growth import player_growth_notice
from copy import copy
from gameplay import attack_event
from collections import Counter
from owner_pet_positive_assets import _remote_monster_tail
logical_all=route.c.logical_rows(rows);last_prefix=route.c.logical_rows(route.c.prefix(failed,rows))
life=PetLifecycle(failed['epoch']);pet_updates=[]
for seq,row in enumerate(last_prefix,1):
 b=bytes.fromhex(row['data']);op=b[0]
 if op in(0x67,0x8f,0x53,0x8e)or op in(0xbc,0xbd,0xb6,0xb8)and b[1]<3:
  life.apply(b,failed['epoch'],seq)
  if row['received_ms']>accepted['bridge_ms']:pet_updates.append(dict(raw=row,pets=deepcopy(_rows(life.snapshot()['records']))))
assert route.c.raw_equal(_rows(life.snapshot()['records']),failed['world']['pets'])
print('ACCEPTED_PREFIX_OK',len(r['root_growth_checks']),prewrite_count,'FINAL_PET_LIFECYCLE_OK')
(D/'prefix-replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],settlements=o.report['root_settlement_checks'],registrations=o.report['motion_http_registration'],checkpoints=o.report['cycle_checkpoints'],failed_poll_wire=wire_poll,failed_poll_motion=motion_poll,postaccepted_pet_updates=pet_updates),indent=2)+'\n')
# Root extracted only the original bounded journal suffix after failed poll.
post=R/'var/t1730/post-failure-review';extended=json.loads((post/'growth-safe-events.json').read_text());collection=json.loads((post/'collection.json').read_text());boundary=json.loads((post/'growth_journal_boundary.json').read_text())
assert extended[:len(events)]==events and len(extended)==149 and len(events)==138 and extended[-1]['id']==failed['last_event_id']==5728
assert collection['original_report_sha256']==sha('var/t1730-growth01/report.json')and collection['original_events_sha256']==sha('var/t1730-growth01/growth-safe-events.json')and collection['synthetic_events']is False
assert route.c.raw_equal(collection['original_boundary'],r['growth_journal_boundary'])
with (R/boundary['journal']).open('rb')as f:
 f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256']
assert boundary['through_id']==5728 and boundary['epoch']==948 and not boundary['unknown']
# Full postfailure raw/SSE coverage and every current PetLifecycle/owner field remain independently observable.
o.growth._context(failed);raw_last,logical_last,es_last=o.growth._raw(failed,rows,extended)
wire_last=ga._wire_events(failed,es_last,logical_last,o.growth.initial['bridge_ms'])
motion_last=o.motion.check('attack_observation',before,failed,body,rows,es_last)
assert motion_last['full_motion_verified']is True
health_stop=ga.g.growth_health(o.growth.reference,failed,es_last)
assert health_stop=='pet_half_health_or_death_stop'
# Observation-only full-field projection from last accepted boundary. This is not settlement acceptance.
# _wire_events has already matched each owner/pet/gold mutation to exact original bytes.
protected={k:deepcopy(accepted['world'][k])for k in ga.g.FIELDS}
protected['pets']=ga.g.growth_pet_ledger(protected['pets'],failed,es_last,floor=accepted['last_event_id'],initial_revision=accepted['world']['pet_roster_revision'])
allowed=[]
for e in es_last:
 if e['id']<=accepted['last_event_id']:continue
 if e['type']=='player_growth':
  assert e.get('actor_kind')==3
  for k in ('experience','level','free_points','base_experience','next_experience','stats','hp','max_hp'):
   if k in e:protected['player'][k]=deepcopy(e[k])
  allowed.append(dict(id=e['id'],type=e['type'],received_ms=e['received_ms']))
 elif e['type']=='gold':
  protected['player']['gold']=e['gold'];allowed.append(dict(id=e['id'],type=e['type'],received_ms=e['received_ms']))
 elif e['type']in('player_stats','vitals','skills_state'):raise AssertionError('Unexpected owner mutation after accepted boundary')
assert route.c.raw_equal(protected,{k:failed['world'][k]for k in ga.g.FIELDS})
assert all(route.c.raw_equal(accepted['world'][k],failed['world'][k])for k in ga.g.GROWTH_EXTRA)
assert route.c.raw_equal(accepted['world']['initial_sections']['0x44'],failed['world']['initial_sections']['0x44'])
assert failed['world']['player']['experience']=='75039'and failed['world']['player']['gold']==10925871
pet=failed['world']['pets']['0:0'];assert(pet['level'],pet['experience'],pet['hp'],pet['stats'][11],pet['max_hp'],pet['stats'][13])==(21,'82869',75,17,196,60)
assert pet['next_experience']=='102368'
assert set(failed['world']['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}
# Event chronology: removed identity before later rewards/hit; no invented death.
second=[e for e in es_last if e['id']>before['last_event_id']]
removed=[e for e in second if e['type']=='entity_removed'and e['key']==body['target']]
deaths=[e for e in second if e['type']=='entity_state'and e['key']==body['target']and e['status']==1]
hits=[e for e in second if e['type']=='combat'and e['target']==body['target']]
assert len(removed)==1 and not deaths and len(hits)==1 and hits[0]['damage']==44
assert removed[0]['id']<hits[0]['id']and poll['bridge_ms']<hits[0]['received_ms']<failed['bridge_ms']
try:ga.growth.settlement_batch(failed,es_last,binding=o.growth.attack['binding'],floor=before['last_event_id'],initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'],map_id='023')
except AssertionError as e:later_settlement_rejection=str(e)
else:raise AssertionError('Removed second target unexpectedly has accepted batch')
# Tail is entirely external, with no post-snapshot owned MP packet.
tail=[x for x in rows if x['received_ms']>failed['bridge_ms']];assert len(tail)==4
entities=deepcopy(failed['world']['entities']);generation=failed['world']['entity_generation'];tailproof=[]
for row in tail:
 generation,proof=_remote_monster_tail(entities,generation,948,row);tailproof.append(proof)
assert all(x['data'][:2]in('78','6a')for x in tail)
t=r['terminal_state'];assert t['epoch']==949 and t['phase']=='offline'and t['world']is None and not t['ready']and not t['connected']and not t['latest']and t['pending']is None
assert t['transport']['last_close']==dict(epoch=948,complete=True,roles=['login','manager','zone'])and not t['transport']['zone_connections']and not t['transport']['handoffs']
assert r['status']=='failed'and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and not r['errors']and not r['root_action_required']
expected=['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout']
assert [q['path']for q in r['requests']]==expected and all(q['http_status']==200 for q in r['requests'])
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1,'zone:send:None':1}
counts=Counter(int(v['data'][:2],16)for v in logical_all);rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
gaps={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)};assert gaps=={0x65:1,0xce:1}
assert len(rows)==142
lease=json.loads((R/'var/t1730-lease01-active.json').read_text());runtime=json.loads((R/'var/t1730-runtime01.json').read_text())
assert sha('var/t1730-lease01-active.json')==r['root_lease_sha256']and sha('var/t1730-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1730/growth_root.py')==members['var/t1730/growth_root.py']
assert runtime['driver_source_sha256']==members and lease['runtime_sha256']==sha('var/t1730-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['before_offline_epoch']==947
from datetime import datetime
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=948,retry=fresh['retry'],last_close=lease['before_last_close'])and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
first=r['growth_cycles'][0];first_after=first['recall']['after']
assert first_after['world']['player']['experience']=='73739'and first_after['world']['pets']['1:1']['experience']=='81569'and first_after['world']['player']['gold']==10462181
assert fresh['world']['pets']['1:1']['hp']==182
assert collection['source_reader_sha256']==sha('var/t1730/collect_failed_events.py')
sources=['var/t1730-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1730/growth_root.py','var/t1729/reentry_assets.py','var/t1729/pins.json','var/t1730-lease01-active.json','var/t1730-runtime01.json','var/t1730/collect_failed_events.py']+['var/t1730/post-failure-review/'+n for n in('collection.json','growth-safe-events.json','growth_journal_boundary.json')]
result=dict(status='independent_actual948_failed_run_and_postfailure_assets_verified',original_status=r['status'],original_failure=r['failure'],source_sha256={p:sha(p)for p in sources},source_count=len(members),opaque_external_only=r['opaque_evidence_sha256'],raw_count=len(rows),logical_raw_count=len(logical_all),uncaptured_rx={hex(k):v for k,v in gaps.items()},strict_prior946_mapping_equal=True,route_proofs=4,growth_proofs=31,prewrites=10,http_registrations=5,settlements_accepted=1,checkpoints=1,first_complete_cycle=dict(owner_xp=[72439,73739],pet_xp=[80269,81569],gold=[9998491,10462181]),second_postfailure_observed_change=dict(owner_xp=[73739,75039],pet_xp=[81569,82869],gold=[10462181,10925871],settlement_accepted=False),shared_budget=dict(attacks=o.batch_budget.attacks,settled=o.batch_budget.settled,pending=o.batch_budget.pending,poisoned=o.batch_budget.poisoned),original_failure_reproduced=True,last_accepted_ms=accepted['bridge_ms'],failed_poll_ms=poll['bridge_ms'],final_snapshot_ms=failed['bridge_ms'],extended_safe_events=dict(original=138,total=149,through_id=5728,bounded_journal_sha_verified=True,synthetic=False),postfailure_full_owned_asset_observation_verified=True,postfailure_full_motion_verified=True,postfailure_full_raw_sse_lifecycle_verified=True,postfailure_settlement_accepted=False,postfailure_settlement_rejection=later_settlement_rejection,health_stop=health_stop,second_target=body,second_removed=removed,second_deaths=deaths,second_hits=hits,owner_xp=[fresh['world']['player']['experience'],failed['world']['player']['experience']],pet_xp=[fresh['world']['pets']['1:1']['experience'],pet['experience']],gold=[fresh['world']['player']['gold'],failed['world']['player']['gold']],final_active208=dict(level=21,hp=75,mp=17,max_hp=196,max_mp=60,experience='82869',next_experience='102368'),http_count=8,summons=2,attacks=2,recalls=1,moves=0,tail=tail,tailproof=tailproof,tail_owned_updates=False,full_world_after_tail_verified=False,offline_epoch=949,close_epoch=948,normal_close_verified=True,release_binding='root release pending at audit',latest_persistence_verified=False,global_vital_rollback_resolved=False)
(D/'replayed.json').write_text(json.dumps(dict(accepted=json.loads((D/'prefix-replayed.json').read_text()),postfailure_wire=wire_last,postfailure_motion=motion_last,postfailure_observed_owned_updates=allowed,protected_full_field_equal=True),indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('source_sha256','tailproof','original_failure','second_target','second_hits','second_removed')},ensure_ascii=False,indent=2))
