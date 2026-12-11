"""Finite independent actual942 audit; no root import/main/network. Original guard unchanged."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import ast,importlib.util,sys,json,hashlib,tarfile
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1716';P=R/'var/t1711-growth01'
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_bytes().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1711-growth01/packets.ndjson')==r['raw_sha256']
with tarfile.open(P/'execution-sources.tar.gz','r:gz')as tf:
 members={m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in tf if m.isfile()}
assert members==r['source_sha256']and len(members)==616
verified=[]
for p,h in members.items():
 if p.startswith(('tests/browser/','gateway/','var/t1707/','var/t1713/')):
  if p!='tests/browser/fireball_growth_assets.py':assert sha(p)==h,p
  verified.append(p)
for p,h in r['opaque_evidence_sha256'].items():assert p not in members and sha(p)==h
assert len(r['opaque_evidence_sha256'])==4
import slot2_route023_assets as route
# Load immutable actual code with original __file__ so repository-relative imports stay exact.
import types
ga=types.ModuleType('fireball_growth_assets');ga.__file__=str(R/'tests/browser/fireball_growth_assets.py')
sys.modules['fireball_growth_assets']=ga
old=(D/'original_growth_assets.py').read_bytes();assert hashlib.sha256(old).hexdigest()==members['tests/browser/fireball_growth_assets.py']
exec(compile(old,ga.__file__,'exec'),ga.__dict__)
import fireball_growth_motion_ledger as ml
import fireball_growth_once as flow
from live_owned_session import require,OwnedSession

def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);sys.modules[name]=v;spec.loader.exec_module(v);return v
ref=module('t1716_reference','var/t1707/reentry_assets.py');entry_after=module('t1716_entry_after','var/t1713/entry_after_fresh.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');initial=state('growth_cycle_0_fresh_candidate_unvalidated');last=state('root_failed_current_candidate_unvalidated');candidate=state('growth_cycle_0_recall_candidate_unvalidated')
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock'])
assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
clock=[initial['bridge_ms']]
lookup={'tests/browser/fireball_growth_assets.py':ga,'tests/browser/fireball_growth_motion_ledger.py':ml,'tests/browser/fireball_growth_once.py':flow}
ns=dict(module=lambda name,path:lookup[path],GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',safe_events=lambda owned,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,entry_after=entry_after,OwnedSession=OwnedSession,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
source=(R/'var/t1711/growth_root.py').read_bytes();assert hashlib.sha256(source).hexdigest()==members['var/t1711/growth_root.py']
nodes=[n for n in ast.parse(source).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('growth_hooks','CurrentActiveEntry')]
assert len(nodes)==2
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<actual frozen hooks only>','exec'),ns)
guard=ns['CurrentActiveEntry'](fresh,rows)
for item in r['root_asset_checks']:assert route.c.raw_equal(guard.observe(item['state'],rows),item['proof'])
o=SimpleNamespace(assets=guard,route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}],'clock_start':deepcopy(r['clock_start'])},save=lambda:None)
hooks=ns['growth_hooks'](o,initial,cycle_index=0)
ops=r['growth_cycles'][0];operation=ops['recall']
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])];timeline.sort(key=lambda x:x[:3])
for t,_,i,kind,item in timeline:
 clock[0]=t
 if kind=='prewrite':assert route.c.raw_equal(o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events),item['proof']);continue
 after=states[t];stage=item['stage'];body=None
 if stage=='before_recall':body=deepcopy(operation['body']);body.pop('request_id')
 hooks.check(stage,after,after,body)
assert route.c.raw_equal(o.report['root_growth_checks'],r['root_growth_checks'])and len(r['root_growth_checks'])==4 and len(r['business_prewrite_checks'])==2
q=deepcopy(next(x for x in r['requests']if x['path']=='/api/pets/recall'));dispatch=deepcopy(r['dispatch_business'][0])
assert dispatch['kind']=='recall'and dispatch['cycle_index']==0 and route.c.raw_equal(q['body'],dispatch['body'])and route.c.raw_equal(q['body'],operation['body'])
o.report['requests'].append(q);o.report['dispatch_business']=[dispatch];o.report['growth_cycles'][0]['recall']=deepcopy(operation)
clock[0]=candidate['bridge_ms']
try:hooks.check('recall',operation['before'],candidate,operation['body'])
except AssertionError as e:assert str(e)==r['failure']['message']=='Recall-only active208 changes require natural BD';original_error=str(e)
else:raise AssertionError('Original guard unexpectedly accepted actual BC')
assert not o.report.get('motion_http_registration')
# Independent production proofs beyond original failure, without changing/bypassing check().
registration=o.motion.register('recall',dispatch['before'],q['body'],operation['reply'],http_status=q['http_status'])
independent=[]
for after in(candidate,last):
 es=[deepcopy(e)for e in events if e['id']<=after['last_event_id']]
 o.growth._context(after);raw,logical,es=o.growth._raw(after,rows,es)
 lifecycle=o.growth._pet('recall',operation['before'],after,operation['body'],logical)
 wire=ga._wire_events(after,es,logical,o.growth.initial['bridge_ms'])
 health=ga._health(o.growth.initial,after,logical)
 assert ga.g.growth_health(o.growth.reference,after,es)is None
 ga.g.growth_assets(o.growth.reference,after,es)
 motion=o.motion.check('recall'if after is candidate else'complete',operation['before']if after is candidate else candidate,after,operation['body']if after is candidate else None,rows,es)
 assert motion['full_motion_verified']is True
 assert set(after['world']['pets'])=={f'1:{i}'for i in range(6)}
 independent.append(dict(after_ms=after['bridge_ms'],lifecycle=lifecycle['proof'],wire=wire,health=health,motion=motion,full_asset_comparison=True))
logical=route.c.logical_rows(rows)
bcs=[x for x in logical if x['received_ms']>initial['bridge_ms']and x['data'].startswith('bc00')]
assert len(bcs)==1 and dispatch['before']['bridge_ms']<bcs[0]['received_ms']<candidate['bridge_ms']
bc=bytes.fromhex(bcs[0]['data']);stats=[int.from_bytes(bc[i:i+2],'little')for i in range(2,30,2)]
assert stats==dispatch['before']['world']['pets']['0:0']['stats']==operation['body']['expected_source']['stats']
assert bc[30]==dispatch['before']['world']['pets']['0:0']['synergy']
assert fresh['world']['pets']['0:0']['hp']==180 and initial['world']['pets']['0:0']['hp']==182
initial67=next(x for x in rows if x['data'].startswith('670000'))
assert int.from_bytes(bytes.fromhex(initial67['data'])[83:85],'little')==180
bd=[x for x in logical if fresh['bridge_ms']<x['received_ms']<=initial['bridge_ms']and x['data'].startswith('bd')]
assert len(bd)==1 and bd[0]['data']=='bd000ab600'
assert last['world']['pets']['1:1']['hp']==182 and last['world']['pets']['1:1']['experience']=='75069'
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
assert r['requests'][1]['body']==dict(epoch=942,selection_id=16,slot=2,name='1707120702')
assert not r.get('dispatch_moves')and not any(x['data'][:2]in('75','76','7b','b6','b8','be','8f')for x in rows)
tail=[x for x in rows if x['received_ms']>last['bridge_ms']]
assert len(tail)==2 and all(x['data'].startswith('78')for x in tail)
visibility=route.old.remote_visibility(942,rows);assert all(x in visibility['proved78']for x in tail)
t=r['terminal_state'];assert t['epoch']==943 and t['phase']=='offline'and t['world']is None and not t['ready']and not t['connected']and not t['latest']and t['pending']is None
assert t['transport']['last_close']==dict(epoch=942,complete=True,roles=['login','manager','zone'])
assert all(r[k]is True for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']and not r['root_action_required']
assert {k:v for k,v in t['packet_counts'].items()if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:140':1}
counts=Counter(int(v['data'][:2],16)for v in logical);rx={int(k.split(':')[-1]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')}
missing={op:rx.get(op,0)-counts.get(op,0)for op in set(rx)|set(counts)if rx.get(op,0)!=counts.get(op,0)}
assert missing=={0x65:1,0xce:1}
lease=json.loads((R/'var/t1711-lease01-active.json').read_text());runtime=json.loads((R/'var/t1711-runtime01.json').read_text())
assert sha('var/t1711-lease01-active.json')==r['root_lease_sha256']and sha('var/t1711-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1711/growth_root.py')
assert runtime['driver_source_sha256']==members and lease['runtime_sha256']==sha('var/t1711-runtime01.json')
assert lease['owner']=='root'and lease['status']=='active'and type(lease['slot'])is int and lease['slot']==2
from datetime import datetime
assert datetime.fromisoformat(lease['issued_at_utc'])<=datetime.fromisoformat(r['clock_start']['utc'])<datetime.fromisoformat(r['clock_end']['utc'])<datetime.fromisoformat(lease['expires_at_utc'])
auth=r['authentication_boundaries'];assert len(auth)==1
assert auth[0]['context']==dict(epoch=942,retry=3,last_close=dict(epoch=941,complete=True,roles=['login','manager']))
assert auth[0]['selection_id']==16 and auth[0]['manager_rejections']==1 and auth[0]['authentication_timeouts']==0
statuses=[(e['epoch'],e['result'])for e in auth[0]['events']if e['type']=='login_status'];assert statuses==[(941,0),(942,1)]
released=json.loads((R/'var/t1711-lease01.json').read_text());rootaudit=json.loads((R/'var/t1711/root-audit.json').read_text())
assert released['status']=='released'and released['offline_epoch']==943 and released['normal_close_verified']is True
assert all(released[k]==v for k,v in lease.items()if k!='status')
assert released['report_sha256']==sha('var/t1711-growth01/report.json')and released['raw_sha256']==sha('var/t1711-growth01/packets.ndjson')
assert released['root_audit_sha256']==sha('var/t1711/root-audit.json')
assert rootaudit['source_count']==616 and rootaudit['source_archive_sha256']==sha('var/t1711-growth01/execution-sources.tar.gz')
assert rootaudit['report_sha256']==released['report_sha256']and rootaudit['raw_sha256']==released['raw_sha256']
sources=['var/t1711-growth01/'+n for n in('report.json','packets.ndjson','execution-sources.tar.gz','growth-safe-events.json')]+['var/t1711/growth_root.py','var/t1707/reentry_assets.py','var/t1713/entry_after_fresh.py','var/t1711-lease01-active.json','var/t1711-runtime01.json','var/t1711-lease01.json','var/t1711/root-audit.json']
result=dict(status='independent_actual942_recall_and_equal_bc_verified',original_status=r['status'],original_error=original_error,source_sha256={p:sha(p)for p in sources},source_count=len(members),original_reducer_files_bound=len(verified),original_asset_loaded_from_tar=True,opaque_external_only=r['opaque_evidence_sha256'],raw_count=len(rows),logical_rows=len(logical),uncaptured_rx={hex(k):v for k,v in missing.items()},strict_fresh_mapping_equal=True,raw_initial_active67_hp=180,initial_fresh_hp=180,post_fresh_natural_bd=bd,ledger_initial_hp=182,saved_root_proofs_replayed=4,saved_prewrite_proofs_replayed=2,original_guard_error_reproduced=True,original_registration_reached=False,independent_actual_HTTP_registration=registration,recall_bc=bcs[0],recall_bc_14stats_equal=True,recall_bc_synergy_equal=True,independent_final_full_assets_and_motion=True,final_six_pockets=True,final208_hp=182,final208_mp=58,final208_xp=75069,http_count=4,recalls=1,summons=0,attacks=0,moves=0,tail=tail,tail_owned_assets_changed=False,full_world_after_tail_verified=False,offline_epoch=943,close_epoch=942,normal_close_verified=True,release_binding='root released record bound to original report/raw/rootaudit; no independent onsite attestation',authentication_manager_results=statuses,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],persistence_scope='strict939 to942 fresh boundary only; postrecall persistence untested',global_vital_debt_resolved=False)
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,root_growth_checks=o.report['root_growth_checks'],independent_after_failure=independent),ensure_ascii=False,indent=2)+'\n')
(D/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in('source_sha256','independent_actual_HTTP_registration')},ensure_ascii=False,indent=2))
