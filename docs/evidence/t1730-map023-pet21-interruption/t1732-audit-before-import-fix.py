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
from owner_packets import player_growth_notice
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
