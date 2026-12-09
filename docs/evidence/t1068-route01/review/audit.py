import sys,json,hashlib,importlib.util,struct
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1068-route01-review');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_guidance_flow as flow
import tree_handoff_flow as tree
from npc300_recall_preparation import TIMERS
from storage_pet import matches_transfer_record
from test_fireball_live import differences
read=lambda p:json.loads((ROOT/p).read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=read('var/t1068-route01/report.json');runtime=read('var/t1068-route01-runtime.json');lease=read('var/t1068-route01-lease-active.json');rows=[json.loads(x) for x in (ROOT/'var/t1068-route01/packets.ndjson').read_text().splitlines()]
initial=next(q['state'] for q in r['steps'] if q['step']=='npc300_fresh');previous=r['npc300_assets'][-2]['state'];trigger=r['npc300_assets'][-1]['state'];final=next(q['state'] for q in r['steps'] if q['step']=='root_failed_current')
proof0=flow.entry_proof(rows,initial,'slot0-pocket8');assert proof0==r['npc300_entries'][0]
baseline=r['npc300_roster_baseline']['records'];assert baseline==proof0['roster_baseline']
proof1=flow.entry_proof(rows,final,'slot0-pocket8',baseline,roster_baseline_epoch=initial['epoch']);transition=flow.transition_proof(previous,final,flow.GATES['003'][3],'slot0-pocket8',baseline,roster_baseline_epoch=750)
assert transition==dict(source='003',target='057',b1=0,pets67=8,character_profile='slot0-pocket8')
# Preserve original strict-window result without changing any production code.
try:tree.asset_observation(initial,previous,trigger);strict=dict(rejected=False)
except AssertionError as e:strict=dict(rejected=True,error=str(e))
assert strict==dict(rejected=True,error='Unknown or unbounded item timer')
# An independent cumulative audit retains the actual prior snapshot and checks
# its monotonicity separately; using initial as helper previous does not replay a route.
cumulative=tree.asset_observation(initial,initial,trigger);finalcumulative=tree.asset_observation(initial,initial,final)
timers=[]
for group,data in initial['world']['inventory'].items():
 for slot,item in data.items():
  old=item['duration'];prior=previous['world']['inventory'][group][slot]['duration'];new=trigger['world']['inventory'][group][slot]['duration']
  if new!=old:
   assert TIMERS[(group,str(slot))]==item['item'] and 0<new<=prior<=old and old-new==prior-new==7
   assert old-new<=(trigger['bridge_ms']-initial['bridge_ms'])/1000+5
   timers.append(dict(group=group,slot=slot,item=item['item'],initial=old,previous=prior,current=new,delta=-7))
assert len(timers)==9
rawdiff={}
for key,p in initial['world']['pets'].items():
 q=final['world']['pets'][key];a,b=bytes.fromhex(p['record_hex']),bytes.fromhex(q['record_hex']);diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y];assert set(diff)<=set(range(96,100)) and a[92:96]==b[92:96] and matches_transfer_record(a.hex(),b.hex());rawdiff[key]=dict(offsets=diff,before96=a[96:100].hex(),after96=b[96:100].hex())
assert tree.assets(trigger['world'])==tree.assets(final['world']);assert trigger['world']['pets']==final['world']['pets']
assert len(final['world']['pets'])==8 and all(p['storage']==1 for p in final['world']['pets'].values());assert final['latest'][0]['cell']==final['latest'][0]['target']==[175,81]
moves=[q for q in r['requests'] if q['path']=='/api/move'];packets=[q for q in rows if q['data'].startswith('75')];assert len(moves)==len(packets)==4
moveproof=[]
for req,packet in zip(moves,packets):
 b=bytes.fromhex(packet['data']);assert packet['epoch']==req['body']['epoch']==750 and list(b[3:5])==req['body']['actors'][0]['target'];moveproof.append(dict(request=req['body'],raw=packet,from_cell=list(b[1:3]),target=list(b[3:5])))
assert len([q for q in rows if q['data']=='b0' and q['epoch']==750])==1 and not any(q['data'].startswith('b1') for q in rows)
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select']+['/api/move']*4+['/api/logout'];assert all(q['http_status']==200 for q in r['requests']);assert not any(r['npc300_used'].values())
assert r['status']=='failed' and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required'] and not r['errors'];assert r['failure']['message']=='Unknown or unbounded item timer'
t=r['terminal_state'];assert all(t[k]==v for k,v in dict(epoch=752,retry=0,mode='standalone',phase='offline',connected=False,ready=False,world=None,pending=None,latest=[]).items());assert t['transport']['last_close']==dict(epoch=750,complete=True,roles=['login','manager','zone']);assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]
assert {k:v for k,v in t['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':2,'zone:send:114':4}
ref=runtime['preparation'];assert sha(ROOT/ref['report_path'])==ref['report_sha256'] and sha(ROOT/ref['audit_path'])==ref['audit_sha256'];prep=read(ref['report_path']);assert prep['normal_close_verified'] and prep['terminal_state']['epoch']==runtime['offline_state']['epoch']==749
prepared=next(q['state'] for q in prep['steps'] if q['step']=='preparation_ready_for_close');prep_mapping=tree.asset_observation(prepared,prepared,initial);assert prep_mapping==r['preparation_entry_mapping']['classified']
materials={}
for path,key in [('var/t1068-route01-runtime.json','root_runtime_sha256'),('var/t1068-route01-lease-active.json','root_lease_sha256'),('var/t1068-route01/packets.ndjson','raw_sha256'),('docs/evidence/t1068-preparation02/review/t1060_root_runner.py','root_script_sha256')]:materials[path]=sha(ROOT/path);assert materials[path]==r[key]
assert runtime['driver_source_sha256']==r['source_sha256'];assert lease['source_commit']==runtime['source_commit']==r['source_commit'];assert lease['runtime_sha256']==r['root_runtime_sha256'];assert lease['script_sha256']==r['root_script_sha256']
for w in r['http_dispatch_windows']:assert lease['issued_at_utc']<=w['started_utc']<=w['ended_utc']<=lease['expires_at_utc']
source_mismatch=[p for p,h in r['source_sha256'].items() if not(ROOT/p).is_file() or sha(ROOT/p)!=h];backend_mismatch=[p for p,h in runtime['source_sha256'].items() if sha(ROOT/p)!=h]
tail=[q for q in rows if q['received_ms']>final['bridge_ms']];assert tail==[]
result=dict(status='independent_route01_failed_timer_review',report_sha256=sha(ROOT/'var/t1068-route01/report.json'),raw_count=len(rows),raw_opcodes={hex(k):v for k,v in Counter(int(q['data'][:2],16) for q in rows).items()},first_entry=proof0,gate_entry=proof1,transition=transition,moves=moveproof,original_timer_failure=strict,timing=dict(trigger_total=(trigger['bridge_ms']-initial['bridge_ms'])/1000,trigger_previous=(trigger['bridge_ms']-previous['bridge_ms'])/1000,final_total=(final['bridge_ms']-initial['bridge_ms'])/1000,final_previous=(final['bridge_ms']-previous['bridge_ms'])/1000),timer_changes=timers,cumulative_observation=cumulative,final_cumulative_observation=finalcumulative,pet_raw_diff=rawdiff,full_final_assets=tree.assets(final['world']),preparation_reference=ref,preparation_mapping=prep_mapping,materials=materials,source_count=len(r['source_sha256']),current_source_mismatches=source_mismatch,backend_mismatches=backend_mismatch,normal_close_verified=True,terminal_state=t,post_final_snapshot_tail=tail,npc_requests=0,other_business_requests=0,moves_count=4,persistence_verified=False,original_report_status=r['status'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','timing','pet_raw_diff','raw_count','current_source_mismatches','backend_mismatches','normal_close_verified')},indent=2))
