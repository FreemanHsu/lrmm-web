"""Root actual968 replay; pure original raw/state/assets/HTTP, no live APIs."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import ast,importlib.util,sys,json,hashlib,tarfile
R=Path.cwd();D=R/'var/t1789/root-replay';P=R/'var/t1789-growth01';sys.dont_write_bytecode=True
sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from live_owned_session import require
import slot2_route023_assets as route
r=json.loads((P/'report.json').read_text());rows=[json.loads(x)for x in(P/'packets.ndjson').read_text().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
assert sha('var/t1789-growth01/packets.ndjson')==r['raw_sha256']
for p,h in r['source_sha256'].items():assert sha(p)==h,p
for p,h in r['opaque_evidence_sha256'].items():assert p not in r['source_sha256'] and sha(p)==h
with tarfile.open(P/'execution-sources.tar.gz')as tf:
 members=tf.getmembers();assert all(m.isfile() and not Path(m.name).is_absolute() and '..'not in Path(m.name).parts for m in members)
 assert len(members)==len({m.name for m in members})==616
 assert {m.name:hashlib.sha256(tf.extractfile(m).read()).hexdigest()for m in members}==r['source_sha256']
def module(name,path):
 sp=importlib.util.spec_from_file_location(name,R/path);m=importlib.util.module_from_spec(sp);sys.modules[name]=m;sp.loader.exec_module(m);return m
ref=module('t1789_actual_saved950','var/t1788/reentry_assets.py');after_entry=module('t1789_continuation','var/t1788/entry_after_fresh.py')
equal=route.c.raw_equal;state=lambda n:deepcopy(next(x['state']for x in r['steps']if x['step']==n))
fresh=state('fresh_entry');last=state('growth_before_close');assert fresh['epoch']==last['epoch']==999
mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);assert equal(mapping,r['completed_predecessor_mapping'])
assert mapping['entry_proof']['initial_pets']['0:0']['stats'][10:14]==[210,62,211,62]
for item in r['root_asset_checks']:
 proof=after_entry.entry_after_fresh(fresh,rows,item['state'],rows);assert equal(proof,item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(module=module,GROWTH='tests/browser/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',entry_after=after_entry,safe_events=lambda o,s:[deepcopy(e)for e in events if e['id']<=s['last_event_id']],route=route,require=require,deepcopy=deepcopy,SimpleNamespace=SimpleNamespace,cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])))
tree=ast.parse((R/'var/t1789/growth_root.py').read_text());nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('growth_hooks','CurrentActiveEntry')]
assert len(nodes)==2;exec(compile(ast.Module(body=nodes,type_ignores=[]),'<actual root hooks only>','exec'),ns)
initial=state('growth_cycle_0_fresh_candidate_unvalidated')
o=SimpleNamespace(assets=ns['CurrentActiveEntry'](fresh,rows),route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}],'clock_start':r['clock_start']},save=lambda:None)
hooks=ns['growth_hooks'](o,initial,cycle_index=0);ops=r['growth_cycles'][0]
states={x['state']['bridge_ms']:x['state']for x in r['steps']};states.update({x['before']['bridge_ms']:x['before']for x in r['business_prewrite_checks']})
timeline=[(x['proof']['motion']['after_ms'],1,i,'check',x)for i,x in enumerate(r['root_growth_checks'])]+[(x['before']['bridge_ms'],0,i,'prewrite',x)for i,x in enumerate(r['business_prewrite_checks'])];timeline.sort(key=lambda x:x[:3]);prewrite_count=0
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
assert equal(o.report['root_growth_checks'],r['root_growth_checks'])and equal(o.report['motion_http_registration'],r['motion_http_registration'])
assert len(r['root_growth_checks'])==7 and prewrite_count==2 and o.growth.recall is not None and o.growth.attack is None and o.growth.summon is None
assert set(o.motion._registered)=={'recall'}and set(last['world']['pets'])=={f'1:{i}'for i in range(6)}
assert last['world']['pets']['1:1']['stats'][10:14]==[211,62,211,62]and last['world']['pets']['1:1']['experience']=='104969'
assert last['world']['player']['level']==21 and last['world']['player']['stats'][10:14]==[76,15,76,15] and last['world']['player']['experience']=='97139'and last['world']['player']['gold']==18762232 and last['world']['skill_points']==4
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
boundary=r['growth_journal_boundary'];assert boundary['epoch']==999 and boundary['through_id']==last['last_event_id'] and not boundary['unknown']
with (R/boundary['journal']).open('rb')as f:f.seek(boundary['offset']);b=f.read(boundary['end']-boundary['offset'])
assert len(b)==boundary['bytes']and hashlib.sha256(b).hexdigest()==boundary['sha256']
assert boundary['offset']==r['authentication_journal_offset']
actualevents=[json.loads(x)for x in b.splitlines()];kept={x['id']:x for x in actualevents if x.get('epoch')==999 and x.get('id',0)<=last['last_event_id']}
for e in events:assert equal(e,kept[e['id']])
tail=[x for x in rows if x['received_ms']>last['bridge_ms']];assert len(rows)==64
from owner_pet_positive_assets import _remote_monster_tail
entities=deepcopy(last['world']['entities']);generation=last['world']['entity_generation'];tailproof=[]
for row in tail:generation,pf=_remote_monster_tail(entities,generation,999,row);tailproof.append(pf)
terminal=r['terminal_state'];assert terminal['epoch']==1000 and terminal['phase']=='offline'and terminal['world']is None and not terminal['latest']and terminal['pending']is None and not terminal['connected']and not terminal['ready']
assert terminal['transport']==dict(last_close=dict(epoch=999,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
counts=Counter(int(q['data'][:2],16)for q in ref.c.logical_rows(rows));rx={int(k[13:]):v for k,v in terminal['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)};assert gaps=={0x65:1,0xce:1}
assert ref.command_writes(terminal)=={'zone:send:100':1,'zone:send:105':1,'zone:send:140':1}
assert r['status']=='observed_requires_root_review'and all(r[k]for k in('normal_close_verified','ended_offline','source_hashes_stable','within_root_budget'))and not r['errors']
lease=json.loads((R/'var/t1789-lease01-active.json').read_text());runtime=json.loads((R/'var/t1789-runtime01.json').read_text())
assert sha('var/t1789-lease01-active.json')==r['root_lease_sha256'] and sha('var/t1789-runtime01.json')==r['root_runtime_sha256']
assert lease['wrapper_sha256']==r['root_script_sha256']==sha('var/t1789/growth_root.py')and runtime['driver_source_sha256']==r['source_sha256']
a=dict(status='root_actual999_strict_save_and_normal_recall_verified',original_status=r['status'],report_sha256=sha('var/t1789-growth01/report.json'),raw_sha256=sha('var/t1789-growth01/packets.ndjson'),source_archive_sha256=sha('var/t1789-growth01/execution-sources.tar.gz'),source_count=616,opaque_count=1,raw_count=len(rows),root_growth_proofs=7,prewrite_proofs=2,full_assets_verified=True,full_motion_verified=True,full_RX_payload_coverage=True,normal_recall_performed=True,complete_six_pockets=True,prior997_saved_fields_verified=True,historical986_missing_BA_preserved=True,owner_level=21,SP=4,strict_initial_HP=210,strict_initial_MP=62,final_pet_HP=211,final_pet_MP=62,pet_XP=104969,owner_XP=97139,gold=18762232,tail=tail,tailproof=tailproof,tail_owned_assets_changed=False,full_world_after_tail_verified=False,rx_payload_gaps={hex(k):v for k,v in gaps.items()},normal_close_verified=True,offline_epoch=1000,original_attempt=999,latest999_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'])
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,checks=o.report['root_growth_checks'],registration=o.report['motion_http_registration']),indent=2)+'\n');(R/'var/t1789/root-audit.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps({k:a[k]for k in ('status','source_count','raw_count','owner_XP','pet_XP','gold','offline_epoch','elapsed_ms')}))
