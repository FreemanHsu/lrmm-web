"""Root replay of actual946 three-cycle run; no browser/auth/network."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1727';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from fireball_prerequisite_growth import GrowthBudget
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1726-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1726-growth01/packets.ndjson')==r['raw_sha256']
verified=[]
for p,h in r['source_sha256'].items():
 if p.startswith(('tests/browser/','gateway/','var/t1723/')):
  assert sha(p)==h,p;verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256']and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 files=tf.getmembers();assert all(m.isfile()for m in files)and len(files)==len({m.name for m in files})
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in files}
assert members==r['source_sha256']
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v);return v
ref=module('fixed944','var/t1723/reentry_assets.py')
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
from collections import Counter
from datetime import datetime
from owner_pet_positive_assets import _remote_monster_tail
from gameplay import attack_event
assert len(members)==616 and len(r['opaque_evidence_sha256'])==6
assert len(r['root_asset_checks'])==4 and len(r['root_growth_checks'])==53 and prewrite_count==18
assert len(r['growth_cycles'])==3 and len(r['dispatch_business'])==9 and len(r['motion_http_registration'])==9
assert len({id(x.motion)for x in contexts})==len({id(x.growth)for x in contexts})==3
assert len({type(x.motion)for x in contexts})==len({type(x.growth)for x in contexts})==1
assert [x['request_floor']for x in budgets]==[2,5,8]and [x['attacks']for x in budgets]==[1,2,3]
assert all(x['attacks']==x['settled']and x['pending']is None and not x['poisoned']and x['moves']==0 and x['registered']==['attack','recall','summon']and x['wounded023_growth']is True for x in budgets)
assert o.batch_budget.attacks==o.batch_budget.settled==3 and not o.batch_budget.reached
assert r['growth_batch']==dict(cycles=3,moves=0,attacks=3,settled=3,reached=False,poisoned=False)
last=state('growth_before_close');a=state('growth_cycle_0_fresh_candidate_unvalidated')
p0=a['world']['player'];p1=last['world']['player'];pet0=a['world']['pets']['1:1'];pet1=last['world']['pets']['1:1']
assert fresh['world']['pets']['1:1']['hp']==pet0['hp']==177
initial67=next(x for x in rows if x['data'].startswith('670101'))
assert int.from_bytes(bytes.fromhex(initial67['data'])[83:85],'little')==177
assert(p0['experience'],p1['experience'],pet0['experience'],pet1['experience'])==('68539','72439','76369','80269')
assert(p0['gold'],p1['gold'])==(8746528,9998491)and p0['stats']==p1['stats']
assert pet1['hp']==pet1['max_hp']==182 and pet1['stats'][11]==pet1['stats'][13]==58
assert p0['level']==p1['level']==pet0['level']==pet1['level']==20 and a['world']['skill_points']==last['world']['skill_points']==3
assert all(x.growth.recall is not None and x.growth.attack is not None and x.growth.summon is not None for x in contexts)
assert set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and len(last['latest'])==1
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select']+['/api/pets/summon','/api/attack','/api/pets/recall']*3+['/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']==dict(epoch=946,selection_id=18,slot=2,name='1707120702')
assert r['approach_moves']==0 and not r.get('dispatch_moves')
logical=route.c.logical_rows(rows);counts=Counter(int(v['data'][:2],16)for v in logical)
assert len(rows)==600
cycle_results=[]
for i,ops in enumerate(r['growth_cycles']):
 batch=r['root_settlement_checks'][i]['proof']['settlement'];assert batch['complete']is True
 before=ops['attack']['before'];after=ops['recall']['after'];body=ops['attack']['body']
 assert body['epoch']==946 and body['actor']==0 and body['expected_target']['resource']==197 and body['generation']==before['world']['pets']['0:0']['generation']
 assert batch['death']['key']==body['target']and [v['damage']for v in batch['own_hits']]==[[54,40],[42,42],[44,44]][i]
 assert int(after['world']['player']['experience'])-int(before['world']['player']['experience'])==1300
 assert int(after['world']['pets']['1:1']['experience'])-int(before['world']['pets']['0:0']['experience'])==1300
 phase_start=ops['summon']['before']['bridge_ms'];phase_end=ops['recall']['after']['bridge_ms']
 hp_rows=[x for x in logical if phase_start<x['received_ms']<=phase_end and x['data'][:2]in('bc','bd')]
 cycle_results.append(dict(cycle=i,body=body,own_hits=batch['own_hits'],death=batch['death'],owner_xp=[before['world']['player']['experience'],after['world']['player']['experience']],pet_xp=[before['world']['pets']['0:0']['experience'],after['world']['pets']['1:1']['experience']],gold=[before['world']['player']['gold'],after['world']['player']['gold']],pet_hp_before_summon=ops['summon']['before']['world']['pets']['1:1']['hp'],pet_hp_before_attack=before['world']['pets']['0:0']['hp'],pet_hp_before_recall=ops['recall']['before']['world']['pets']['0:0']['hp'],pet_hp_after_recall=after['world']['pets']['1:1']['hp'],actual_vital_rows=hp_rows,full_asset_motion_verified=True))
assert sum(x['gold'][1]-x['gold'][0]for x in cycle_results)==1251963
combat=[dict(raw=x,decoded=attack_event(bytes.fromhex(x['data']),p0['entity_id']))for x in rows if x['data'][:2]in('7b','7c')]
assert counts[0xb6]==6 and counts[0xbe]==3 and counts[0x7b]==6
# Entire post-final remote tail, no blanket idle-combat exemption.
tail=[x for x in rows if x['received_ms']>last['bridge_ms']];assert len(tail)==6
entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
for row in tail:
 generation,proof=_remote_monster_tail(entities,generation,946,row);tailproof.append(proof)
t=r['terminal_state'];assert t['epoch']==947 and t['phase']=='offline'and t['world']is None and not t['ready']and not t['connected']and not t['latest']and t['pending']is None
assert t['transport']==dict(last_close=dict(epoch=946,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert r['status']=='observed_requires_root_review'and all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']and not r['root_action_required']and 'failure'not in r
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')and k!='zone:send:None'}=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':3,'zone:send:122':3,'zone:send:140':3}
assert t['packet_counts']['zone:send:None']==last['packet_counts']['zone:send:None']==3
rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
missing={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}
assert missing=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1726-lease01-active.json').read_text());runtime=json.loads((R/'var/t1726-runtime01.json').read_text())
assert sha('var/t1726-lease01-active.json')==r['root_lease_sha256']and sha('var/t1726-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1726/growth_root.py')==members['var/t1726/growth_root.py']
assert runtime['driver_source_sha256']==members and lease['runtime_sha256']==sha('var/t1726-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2 and lease['before_offline_epoch']==945
assert lease['before_last_close']==dict(epoch=944,complete=True,roles=['login','manager','zone'])
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<=datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
auth=r['authentication_boundaries'];assert len(auth)==1 and auth[0]['context']==dict(epoch=946,retry=fresh['retry'],last_close=lease['before_last_close'])and auth[0]['selection_id']==18 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
released=json.loads((R/'var/t1726-lease01.json').read_text());rootaudit=json.loads((R/'var/t1726/root-audit.json').read_text())
assert released['status']=='released'and released['offline_epoch']==947 and released['normal_close_verified']is True
assert all(released[k]==v for k,v in lease.items()if k!='status')
assert released['report_sha256']==sha('var/t1726-growth01/report.json')and released['raw_sha256']==sha('var/t1726-growth01/packets.ndjson')
assert released['root_audit_sha256']==sha('var/t1726/root-audit.json')
assert rootaudit['source_count']==616 and rootaudit['source_archive_sha256']==sha('var/t1726-growth01/execution-sources.tar.gz')
assert rootaudit['report_sha256']==released['report_sha256']and rootaudit['raw_sha256']==released['raw_sha256']
# Record the original HP observations, never derive them from combat display damage.
for cycle in cycle_results:
 values=[cycle['pet_hp_before_summon']]
 for row in cycle['actual_vital_rows']:
  b=bytes.fromhex(row['data'])
  if b[0]==0xbc and b[1]==0:values.append(int.from_bytes(b[22:24],'little'))
  elif b[:3]==b'\xbd\x00\x0a':values.append(int.from_bytes(b[3:5],'little'))
 cycle['observed_hp_values']=values;cycle['minimum_observed_hp']=min(values)
 assert min(values)*2>182
sources=['var/t1726-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1726/growth_root.py','var/t1723/reentry_assets.py','var/t1723/pins.json','var/t1726-lease01-active.json','var/t1726-runtime01.json','var/t1726-lease01.json','var/t1726/root-audit.json']
result=dict(status='independent_actual946_three_cycle_growth_recall_verified',original_status=r['status'],source_sha256={p:sha(p)for p in sources},source_member_count=len(members),current_reducer_files_verified=len(verified),opaque_evidence_external_only=r['opaque_evidence_sha256'],raw_count=len(rows),logical_rows=len(logical),uncaptured_rx={hex(k):v for k,v in missing.items()},raw_opcode_counts={hex(k):v for k,v in sorted(counts.items())},fresh_mapping_equal=True,prior_epoch=944,fresh_epoch=946,strict_initial_raw67_hp=177,root_route_proofs=4,root_growth_proofs=53,prewrite_proofs=18,settlement_proofs=3,actual_http_registrations=9,actual_http_count=12,heartbeat_none_sends=3,moves=0,summons=3,attacks=3,recalls=3,cycle_count=3,checkpoints=2,shared_budgets=budgets,cycles=cycle_results,owner_xp=[68539,72439],pet_xp=[76369,80269],gold=[8746528,9998491],pet_hp=[177,182],pet_mp=58,combat=combat,display_damage_not_used_to_derive_hp=True,final_six_pockets=True,last_full_asset_motion_replayed=True,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,offline_epoch=947,close_epoch=946,normal_close_verified=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],release_binding='root released947 record bound to original report/raw/rootaudit; no independent onsite attestation',persistence_scope='strict944 to946 fresh only; latest946 end persistence untested',global_vital_rollback_resolved=False)
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,root_growth_checks=o.report['root_growth_checks'],settlement=o.report['root_settlement_checks'],registration=o.report['motion_http_registration'],cycle_checkpoints=o.report['cycle_checkpoints']),ensure_ascii=False,indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('source_sha256','combat','cycles','tailproof')},ensure_ascii=False,indent=2))
