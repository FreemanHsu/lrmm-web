import sys,json,hashlib,copy,struct,importlib.util,datetime as dt,io
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1075-route02-review');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_guidance_flow as flow
import tree_handoff_flow as tree
import test_quest2_return_submit_live as recovery
from live_owned_session import npc
from npc import npc_dialog
from entry import entity_entry
from npc300_recall_preparation import TIMERS
from skills import skill_list,skill_points
from test_fireball_live import differences
read=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
root=load('audit_root','var/t1060_root_runner.py')
r=read('var/t1068-route02/report.json');runtime=read('var/t1068-route02-runtime.json');lease=read('var/t1068-route02-lease-active.json');rawpath=ROOT/'var/t1068-route02/packets.ndjson';rawbytes=rawpath.read_bytes();assert rawbytes.endswith(b'\n');rows=[json.loads(q) for q in rawbytes.splitlines()]
steps={q['step']:q['state'] for q in r['steps']};initial=steps['npc300_fresh'];final=steps['entered_111'];baseline=r['npc300_roster_baseline']['records']
assetchecks=[];previous=initial
for q in r['npc300_assets']:
 s=q['state'];checked=tree.asset_observation(initial,previous,s);assert checked==q['classified'];assert s['world']['quests']==initial['world']['quests'];assetchecks.append(dict(epoch=s['epoch'],bridge_ms=s['bridge_ms'],classification=checked));previous=s
assert tree.assets(previous['world'])==tree.assets(final['world']);assert all(p['storage']==1 for p in final['world']['pets'].values()) and len(final['world']['pets'])==8
entrychecks=[]
allstates=[q['state'] for q in r['steps']]+[q['state'] for q in r['npc300_assets']]
for stored in r['npc300_entries']:
 candidates=sorted([s for s in allstates if s['epoch']==stored['epoch'] and s.get('world') and s['ready']],key=lambda s:s['bridge_ms'])
 good=None
 for s in candidates:
  try:
   proof=flow.entry_proof(rows,s,'slot0-pocket8',baseline,roster_baseline_epoch=initial['epoch'])
   if proof==stored:good=(s,proof);break
  except AssertionError:continue
 assert good is not None,stored['epoch'];s,proof=good
 packets=[bytes.fromhex(q['data']) for q in proof['raw']]
 assert [skill_list(p) for p in packets if p[0]==0x4a]==[s['world']['skills']]
 assert {skill_points(p) for p in packets if p[0]==0x46}=={s['world']['skill_points']}
 assert len([p for p in packets if p[0]==0x44])==1
 entrychecks.append(dict(epoch=s['epoch'],map=s['world']['map'],entry_generation=s['entry_generation'],player_cell=s['world']['player']['cell'],proof=proof))
assert [(q['epoch'],q['map']) for q in entrychecks]==[(753,'057'),(754,'111'),(755,'113'),(756,'113'),(757,'113'),(758,'111')]
# Real gate counters/entry/transports, separate from NPC283 menu evidence.
gates=[]
for after in [q['state'] for q in r['steps'] if q['step']=='npc300_gate_before_assertions']:
 before=max([s for s in allstates if s['epoch']==after['epoch']-1 and s.get('world') and s['bridge_ms']<=after['bridge_ms']],key=lambda s:s['bridge_ms'])
 source=before['world']['map'];proof=flow.transition_proof(before,after,flow.GATES[source][3],'slot0-pocket8',baseline,roster_baseline_epoch=753);gates.append(proof)
assert gates==r['npc300_gates'] and all(q['b1']==0 for q in gates)
requests=Counter(q['path'] for q in r['requests']);assert requests==Counter({'/api/move':65,'/api/npc/open':2,'/api/resync':2,'/api/login':1,'/api/characters/select':1,'/api/npc/select':1,flow.PATH:1,'/api/logout':1});assert len(r['requests'])==74 and all(q['http_status']==200 for q in r['requests'])
move_requests=[q for q in r['requests'] if q['path']=='/api/move'];move_raw=[q for q in rows if q['data'].startswith('75')];assert len(move_raw)==65
for request,packet in zip(move_requests,move_raw):
 p=bytes.fromhex(packet['data']);assert request['body']['epoch']==packet['epoch'] and request['body']['actors'][0]['target']==list(p[3:5])
assert r['prior_route_moves']==4 and 65+4<=140
# Exact one public 300 transaction, original A7, no quest42 and no next22/12/32.
body=next(q['body'] for q in r['requests'] if q['path']==flow.PATH);before=steps['npc300_frozen_check_passage'];after=steps['npc300_terminal_before_assertions_check_passage'];op=flow.receipt_proof(before,after,body,rows);assert [op]==r['npc300_receipts'];assert op['branch']=='pass' and op['result']=='passage_approved' and op['status']=='reply_observed';assert op['observed']['quests']=={} and op['persistence_verified'] is False
counts=Counter(int(q['data'][:2],16) for q in rows);assert counts[0x42]==0 and counts[0xa7]==3 and counts[0xb0]==3 and counts[0xb1]==0
transaction=[q for q in rows if q['epoch']==756 and before['bridge_ms']<=q['received_ms']<=after['bridge_ms']];assert transaction==r['npc300_transaction_raw'][0]
readmenus=[]
for menu in r['npc300_read_menus']:
 raw=[bytes.fromhex(h) for h in menu['raw']];assert len(raw)==1 and sum(q['data']==menu['raw'][0] for q in rows)==1;parsed=npc_dialog(raw[0]);readmenus.append(dict(body=menu['body'],dialog=parsed))
assert [q['body']['expected_resource'] for q in readmenus]==[283,300]
near=npc(steps['npc300_before_read_300_1'],300,near=True);assert near['key']=='5:0' and near['cell']==[63,41]
actual_npc=[dict(raw=q,entity=entity_entry(bytes.fromhex(q['data']))) for q in rows if q['data'].startswith(('6a','6b','6c'))];actual_npc=[q for q in actual_npc if q['entity'].get('kind')==5 and q['entity'].get('resource')==300];assert actual_npc
for start,end in [('npc300_before_cancel_check_passage','npc300_cancel_check_passage'),('npc300_before_refresh','npc300_after_refresh')]:
 a=steps[start];b=steps[end];assert a['epoch']==b['epoch'] and a['packet_counts']==b['packet_counts']
 lower=next(q['ended_utc'] for q in r['snapshot_utc'] if q['label']==start);upper=next(q['ended_utc'] for q in r['snapshot_utc'] if q['label']==end);assert not any(lower<=q['started_utc']<=upper for q in r['http_dispatch_windows'])
assert r['npc300_refresh_zero_POST'] is True and steps['npc300_after_refresh']['npc300_guidance']['operation']==op
flow.historical_receipt(op,steps['npc300_after_post_resync_before_assertions']);flow.historical_receipt(op,final)
# Read one bounded completed local journal slice, retain only safe metadata.
journal=ROOT/'var/standalone-events.ndjson';offset=r['authentication_journal_offset'];end=journal.stat().st_size;assert 0<=end-offset<=16*1024*1024
with journal.open('rb') as stream:stream.seek(offset);journalbytes=stream.read(end-offset)
parsed=[json.loads(q) for q in journalbytes[:journalbytes.rfind(b'\n')+1].splitlines()];parsed=[q for q in parsed if q['id']<=r['terminal_state']['last_event_id'] and q['bridge_ms']<=r['terminal_state']['bridge_ms']]
safe_fields=('id','type','epoch','bridge_ms','phase','retry','reason','attempt','stage','shape','result','direction','role','opcode','bytes')
metadata=[{k:q[k] for k in safe_fields if k in q} for q in parsed if q['type'] in ('phase','protocol','login_status')]
(OUT/'recovery-metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
# Initial authentication uses its frozen original parser on the actual early slice.
auth=load('original_auth',root.AUTH);filtermod=load('original_auth_filter',root.FILTER)
selecting=steps['login_roster'];early=b''.join(json.dumps(q).encode()+b'\n' for q in parsed if q['id']<=selecting['last_event_id'])
class MemoryJournal:
 def stat(self):return SimpleNamespace(st_size=len(early))
 def open(self,mode):return io.BytesIO(early)
initial_auth_rows=filtermod.root_auth_rows(auth,MemoryJournal(),0,runtime['offline_state'],selecting)
initial_auth=auth.auth_boundary(runtime['offline_state'],selecting,r['requests'][:1],initial_auth_rows);assert initial_auth==r['authentication_boundaries'][0]
recoveries=[]
for stage,attempt in [('pre_resync',753),('post_resync',756)]:
 before=steps['npc300_before_'+stage];after=steps['npc300_after_'+stage+'_before_assertions'];events=[q for q in metadata if before['last_event_id']<q['id']<=after['last_event_id']];origin=dict(epoch=attempt,complete=True,roles=['login','manager','zone'])
 checked=recovery.auth_progress(after,events,{},start_epoch=before['epoch']+1,start_retry=before['retry']+1,origin_close=origin,expected_map='113',expected_character='arlen1707')
 stored=next(q for q in r['root_boundaries'] if q['stage']==stage);assert checked==stored['proof'] and stored['origin_close']==origin
 assert after['epoch']==before['epoch']+1 and after['retry']==before['retry']+1 and after['entry_generation']>before['entry_generation'];assert {k:v for k,v in after['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
 assert after['world']['player']['cell']==[63,48] and after['latest'][0]['cell']==after['latest'][0]['target']==[63,48]
 recoveries.append(dict(stage=stage,before_public_epoch=before['epoch'],after_public_epoch=after['epoch'],before_motion=before['latest'][0],after_cell=after['world']['player']['cell'],proof=checked,metadata=events))
# Initial/end assets, all records, source references and full normal logout.
assert r['status']=='observed_guidance_public_recovery' and r['npc300_status']=='observed_public_reply_recovery_and_return' and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required'] and not r['errors'];assert r['persistence_verified'] is False and not r['npc300_used']['ask_guidance']
t=r['terminal_state'];assert all(t[k]==v for k,v in dict(epoch=759,retry=2,mode='standalone',phase='offline',connected=False,ready=False,world=None,pending=None,latest=[]).items());assert t['transport']['last_close']==dict(epoch=757,complete=True,roles=['login','manager','zone']) and t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]
ref=runtime['preparation'];prior=root.preparation_baseline(ref,runtime['offline_state']);assert prior['epoch']==751 and prior['world']['map']=='057' and runtime['offline_state']['epoch']==752;assert tree.asset_observation(prior,prior,initial)==r['preparation_entry_mapping']['classified']
materials={}
for path,key in [('var/t1068-route02-runtime.json','root_runtime_sha256'),('var/t1068-route02-lease-active.json','root_lease_sha256'),('var/t1068-route02/packets.ndjson','raw_sha256'),('docs/evidence/t1074-root/t1060_root_runner.py','root_script_sha256')]:materials[path]=sha(ROOT/path);assert materials[path]==r[key]
assert runtime['driver_source_sha256']==r['source_sha256'];assert lease['source_commit']==runtime['source_commit']==r['source_commit'];assert lease['runtime_sha256']==r['root_runtime_sha256'] and lease['script_sha256']==r['root_script_sha256']
for w in r['http_dispatch_windows']:assert lease['issued_at_utc']<=w['started_utc']<=w['ended_utc']<=lease['expires_at_utc']
duration=(dt.datetime.fromisoformat(r['observed_end_utc'])-dt.datetime.fromisoformat(r['observed_start_utc'])).total_seconds();assert duration+lease['prior_route_elapsed_seconds']<1800
source_fail=[p for p,h in r['source_sha256'].items() if not(ROOT/p).is_file() or sha(ROOT/p)!=h];backend_fail=[p for p,h in runtime['source_sha256'].items() if sha(ROOT/p)!=h]
assert not source_fail and not backend_fail
rawchanges={k:[i for i,(a,b) in enumerate(zip(bytes.fromhex(p['record_hex']),bytes.fromhex(final['world']['pets'][k]['record_hex']))) if a!=b] for k,p in initial['world']['pets'].items()};assert not any(rawchanges.values())
tail=[q for q in rows if q['received_ms']>final['bridge_ms']];assert not tail
out=dict(status='independent_route02_pass_reply_recovery_return_verified',report_sha256=sha(ROOT/'var/t1068-route02/report.json'),raw_count=len(rows),raw_opcodes={hex(k):v for k,v in counts.items()},requests=dict(requests),moves_current=65,moves_prior=4,moves_total=69,execution_seconds=duration,total_execution_seconds=duration+lease['prior_route_elapsed_seconds'],entries=entrychecks,gates=gates,receipt=op,read_menus=readmenus,npc300_actual_originals=actual_npc,asset_observations=assetchecks,initial_authentication=initial_auth,recoveries=recoveries,final_assets=tree.assets(final['world']),pet_raw_changes_initial_to_final=rawchanges,final_timer_classification=r['npc300_assets'][-1]['classified'],final_cell=final['world']['player']['cell'],tail=tail,normal_close_verified=True,terminal_state=t,materials=materials,preparation_reference=ref,source_count=len(r['source_sha256']),current_source_mismatches=source_fail,backend_mismatches=backend_fail,journal_slice=dict(offset=offset,end=end,sha256=hashlib.sha256(journalbytes).hexdigest(),safe_metadata_sha256=sha(OUT/'recovery-metadata.json')),persistence_verified=False,quest42_observed=False,task_acquisition_verified=False)
(OUT/'audit.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:out[k] for k in ('status','report_sha256','raw_count','moves_current','moves_total','execution_seconds','total_execution_seconds','source_count','current_source_mismatches','backend_mismatches','normal_close_verified','quest42_observed','persistence_verified')},indent=2))
