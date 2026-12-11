"""Root actual T1744 recorded-prefix replay; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1744/root-replay';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1744-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
assert r['status']!='running'and 'terminal_state'in r,'Final original report required'
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1744-growth01/packets.ndjson')==r['raw_sha256']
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
ref=module('fixed952','var/t1743/reentry_assets.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
route_guard=route.Route023Assets(fresh,rows,allow_terminal_interior=True)
for item in r['root_asset_checks']:assert route.c.raw_equal(route_guard.observe(item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1744/growth_root.py').read_bytes();hook=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='growth_hooks');exec(compile(ast.Module(body=[hook],type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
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
# Complete the original failed-run observation without declaring a second attack.
post=R/'var/t1744/post-failure-review';extended=json.loads((post/'growth-safe-events.json').read_text());collection=json.loads((post/'collection.json').read_text());boundary=json.loads((post/'growth_journal_boundary.json').read_text())
failed=state('root_failed_current_candidate_unvalidated');accepted=r['business_prewrite_checks'][-1]['before'];assert r['business_prewrite_checks'][-1]['kind']=='attack'and r['business_prewrite_checks'][-1]['dispatch']is False
assert len(events)==640 and len(extended)==768 and extended[:len(events)]==events
assert collection['original_report_sha256']==sha('var/t1744-growth01/report.json')and collection['original_events_sha256']==sha('var/t1744-growth01/growth-safe-events.json')and collection['source_reader_sha256']==sha('var/t1744/growth_root.py')and collection['synthetic_events']is False
assert boundary['epoch']==955 and boundary['through_id']==failed['last_event_id']==7005 and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);data=f.read(boundary['end']-boundary['offset'])
assert len(data)==boundary['bytes']and hashlib.sha256(data).hexdigest()==boundary['sha256']
import fireball_growth_assets as ga
from owner_pet_positive_assets import _remote_monster_tail
from dye807_assets import command_writes
from collections import Counter
same=route.c.raw_equal
raw_last,logical_last,es_last=o.growth._raw(failed,rows,extended)
wire=ga._wire_events(failed,es_last,logical_last,o.growth.initial['bridge_ms'])
motion=o.motion.check('recall_eligibility',accepted,failed,None,rows,es_last)
assert motion['full_motion_verified']is True and set(o.motion._registered)=={'summon'}
assert o.growth.attack is not None and o.growth.attack_sent is False and o.growth.recall is None
assert same({k:accepted['world'][k]for k in ga.g.FIELDS},{k:failed['world'][k]for k in ga.g.FIELDS})
assert all(same(accepted['world'][k],failed['world'][k])for k in ga.g.GROWTH_EXTRA)
assert same(accepted['world']['initial_sections']['0x44'],failed['world']['initial_sections']['0x44'])
assert same(accepted['latest'],failed['latest'])and same(accepted['world']['pet_operation'],failed['world']['pet_operation'])and same(accepted['world']['combat'],failed['world']['combat'])
assert ga.g.growth_health(o.growth.reference,failed,es_last)is None
suffix=[q for q in rows if q['received_ms']>accepted['bridge_ms']];assert suffix and all(int(q['data'][:2],16)in(0x6a,0x6b,0x6c,0x6d,0x78)for q in suffix)
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert [(q['cycle_index'],q['kind'])for q in r['dispatch_business']]==[(0,'summon'),(0,'attack'),(0,'recall'),(1,'summon')]
assert r['errors']==[dict(type='RootOwnershipRejected',reason='Current selected living target/local-reported geometry and idle pet required')]
assert r['status']=='failed'and r['failure']['type']=='TimeoutError'and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
assert command_writes(failed)==command_writes(r['terminal_state'])=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':1,'zone:send:140':1}
assert len(r['growth_cycles'])==2 and r['growth_cycles'][0]['status']=='business_segment_observed'and r['growth_cycles'][1]['status']=='failed_no_retry'
for cy in r['growth_cycles']:
 obs=cy['passive_recovery_observations'];assert cy['passive_recovery_status']=='full_from_server'and all(0<=v['elapsed_ms']<=150000 for v in obs)
 assert all(v['state']['world']['pets']['0:0']['hp']<v['state']['world']['pets']['0:0']['max_hp']for v in obs[:-1])
 assert obs[-1]['state']['world']['pets']['0:0']['stats'][10:14]==[196,60,196,60]
assert [len(cy['passive_recovery_observations'])for cy in r['growth_cycles']]==[38,1]
p=failed['world']['pets']['0:0'];assert (p['level'],p['experience'],p['stats'][10:14])==(21,'84169',[196,60,196,60])
assert failed['world']['player']['experience']=='76339'and failed['world']['player']['gold']==11343192 and failed['world']['skill_points']==3
assert set(failed['world']['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'}
tail=[q for q in rows if q['received_ms']>failed['bridge_ms']];assert len(tail)==2
entities=deepcopy(failed['world']['entities']);generation=failed['world']['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,955,row);tailproof.append(pf)
t=r['terminal_state'];assert t['epoch']==956 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and not t['connected']and not t['ready']
assert t['transport']==dict(last_close=dict(epoch=955,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in route.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1744-lease01-active.json').read_text());runtime=json.loads((R/'var/t1744-runtime01.json').read_text());assert sha('var/t1744-lease01-active.json')==r['root_lease_sha256']and sha('var/t1744-runtime01.json')==r['root_runtime_sha256']and lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1744/growth_root.py')and runtime['driver_source_sha256']==members
result=dict(status='root_actual955_one_growth_then_unsent_attack_verified',original_status='failed',report_sha256=sha('var/t1744-growth01/report.json'),raw_sha256=sha('var/t1744-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1744-growth01/execution-sources.tar.gz'),source_count=618,opaque_count=10,raw_count=762,recorded_proofs=76,prewrite_proofs=9,settlement_proofs=1,checkpoints=1,http_count=7,full_assets_verified=True,full_motion_verified=True,normal_recall_performed=True,normal_recall_count=1,second_summon_performed=True,second_attack_sent=False,second_attack_not_sent_proved=True,second_settlement_complete=False,reserved_second_attack_not_reused=True,complete_six_pockets=False,prior952_saved_fields_verified=True,owner_XP=76339,pet_XP=84169,GP=11343192,pet_HP=196,pet_MP=60,passive_observations=[38,1],tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,normal_close_verified=True,offline_epoch=956,original_attempt=955,latest955_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'postfailure-replayed.json').write_text(json.dumps(dict(wire=wire,motion=motion,protected_assets_unchanged=True,tail=tailproof),indent=2)+'\n');(R/'var/t1744/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
