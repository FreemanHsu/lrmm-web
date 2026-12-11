"""Finite independent actual952 replay. No root wrapper import, transport or auth execution."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
from datetime import datetime
import ast,importlib.util,sys,json,hashlib,tarfile
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1741';P=R/'var/t1740-growth01'
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 fs=tf.getmembers();assert all(m.isfile()for m in fs)and len(fs)==len({m.name for m in fs})==642
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in fs}
assert members==r['source_sha256']and sha('var/t1740-growth01/packets.ndjson')==r['raw_sha256']
for p,h in members.items():assert sha(p)==h,p
assert len(r['opaque_evidence_sha256'])==9
for p,h in r['opaque_evidence_sha256'].items():assert p not in members and sha(p)==h,p
import slot2_route023_assets as route
import fireball_growth_assets as ga
import fireball_growth_motion_ledger as ml
import fireball_growth_once as flow
from live_owned_session import OwnedSession,require

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);sys.modules[name]=v;spec.loader.exec_module(v);return v
ref=module('t1741_reference','var/t1738/reentry_assets.py');entry_after=module('t1741_sameentry','var/t1738/entry_after_fresh.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');initial=state('growth_cycle_0_fresh_candidate_unvalidated');last=state('growth_before_close');candidate=state('growth_cycle_0_recall_candidate_unvalidated')
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
assert mapping['entry_proof']['initial_pets']['0:0']['stats'][10:14]==[77,19,196,60]
clock=[initial['bridge_ms']]
lookup={'tests/browser/fireball_growth_assets.py':ga,'tests/browser/fireball_growth_motion_ledger.py':ml,'tests/browser/fireball_growth_once.py':flow}
ns=dict(module=lambda name,path:lookup[path],GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,entry_after=entry_after,OwnedSession=OwnedSession,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1740/growth_root.py').read_bytes()
nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('growth_hooks','CurrentActiveEntry')];assert len(nodes)==2
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<frozen actual hooks only>','exec'),ns)
guard=ns['CurrentActiveEntry'](fresh,rows)
for item in r['root_asset_checks']:assert route.c.raw_equal(guard.observe(item['state'],rows),item['proof'])
observations=[]
for item in r['passive_recovery_observations']:
 proof=guard.observe(item['state'],rows);assert route.c.raw_equal(proof,item['proof'])
 p=item['state']['world']['pets']['0:0'];observations.append(dict(bridge_ms=item['state']['bridge_ms'],hp=p['hp'],mp=p['stats'][11],last_event_id=item['state']['last_event_id'],full_assets_verified=proof['full_assets_verified']))
assert len(observations)==21 and 0<=r['passive_recovery_elapsed_ms']<=120000
assert all(a['bridge_ms']<b['bridge_ms'] and a['hp']<=b['hp'] and a['mp']<=b['mp']for a,b in zip(observations,observations[1:]))
assert all(not(2*x['hp']>196 and x['mp']==60)for x in observations[:-1])and observations[-1]['hp']==119 and observations[-1]['mp']==60
assert observations[-1]['bridge_ms']-fresh['bridge_ms']<=120000
# Original root hooks, actual chronological full states and double prewrite; no fabricated receipt.
o=SimpleNamespace(assets=guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}],'clock_start':deepcopy(r['clock_start'])},save=lambda:None)
hooks=ns['growth_hooks'](o,initial,cycle_index=0);operation=r['growth_cycles'][0]['recall']
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])];timeline.sort(key=lambda x:x[:3])
inserted=False
for t,_,i,kind,item in timeline:
 clock[0]=t
 if kind=='prewrite':
  assert route.c.raw_equal(o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events),item['proof']);continue
 after=states[t];stage=item['stage'];before=after;body=None
 if stage=='before_recall':body=deepcopy(operation['body']);body.pop('request_id')
 if stage=='recall':
  assert not inserted;inserted=True
  q=deepcopy(next(x for x in r['requests']if x['path']=='/api/pets/recall'))
  o.report['requests'].append(q);o.report['dispatch_business']=deepcopy(r['dispatch_business']);o.report['growth_cycles'][0]['recall']=deepcopy(operation)
  before=operation['before'];body=operation['body']
 hooks.check(stage,before,after,body)
assert route.c.raw_equal(o.report['root_growth_checks'],r['root_growth_checks'])
assert route.c.raw_equal(o.report['motion_http_registration'],r['motion_http_registration'])
assert len(r['root_growth_checks'])==7 and len(r['business_prewrite_checks'])==2 and len(r['dispatch_business'])==1
for q in r['growth_cycles'][0]['checks']:
 assert any(q['stage']==x['stage']and route.c.raw_equal(q['evidence'],x['proof'])for x in o.report['root_growth_checks'])
# Bind every captured canonical pet publication, including natural BD before growth initialization.
logical=route.c.logical_rows(rows);life=ref.PetLifecycle(952);seen=[]
for e in events:
 if e['type']!='owner_pets':continue
 matches=[x for x in logical if x['received_ms']==e.get('received_ms')];assert len(matches)==1
 row=matches[0];b=bytes.fromhex(row['data']);assert b[0]==e['opcode']
 life.apply(b,952,e['sequence']);assert ref.equal(ref._rows(life.snapshot()['records']),e['pets']);seen.append(row)
assert ref.equal(ref._rows(life.snapshot()['records']),last['world']['pets'])
active67=next(x for x in logical if x['data'].startswith('670000'))
expected=[x for x in logical if x['received_ms']>=active67['received_ms']and x['data'][:2]in('67','bd','bc','53','8e')]
assert ref.equal(expected,seen)
bcs=[x for x in logical if x['received_ms']>initial['bridge_ms']and x['data'].startswith('bc00')];assert len(bcs)==1
bc=bytes.fromhex(bcs[0]['data']);dispatch=r['dispatch_business'][0]
assert [int.from_bytes(bc[i:i+2],'little')for i in range(2,30,2)]==dispatch['before']['world']['pets']['0:0']['stats']
assert bc[30]==dispatch['before']['world']['pets']['0:0']['synergy']
assert dispatch['before']['bridge_ms']<bcs[0]['received_ms']<candidate['bridge_ms']
assert last['world']['pets']['1:1']['stats'][10:14]==[121,60,196,60]and set(last['world']['pets'])=={f'1:{i}'for i in range(6)}
assert last['world']['pets']['1:1']['experience']=='82869'
# Journal bounded source; classify original raw tail without pretending a later full world snapshot.
b=r['growth_journal_boundary']
with (R/b['journal']).open('rb')as f:f.seek(b['offset']);data=f.read(b['end']-b['offset'])
assert len(data)==b['bytes']and hashlib.sha256(data).hexdigest()==b['sha256']and not b['unknown']and not b['navigation_metadata']
raw_events=[json.loads(x)for x in data.splitlines()];safe=next(n for n in ast.parse(source).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='SAFE_EVENTS'for t in n.targets));safe=ast.literal_eval(safe.value)
assert ref.equal([e for e in raw_events if e.get('epoch')==952 and e.get('id',0)<=b['through_id']and e.get('type')in safe],events)
assert b['through_id']==last['last_event_id']
tail=[x for x in rows if x['received_ms']>last['bridge_ms']]
from owner_pet_positive_assets import _remote_monster_tail
entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tail_proof=[]
for row in tail:generation,proof=_remote_monster_tail(entities,generation,952,row);tail_proof.append(proof)
assert all(x['data'][:2]in('78','6a','6c','6d')for x in tail)
paths=[q['path']for q in r['requests']];assert paths==['/api/login','/api/characters/select','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']['slot']==2 and r['requests'][1]['body']['name']=='1707120702'
assert all(x['data'][:2]not in('75','76','7b','b6','b8','be','8f')for x in rows)
t=r['terminal_state'];assert t['epoch']==953 and t['phase']=='offline'and t['world']is None and t['pending']is None and not t['ready']and not t['connected']and not t['latest']
assert t['transport']['last_close']==dict(epoch=952,complete=True,roles=['login','manager','zone'])
assert all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']and not r['root_action_required']
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')and not k.endswith(':None')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:140':1}
counts=Counter(int(v['data'][:2],16)for v in logical);rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)};assert gaps=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1740-lease01-active.json').read_text());runtime=json.loads((R/'var/t1740-runtime01.json').read_text())
assert sha('var/t1740-lease01-active.json')==r['root_lease_sha256']and sha('var/t1740-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1740/growth_root.py')and runtime['driver_source_sha256']==members and lease['runtime_sha256']==sha('var/t1740-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
assert all(p['before']['bridge_ms']-r['clock_start']['monotonic_ms']<150000 for p in r['business_prewrite_checks'])
assert r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms']<300000
assert r['status']=='observed_requires_root_review'and 'failure'not in r
auth=r['authentication_boundaries'];assert len(auth)==1
assert auth[0]['context']==dict(epoch=952,retry=fresh['retry'],last_close=lease['before_last_close'])
assert auth[0]['selection_id']==r['requests'][1]['body']['selection_id']==21 and not auth[0]['cleanup_only']
assert auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0
assert [(e['epoch'],e['result'])for e in auth[0]['events']if e['type']=='login_status']==[(952,1)]
assert lease['before_offline_epoch']==951 and lease['before_last_close']==dict(epoch=950,complete=True,roles=['login','manager','zone'])
assert t['transport']==dict(last_close=dict(epoch=952,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
assert r['growth_cycles'][0]['status']=='business_segment_observed'and r['growth_cycles'][0]['attack_count']==0
assert len(r['growth_cycles'])==1 and not r.get('dispatch_moves')
assert len(rows)==252 and len(logical)==251 and counts[0xbd]==43
assert all(x['data'].startswith(('bd000a','bd000b'))for x in logical if x['data'].startswith('bd'))
# Actual request has no wall timestamp. Use the later final wall endpoint as a stricter lease-margin bound.
assert (datetime.fromisoformat(lease['expires_at_utc'])-datetime.fromisoformat(r['clock_end']['utc'])).total_seconds()>=150
inputs=['var/t1740-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1740/growth_root.py','var/t1740/root-check.json','var/t1738/reentry_assets.py','var/t1738/entry_after_fresh.py','var/t1740-lease01-active.json','var/t1740-runtime01.json']
result=dict(status='independent_actual952_passive_recovery_and_recall_verified',original_status=r['status'],source_count=len(members),all_disk_sources_same=True,opaque_external_only=r['opaque_evidence_sha256'],input_sha256={p:sha(p)for p in inputs},raw_count=len(rows),logical_count=len(logical),rx_payload_gaps={hex(k):v for k,v in gaps.items()},heartbeat_none=t['packet_counts'].get('zone:send:None',0),prior_epoch=950,current_epoch=952,initial_raw_active_stats=[77,19,196,60],fresh_active_stats=fresh['world']['pets']['0:0']['stats'][10:14],passive_observations=observations,passive_elapsed_ms=r['passive_recovery_elapsed_ms'],full_assets_verified=True,root_asset_proofs=2,root_growth_proofs=7,prewrite_proofs=2,http_registration=1,canonical_pet_raw_sse=True,natural_bd_count=43,journal_bound=True,authentication_manager_results=[[952,1]],recall_equal_bc=bcs[0],final_pocket208_stats=[121,60,196,60],owner_xp=last['world']['player']['experience'],owner_gold=last['world']['player']['gold'],pet208_xp=last['world']['pets']['1:1']['experience'],http_paths=paths,attacks=0,summons=0,moves=0,recalls=1,tail=tail,tail_proof=tail_proof,tail_owned_changes=False,full_world_after_tail_verified=False,offline_epoch=953,close_epoch=952,normal_close_verified=True,root_release_pending=True,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],persistence_scope='strict950 to952 initial entry only; latest recalled pocket persistence pending',global_vital_rollback_resolved=False,old948_second_settlement_accepted=False)
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,passive_observations=observations,root_growth_checks=o.report['root_growth_checks'],motion_http_registration=o.report['motion_http_registration'],tail_proof=tail_proof),ensure_ascii=False,indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('input_sha256','opaque_external_only','passive_observations')},ensure_ascii=False,indent=2))
