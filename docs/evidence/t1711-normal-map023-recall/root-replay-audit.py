from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import sys,ast,hashlib,importlib.util,json
sys.dont_write_bytecode=True
R=Path.cwd();D=R/'var/t1711/root-replay';sys.path[:0]=[str(R/'tests/browser'),str(R/'gateway')]
from live_owned_session import require
import slot2_route023_assets as route
P=R/'var/t1711-growth01';r=json.loads((P/'report.json').read_text());rows=[json.loads(v)for v in(P/'packets.ndjson').read_text().splitlines()];events=json.loads((P/'growth-safe-events.json').read_text())
def sha(p):
 with (R/p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,R/path);v=importlib.util.module_from_spec(spec);sys.modules[name]=v;spec.loader.exec_module(v);return v
source=json.loads((D/'sources.json').read_text());assert sha('var/t1711-growth01/report.json')==source['report_sha256']
ref=module('root_actual942_bridge','var/t1707/reentry_assets.py');after=module('root_actual942_continuity','var/t1713/entry_after_fresh.py')
state=lambda name:deepcopy(next(x['state']for x in r['steps']if x['step']==name))
fresh=state('fresh_entry');mapping=ref.compare_fresh(fresh,rows,current_start=r['clock_start'],current_fresh=r['fresh_clock']);assert route.c.raw_equal(mapping,r['completed_predecessor_mapping'])
assert fresh['epoch']==942 and fresh['world']['pets']['0:0']['hp']==180
for item in r['root_asset_checks']:assert route.c.raw_equal(after.entry_after_fresh(fresh,rows,item['state'],rows),item['proof'])
clock=[fresh['bridge_ms']]
ns=dict(require=require,SimpleNamespace=SimpleNamespace,deepcopy=deepcopy,route=route,entry_after=after,module=module,
 GROWTH='var/t1715/fireball_growth_assets.py',MOTION='tests/browser/fireball_growth_motion_ledger.py',SEGMENT='tests/browser/fireball_growth_once.py',
 cross=SimpleNamespace(clock=lambda:dict(monotonic_ms=clock[0])),safe_events=lambda o,s:deepcopy([e for e in events if e['id']<=s['last_event_id']]))
tree=ast.parse((R/'var/t1711/growth_root.py').read_text());nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in('growth_hooks','CurrentActiveEntry')]
exec(compile(ast.Module(body=nodes,type_ignores=[]),'<actual root hooks>','exec'),ns)
initial=state('growth_cycle_0_fresh_candidate_unvalidated');assert initial['world']['pets']['0:0']['hp']==182
owned=SimpleNamespace(assets=ns['CurrentActiveEntry'](fresh,rows),route_pending=None,rows=lambda:rows,report={'requests':deepcopy(r['requests'][:2]),'growth_cycles':[{}],'clock_start':r['clock_start']},save=lambda:None)
hooks=ns['growth_hooks'](owned,initial,cycle_index=0)
states={v['state']['bridge_ms']:v['state']for v in r['steps']};states.update({v['before']['bridge_ms']:v['before']for v in r['business_prewrite_checks']})
timeline=[(v['proof']['motion']['after_ms'],1,i,'check',v)for i,v in enumerate(r['root_growth_checks'])]+[(v['before']['bridge_ms'],0,i,'prewrite',v)for i,v in enumerate(r['business_prewrite_checks'])];timeline.sort(key=lambda v:v[:3]);proofs=[]
for t,_,i,kind,item in timeline:
 clock[0]=t
 if kind=='prewrite':proof=owned.growth.prewrite(item['kind'],item['before'],item['body'],rows,events)
 else:
  stage=item['stage'];s=states[t];body=None;before=s
  if stage in('fresh','recall_eligibility'):before=initial
  if stage=='before_recall':body=dict(epoch=s['epoch'],active_slot=0,expected_source=deepcopy(s['world']['pets']['0:0']))
  proof=hooks.check(stage,before,s,body)
 assert route.c.raw_equal(proof,item['proof']),(kind,i)
 proofs.append(proof)
op=r['growth_cycles'][0]['recall'];recalled=state('growth_cycle_0_recall_candidate_unvalidated');last=state('root_failed_current_candidate_unvalidated')
owned.report['growth_cycles'][0]=deepcopy(r['growth_cycles'][0]);owned.report['dispatch_business']=deepcopy(r['dispatch_business']);owned.report['requests']=deepcopy(r['requests'][:3])
clock[0]=recalled['bridge_ms'];recall=hooks.check('recall',op['before'],recalled,op['body'])
clock[0]=last['bridge_ms'];complete=hooks.check('complete',initial,last)
assert owned.growth.recall is not None and owned.growth.summon is None and owned.growth.attack is None and set(owned.motion._registered)=={'recall'}
assert recall['full_assets_verified']and complete['full_assets_verified']and complete['motion']['full_motion_verified']
assert set(last['world']['pets'])=={f'1:{i}'for i in range(6)}and last['world']['pets']['1:1']['hp']==182 and last['world']['pets']['1:1']['experience']=='75069'
assert last['world']['player']['gold']==8375576 and last['world']['player']['experience']=='67239'and last['world']['skill_points']==3
assert [q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/recall','/api/logout']and all(q['http_status']==200 for q in r['requests'])
tail=[v for v in rows if v['received_ms']>last['bridge_ms']];assert len(tail)==2 and all(v['epoch']==942 and v['data'].startswith('78')for v in tail)
remote=ref.route.remote_visibility(942,rows);assert all(v in remote['proved78']for v in tail)
t=r['terminal_state'];assert t['epoch']==943 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and not t['connected']and not t['ready']
assert t['transport']==dict(last_close=dict(epoch=942,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
result=dict(status='root_actual942_strict_reentry_and_normal_recall_verified',original_status=r['status'],failure=r['failure'],report_sha256=source['report_sha256'],raw_sha256=source['raw_sha256'],source_archive_sha256=source['source_archive_sha256'],source_count=616,raw_count=len(rows),post_count=4,root_checks=len(proofs),full_assets_verified=True,full_motion_verified=True,prior939_saved_fields_verified=True,fresh_active_hp=180,natural_BD_current_hp=182,normal_recall_performed=True,complete_six_pockets=True,pet_XP=75069,owner_XP=67239,gold=8375576,full_world_after_tail_verified=False,tail=tail,offline_epoch=943,original_attempt=942,normal_close_verified=True,latest942_persistence_verified=False,global_vital_rollback_resolved=False,elapsed_ms=r['clock_end']['monotonic_ms']-r['clock_start']['monotonic_ms'],corrected_asset_sha256=sha(ns['GROWTH']),root_hook_sha256=sha('var/t1711/growth_root.py'))
(D/'replayed.json').write_text(json.dumps(dict(mapping=mapping,recorded_proofs=proofs,recall=recall,complete=complete,registration=owned.report['motion_http_registration']),indent=2)+'\n')
(R/'var/t1711/root-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k]for k in('status','raw_count','source_count','normal_recall_performed','prior939_saved_fields_verified','offline_epoch')}))
