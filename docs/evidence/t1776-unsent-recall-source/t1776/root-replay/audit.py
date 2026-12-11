"""Root actual968 replay; pure original raw/state/assets/HTTP, no live APIs."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1776/root-replay';P=R/'var/t1776-growth01';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from live_owned_session import require
import slot2_route023_assets as route
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1776-growth01/packets.ndjson')==r['raw_sha256']
for p,h in r['source_sha256'].items():assert sha(p)==h,p
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256'] and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert all(m.isfile() and not Path(m.name).is_absolute() and '..'not in Path(m.name).parts for m in members)
 assert len(members)==len({m.name for m in members})==619
 assert {m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in members}==r['source_sha256']
def module(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
ref=module('t1776_actual_saved950','var/t1775/reentry_assets.py');after_entry=module('t1776_continuation','var/t1775/entry_after_fresh.py')
equal=route.c.raw_equal;state=lambda n:deepcopy(next(x['state']for x in r['steps']if x['step']==n))
fresh=state('fresh_entry');last=state('root_failed_current_candidate_unvalidated');assert fresh['epoch']==last['epoch']==989
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);assert equal(mapping,r['completed_predecessor_mapping'])
assert mapping['entry_proof']['initial_pets']['0:0']['stats'][10:14]==[79,17,211,62]
for item in r['root_asset_checks']:
 proof=after_entry.entry_after_fresh(fresh,rows,item['state'],rows);assert equal(proof,item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',entry_after=after_entry,safe_events=lambda o,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
tree=ast.parse((R/'var/t1776/growth_root.py').read_text());nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('growth_hooks','CurrentActiveEntry')]
assert len(nodes)==2;exec(compile(ast.Module(body=nodes,type_ignores=[]),'<actual root hooks only>','exec'),ns)
initial=state('growth_cycle_0_fresh_candidate_unvalidated')
o=SimpleNamespace(assets=ns['CurrentActiveEntry'](fresh,rows),route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}],'clock_start':r['clock_start']},save=lambda:None)
hooks=ns['growth_hooks'](o,initial,cycle_index=0);ops=r['growth_cycles'][0]
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r.get('business_prewrite_checks',[])})
timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r.get('business_prewrite_checks',[]))];timeline.sort(key=lambda x:x[:3]);prewrite_count=0
for t,_,i,kind,item in timeline:
 clock[0]=t
 if kind=='prewrite':
  proof=o.growth.prewrite(item['kind'],item['before'],item['body'],rows,events);assert equal(proof,item['proof']);prewrite_count+=1;continue
 stage=item['stage'];after=states[t];body=None;before=after
 if stage in('fresh','complete'):before=initial
 elif stage=='before_recall':body=dict(epoch=after['epoch'],active_slot=0,expected_source=deepcopy(after['world']['pets']['0:0']))
 elif stage=='recall':
  before=ops['recall']['before'];body=deepcopy(ops['recall']['body']);o.report['dispatch_business']=deepcopy(r['dispatch_business']);o.report['requests']=deepcopy(r['requests'][:3]);o.report['growth_cycles'][0]['recall']=deepcopy(ops['recall'])
 hooks.check(stage,before,after,body)
assert equal(o.report['root_growth_checks'],r['root_growth_checks']) and prewrite_count==0
assert len(r['root_growth_checks'])==4 and not r.get('dispatch_business') and not r.get('motion_http_registration')
candidate,=r['business_prewrite_candidates'];assert candidate['dispatch'] is False
assert equal(candidate['body']['expected_source'],state('growth_cycle_0_before_recall_candidate_unvalidated')['world']['pets']['0:0'])
beforepet=candidate['body']['expected_source'];currentpet=candidate['before']['world']['pets']['0:0']
assert {k for k in set(beforepet)|set(currentpet) if not equal(beforepet.get(k),currentpet.get(k))}=={'hp','stats','projection_revision'}
assert beforepet['stats'][10:14]==[81,19,211,62] and currentpet['stats'][10:14]==[83,21,211,62]
try:o.growth.prewrite('recall',candidate['before'],candidate['body'],rows,events)
except AssertionError as error:assert str(error)=='Current full pet prewrite selection differs'
else:raise AssertionError('Original unsent stale source unexpectedly accepted')
# Extend the original journal by one actual visibility publication, preserving
# every original failed report and event artifact. No synthetic event or asset.
boundary=r['growth_journal_boundary'];assert boundary['epoch']==989 and boundary['through_id']==116 and last['last_event_id']==117 and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:
 f.seek(boundary['offset']);original=f.read(boundary['bytes']);extension=b''
 assert hashlib.sha256(original).hexdigest()==boundary['sha256']
 indexed={e['id']:e for e in map(json.loads,original.splitlines()) if e.get('epoch')==989}
 while 117 not in indexed:
  line=f.readline(1024*1024);assert line.endswith(b'\n') and len(extension)+len(line)<=2*1024*1024
  extension+=line;e=json.loads(line)
  if e.get('epoch')==989:indexed[e['id']]=e
for e in events:assert equal(e,indexed[e['id']])
extra=indexed[117];assert extra['type']=='entity' and extra['bridge_ms']<=last['bridge_ms']
events.append(extra)
clock[0]=last['bridge_ms'];supplemental=hooks.check('recall_eligibility',last,last)
assert supplemental['full_assets_verified'] and supplemental['motion']['full_motion_verified']
assert o.growth.recall is None and o.growth.attack is None and o.growth.summon is None and not o.motion._registered
w=last['world'];pet=w['pets']['0:0']
assert pet['level']==22 and pet['experience']=='102369' and pet['stats'][10:14]==[83,21,211,62]
assert w['player']['experience']=='94539' and w['player']['gold']==17973959 and w['skill_points']==4
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'] and all(q['http_status']==200 for q in r['requests'])
t=r['terminal_state'];assert t['epoch']==990 and t['phase']=='offline' and t['world']is None and not t['latest'] and t['pending']is None and not t['connected'] and not t['ready']
assert t['transport']==dict(last_close=dict(epoch=989,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in ref.c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
assert ref.command_writes(t)=={'zone:send:100':1,'zone:send:105':1}
from owner_pet_positive_assets import _remote_monster_tail
tail=[q for q in rows if q['received_ms']>last['bridge_ms']];entities=deepcopy(w['entities']);generation=w['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,989,row);tailproof.append(pf)
assert r['status']=='failed' and r['failure']['message']=='Current full pet prewrite selection differs' and not r['errors']
assert all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))
lease=json.loads((R/'var/t1776-lease01-active.json').read_text());runtime=json.loads((R/'var/t1776-runtime01.json').read_text())
assert sha('var/t1776-lease01-active.json')==r['root_lease_sha256'] and sha('var/t1776-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1776/growth_root.py') and runtime['driver_source_sha256']==r['source_sha256']
a=dict(status='root_actual989_saved_fields_and_zero_business_verified',original_status=r['status'],report_sha256=sha('var/t1776-growth01/report.json'),raw_sha256=sha('var/t1776-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1776-growth01/execution-sources.tar.gz'),source_count=619,opaque_count=1,raw_count=len(rows),root_growth_proofs=4,prewrite_proofs=0,unsent_candidates=1,full_assets_verified=True,full_motion_verified=True,full_RX_payload_coverage=True,normal_recall_performed=False,complete_six_pockets=False,prior986_saved_fields_verified=True,historical986_missing_BA_preserved=True,owner_level=21,SP=4,strict_initial_HP=79,strict_initial_MP=17,final_pet_HP=83,final_pet_MP=21,pet_XP=102369,owner_XP=94539,gold=17973959,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,rx_payload_gaps={hex(k):v for k,v in gaps.items()},normal_close_verified=True,offline_epoch=990,original_attempt=989,latest989_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,original_checks=o.report['root_growth_checks'][:4],supplemental_last=supplemental,original_failure_reproduced=True,journal_extension=dict(bytes=len(extension),sha256=hashlib.sha256(extension).hexdigest(),event=extra),tailproof=tailproof),indent=2)+'\n')
(D/'journal-extension.ndjson').write_bytes(extension)
(R/'var/t1776/root-audit.json').write_text(json.dumps(a,indent=2)+'\n')
print(json.dumps({k:a[k]for k in('status','raw_count','source_count','offline_epoch','final_pet_HP','final_pet_MP','elapsed_ms')}))
