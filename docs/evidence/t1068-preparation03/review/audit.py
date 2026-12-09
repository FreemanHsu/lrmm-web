import json,sys,hashlib,struct,importlib.util
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1068-preparation03-review');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_recall_preparation as f
from quickbar_member_item_flow import asset_observation
from pet_control import parse_pet_control
from entry import entity_motion
read=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read('var/t1068-preparation03/report.json');runtime=read('var/t1068-preparation03-runtime.json');lease=read('var/t1068-preparation03-lease-active.json');rec=r['recall_preparation'];initial=rec['initial'];final=rec['final'];epoch=initial['epoch'];rows=[json.loads(x) for x in (ROOT/'var/t1068-preparation03/packets.ndjson').read_text().splitlines()]
prefix=[q for q in rows if q['epoch']==epoch and q['received_ms']<=initial['bridge_ms']];entry=f.entry_proof(prefix,initial);assert entry==rec['entry'];life=f.preparation_lifecycle(initial,prefix)
requests=[q['body'] for q in r['requests'] if q['path']==f.PATH];assert [q['active_slot'] for q in requests]==[1,2] and len({q['request_id'] for q in requests})==2
checks=[];previous=initial
for obs in rec['observations']:
 assert obs['before']==previous
 after=obs['after'];captured=[q for q in rows if q['epoch']==epoch and q['received_ms']<=after['bridge_ms']];assert captured[:len(prefix)]==prefix and captured[len(prefix):]==obs['raw']
 body=next((q for q in requests if after['world'].get('pet_operation',{}).get('request_id')==q['request_id']),None) if obs['stage']=='confirmed' else None
 result=f.interval(previous,after,life,obs['raw'],body=body,baseline=initial);assert result==obs['classification'];assert result['protected_differences']==[]
 checks.append(dict(stage=obs['stage'],raw_count=len(obs['raw']),receipt=result['receipt'],vitals=result['vitals'],clamps=result['source_mp_clamps'],timers=result['timers'],send8c=result.get('send8c'),non_source_count=len(result['non_source_pets'])))
 prefix=captured;previous=after
assert final==previous and rec['pocket_roster']==final['world']['pets'];assert set(final['world']['pets'])=={f'1:{k}' for k in range(8)} and rec['attempts']==[1,2]
assert len(rec['receipts'])==2 and all(p['storage']==1 for p in final['world']['pets'].values())
for key,p in initial['world']['pets'].items():
 if p['storage']==1:assert final['world']['pets'][key]==p
b,a=f.full_assets(initial['world']),f.full_assets(final['world']);b.pop('pets');a.pop('pets');assert b==a
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select',f.PATH,f.PATH,'/api/logout'];assert all(q['http_status']==200 for q in r['requests'])
assert [q['stage'] for q in r['recall_root_boundaries']]==['fresh','confirm_before','confirmed','confirm_before','confirmed']
assert rec['cancellations']==[dict(active_slot=1,post_delta=0),dict(active_slot=2,post_delta=0)]
for slot in (1,2):
 before=next(q for q in r['snapshot_utc'] if q['label']=='recall_before_preview_'+str(slot));cancel=next(q for q in r['snapshot_utc'] if q['label']=='recall_cancel_'+str(slot))
 assert not any(before['ended_utc']<=q['started_utc']<=cancel['ended_utc'] for q in r['http_dispatch_windows'])
body_by_slot={q['active_slot']:q for q in requests};confirmed=[q for q in checks if q['stage']=='confirmed'];assert [q['receipt']['pocket_slot'] for q in confirmed]==[6,7]
assert [(q['clamps'][0]['before_mp'],q['clamps'][0]['after_mp'],q['clamps'][0]['before_max_mp'],q['clamps'][0]['after_max_mp']) for q in confirmed]==[(731,509,1083,509),(750,509,1083,509)]
ref=runtime['preparation_resume'];spec=importlib.util.spec_from_file_location('rootrunner',ROOT/'var/t1060_root_runner.py');rootrunner=importlib.util.module_from_spec(spec);spec.loader.exec_module(rootrunner)
prior,audit=rootrunner.partial_preparation_baseline(ref,runtime['offline_state']);assert prior['epoch']==746 and runtime['offline_state']['epoch']==747
classification=asset_observation(prior,prior,initial,None,consumed=False,max_seconds=3600);assert classification==r['partial_preparation_entry_mapping']['classified'];assert classification['protected_differences']==[] and len(classification['timers'])==9
for q in classification['timers']:
 item=prior['world']['inventory'][q['group']][str(q['slot'])]['item'];assert f.TIMERS[(q['group'],str(q['slot']))]==item;q.update(item=item,delta=q['after']-q['before'])
assert all(prior['world']['pets'][k]['record_hex']==p['record_hex'] for k,p in initial['world']['pets'].items())
debt=[]
for key in ('0:1','0:2'):
 p=initial['world']['pets'][key];rawstats=struct.unpack_from('<14H',bytes.fromhex(p['record_hex']),62);slot=int(key[-1]);updates=[q for q in prefix if bytes.fromhex(q['data'])[:3]==bytes((0xbd,slot,11)) and q['received_ms']<=initial['bridge_ms']]
 assert len(updates)==1 and parse_pet_control(bytes.fromhex(updates[0]['data']))['value']==731 and rawstats[11]==712
 debt.append(dict(actor=key,previous_final_online_mp=prior['world']['pets'][key]['stats'][11],previous_raw_tail_mp=audit['raw_replayed_last_pet_stats'][key][11],new67_mp=712,fresh_bd_mp=731,raw=updates[0],persistence_verified=False))
tail=[q for q in rows if q['received_ms']>final['bridge_ms']];assert len(tail)==6 and all(q['data'].startswith(('78','6d')) for q in tail)
assert r['status']=='observed_recall_preparation' and r['normal_close_verified'] and r['ended_offline'] and not r['errors'] and not r['root_action_required'] and r['source_hashes_stable']
assert rec['status']=='confirmed' and rec['normal_fresh_reentry_required'] and rec['persistence_verified'] is False
s=r['terminal_state'];assert all(s[k]==v for k,v in dict(epoch=749,retry=0,mode='standalone',phase='offline',connected=False,ready=False,world=None,pending=None,latest=[]).items());assert s['transport']['last_close']==dict(epoch=748,complete=True,roles=['login','manager','zone']);assert s['transport']['zone_connections']==0 and s['transport']['handoffs']==[]
assert {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1,'zone:send:140':2}
materials={}
for path,key in [('var/t1068-preparation03-runtime.json','root_runtime_sha256'),('var/t1068-preparation03-lease-active.json','root_lease_sha256'),('var/t1068-preparation03/packets.ndjson','raw_sha256'),('docs/evidence/t1068-preparation02/review/t1060_root_runner.py','root_script_sha256')]:materials[path]=sha(ROOT/path);assert materials[path]==r[key]
assert runtime['driver_source_sha256']==r['source_sha256'];assert lease['source_commit']==runtime['source_commit']==r['source_commit'];assert lease['runtime_sha256']==r['root_runtime_sha256'];assert lease['script_sha256']==r['root_script_sha256']
for w in r['http_dispatch_windows']:assert lease['issued_at_utc']<=w['started_utc']<=w['ended_utc']<=lease['expires_at_utc']
source_fail=[p for p,h in r['source_sha256'].items() if not(ROOT/p).is_file() or sha(ROOT/p)!=h];backend_fail=[p for p,h in runtime['source_sha256'].items() if sha(ROOT/p)!=h];assert not source_fail and not backend_fail
result=dict(status='independent_preparation03_review_complete',report_sha256=sha(ROOT/'var/t1068-preparation03/report.json'),raw_count=len(rows),raw_opcodes={hex(k):v for k,v in Counter(int(q['data'][:2],16) for q in rows).items()},entry_verified=True,all_recalls_verified=True,scope='previous source0 confirmed in01, zero-business loading02, exact remaining1/2 conversions in03',observations=checks,source_profiles=[dict(source=q['source'],destination=q['destination']) for q in rec['receipts']],final_pocket_roster=final['world']['pets'],non_pet_assets=a,entry_timers=classification['timers'],cross_entry_vital_debt=debt,tail=tail,tail_entities=[entity_motion(bytes.fromhex(q['data'])) if q['data'].startswith('78') else dict(opcode='6d',identity=int.from_bytes(bytes.fromhex(q['data'])[1:3],'little'),kind=int.from_bytes(bytes.fromhex(q['data'])[1:3],'little')>>13) for q in tail],materials=materials,reference=ref,source_count=len(r['source_sha256']),source_mismatches=source_fail,backend_mismatches=backend_fail,normal_close_verified=True,terminal_state=s,persistence_verified=False,route_fresh_required=True)
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_count','raw_opcodes','all_recalls_verified','source_count','source_mismatches','backend_mismatches','normal_close_verified','persistence_verified')},indent=2))
