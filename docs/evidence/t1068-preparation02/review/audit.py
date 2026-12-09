import json,sys,hashlib,struct
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1068-preparation02-review');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_recall_preparation as f
from quickbar_member_item_flow import asset_observation
from pet_control import parse_pet_control
from entry import entity_motion
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads((ROOT/p).read_text())
r=read('var/t1068-preparation02/report.json');old=read('var/t1068-preparation01/report.json');runtime=read('var/t1068-preparation02-runtime.json');lease=read('var/t1068-preparation02-lease-active.json')
rows=[json.loads(x) for x in (ROOT/'var/t1068-preparation02/packets.ndjson').read_text().splitlines()];prior=next(q['state'] for q in old['steps'] if q['step']=='root_failed_current');fresh=r['steps'][2]['state'];failed=r['steps'][3]['state'];epoch=fresh['epoch']
prefix=[q for q in rows if q['epoch']==epoch and q['received_ms']<=fresh['bridge_ms']];entry=f.entry_proof(prefix,fresh);life=f.preparation_lifecycle(fresh,prefix)
assert f._rows(life.snapshot()['records'])==fresh['world']['pets'];assert len(fresh['world']['pets'])==8 and '0:0' not in fresh['world']['pets']
classified=asset_observation(prior,prior,fresh,None,consumed=False,max_seconds=3600);assert classified['protected_differences']==[] and len(classified['timers'])==9
raw_diffs={}
for key,p in prior['world']['pets'].items():
 before=bytes.fromhex(p['record_hex']);after=bytes.fromhex(fresh['world']['pets'][key]['record_hex']);raw_diffs[key]=[i for i,(a,b) in enumerate(zip(before,after)) if a!=b]
 assert raw_diffs[key]==([96,97,98,99] if key=='1:0' else [])
 assert before[92:96]==after[92:96]
assert f.full_assets(fresh['world'])==f.full_assets(failed['world']) and fresh['world']['pets']==failed['world']['pets']
for q in classified['timers']:
 item=prior['world']['inventory'][q['group']][str(q['slot'])]['item'];assert f.TIMERS[(q['group'],str(q['slot']))]==item;q.update(item=item,delta=q['after']-q['before'])
oldrows=[json.loads(x) for x in (ROOT/'var/t1068-preparation01/packets.ndjson').read_text().splitlines()];debt=[]
for key in ('0:1','0:2'):
 slot=int(key[-1]);tail=[q for q in oldrows if q['received_ms']>prior['bridge_ms'] and bytes.fromhex(q['data'])[:3]==bytes((0xbd,slot,11))];assert len(tail)==1
 value=parse_pet_control(bytes.fromhex(tail[0]['data']))['value'];new=fresh['world']['pets'][key];raw_stats=struct.unpack_from('<14H',bytes.fromhex(new['record_hex']),62)
 updates=[q for q in prefix if bytes.fromhex(q['data'])[:3]==bytes((0xbd,slot,11))];assert len(updates)==1
 assert value==750 and raw_stats[11]==712 and new['stats'][11]==731 and parse_pet_control(bytes.fromhex(updates[0]['data']))['value']==731
 debt.append(dict(actor=key,prior_tail_raw=tail[0],prior_tail_mp=value,new67_mp=raw_stats[11],fresh_bd_raw=updates[0],fresh_mp=new['stats'][11],net_delta=-19,persistence_verified=False))
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/logout'];assert r['recall_preparation']['attempts']==r['recall_preparation']['receipts']==r['recall_preparation']['observations']==[]
assert r['status']=='failed' and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required'] and not r['errors']
t=r['terminal_state'];assert all(t[k]==v for k,v in dict(epoch=747,retry=0,mode='standalone',phase='offline',connected=False,ready=False,world=None,pending=None,latest=[]).items());assert t['transport']['last_close']==dict(epoch=746,complete=True,roles=['login','manager','zone']);assert t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]
assert {k:v for k,v in t['packet_counts'].items() if k.startswith('zone:send:')}=={'zone:send:100':1,'zone:send:105':1}
ref=runtime['preparation_resume'];assert ref['report_sha256']==sha(ROOT/ref['report_path']) and ref['audit_sha256']==sha(ROOT/ref['audit_path']);assert runtime['offline_state']['epoch']==745 and all(runtime['offline_state'][k]==old['terminal_state'][k] for k in ('mode','phase','epoch','retry','world','pending','connected','ready','latest','transport'))
materials={}
for path,key in [('var/t1068-preparation02-runtime.json','root_runtime_sha256'),('var/t1068-preparation02-lease-active.json','root_lease_sha256'),('var/t1068-preparation02/packets.ndjson','raw_sha256'),('docs/evidence/t1068-partial-review/t1060_root_runner.py','root_script_sha256')]:materials[path]=sha(ROOT/path);assert materials[path]==r[key]
assert r['source_sha256']==runtime['driver_source_sha256'];assert lease['source_commit']==runtime['source_commit']==r['source_commit'];assert lease['runtime_sha256']==r['root_runtime_sha256'];assert lease['script_sha256']==r['root_script_sha256']
for w in r['http_dispatch_windows']:assert lease['issued_at_utc']<=w['started_utc']<=w['ended_utc']<=lease['expires_at_utc']
mismatch=[p for p,h in r['source_sha256'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h];backend=[p for p,h in runtime['source_sha256'].items() if sha(ROOT/p)!=h]
tail=[q for q in rows if q['received_ms']>failed['bridge_ms']];assert all(q['data'].startswith('78') for q in tail)
result=dict(status='independent_failed_zero_business_review',original_status=r['status'],all_recalls_verified=False,business_posts=0,normal_close_verified=True,report_sha256=sha(ROOT/'var/t1068-preparation02/report.json'),materials=materials,prior_reference=ref,source_count=len(r['source_sha256']),current_source_mismatches=mismatch,backend_mismatches=backend,original_entry_verified=True,entry=entry,raw_count=len(rows),raw_opcodes={hex(k):v for k,v in Counter(int(q['data'][:2],16) for q in rows).items()},pet_raw_differing_offsets=raw_diffs,pocket0_wire96_before=prior['world']['pets']['1:0']['record_hex'][192:200],pocket0_wire96_after=fresh['world']['pets']['1:0']['record_hex'][192:200],classified=classified,active_vital_debt=debt,final_snapshot_assets=f.full_assets(failed['world']),post_snapshot_tail_entities=[entity_motion(bytes.fromhex(q['data'])) for q in tail],terminal_state=t,persistence_verified=False)
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','raw_count','pet_raw_differing_offsets','pocket0_wire96_before','pocket0_wire96_after','current_source_mismatches','backend_mismatches','normal_close_verified','business_posts')},indent=2))
