"""Root actual T1771 recorded-prefix replay; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1790/root-replay';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1790-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
assert r['status']!='running'and 'terminal_state'in r,'Final original report required'
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1790-growth01/packets.ndjson')==r['raw_sha256']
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
ref=module('fixed952','var/t1790/reentry_assets.py')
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
assert route.c.raw_equal(moves,r.get('route_proofs',[]))and len(moves)==len(r.get('dispatch_moves',[]))==0
assert len(r.get('move_prewrite_checks',[]))==0
for i,d in enumerate(r.get('dispatch_moves',[])):
 assert d['budget_moves']==i+1 and d['final_gate']is False and route.c.raw_equal(d['body'],moves[i]['body'])
 for q in r['move_prewrite_checks'][2*i:2*i+2]:
  route.intent(q['before'],q['body'],q['geometry'],allow_terminal_interior=True);assert route.c.raw_equal(q['body'],d['body'])
 assert route.c.raw_equal(r['move_prewrite_checks'][2*i+1]['before'],d['before'])

clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1790/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
o=SimpleNamespace(assets=route_guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[]},save=lambda:None,batch_budget=GrowthBudget(r['clock_start']['monotonic_ms'],map_id='023'))
for d in r.get('dispatch_moves',[]):o.batch_budget.reserve_move(d['before']['bridge_ms'])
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
  elif stage=='before_attack':before=after;body=dict(epoch=after['epoch'],target='4:166',expected_target={'resource':197,'entry_generation':8},actor=0,generation=after['world']['pets']['0:0']['generation'])
  elif stage in('attack_observation','settled'):before=ops['attack']['before'];body=ops['attack']['body']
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
exec(compile((R/'var/t1790/partial_completion.py').read_bytes(),'actual984_completion','exec'))
