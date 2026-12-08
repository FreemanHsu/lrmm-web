"""T820: finite read-only review of immutable failed actual03; never creates a success report."""
from pathlib import Path
import base64
from collections import Counter
import hashlib
import json
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
import verify_map113_live as v
from entry import pet_entry
from pet_control import parse_pet_control
require=v.require
FOLDER=ROOT/'var/t810-map114-actual03'
REPORT_SHA='8b5e79277022405eb5eb6f27376b729d8a7d7dfc95a80df1e9c36afa71bae56c'
require(v.sha(FOLDER/'report.json')==REPORT_SHA,'Review only exact original failed report')
r=json.loads((FOLDER/'report.json').read_text())
require(v.sha(FOLDER/'packets.ndjson')==r['raw_sha256'],'Raw archive hash')
raw=[json.loads(x) for x in (FOLDER/'packets.ndjson').read_text().splitlines()]
original=json.dumps(r,sort_keys=True)
require(r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Pet vitals decreased; stop for root review'} and r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors'] and not r.get('cleanup_error'),'Original incident identity')
import argparse
parser=argparse.ArgumentParser();parser.add_argument('--source-root',type=Path);args=parser.parse_args()
sources=v.verify_sources(r,'114',args.source_root.resolve() if args.source_root else None)
s={x['step']:x['state'] for x in r['steps']}
require(len(s)==len(r['steps']),'Unique snapshots')
start=s['fresh_assets'];end=s['failed_current'];before=s['before_refresh'];after=s['after_refresh'];rec=s['recovered_assets'];terminal=r['terminal_state']
require('final_assets' not in s and len(r['transitions'])==1 and 'returned_113.png' not in r['screenshots'],'Do not invent missing evidence')
require(all(a['received_ms']<=b['received_ms'] for a,b in zip(raw,raw[1:])),'Raw order')
counts=Counter(q['path'] for q in r['requests'])
require(counts=={'/api/login':1,'/api/characters/select':1,'/api/move':8,'/api/resync':1,'/api/logout':1} and len(r['requests'])==12 and all(q['http_status']==200 for q in r['requests']),'Exact observed HTTP budget')
require([r['requests'][i]['path'] for i in (0,1,-1)]==['/api/login','/api/characters/select','/api/logout'] and r['requests'][0]['body']=={'select_character':True} and r['requests'][-1]['body']=={},'Normal request order')
roster=s['login_roster'];gateway=s['login_gateway']
require(gateway['phase']=='offline' and not gateway['connected'] and gateway['world'] is None and gateway['epoch']+1==roster['epoch']==start['epoch']==435,'Fresh login')
require(r['requests'][1]['body']==dict(epoch=435,selection_id=roster['character_selection']['selection_id'],slot=0,name='arlen1707'),'Owned selection')
require(any(c['slot']==0 and c['name']=='arlen1707' and c['status']==0 for c in roster['character_selection']['characters']),'Owned roster')
require(v.writes(start)=={'zone:send:100':1,'zone:send:105':1},'Fresh sends')
checks=[];pet_snapshot_checks=0
for item in r['steps']:
 state=item['state']
 if state.get('world') is None:continue
 v.current(state,v.MODES['114']['gates'])
 require(set(v.writes(state))<={'zone:send:100','zone:send:105','zone:send:114'},'Unknown write')
 checks.append(v.check_assets(item['step'],start,state))
 # Replay actual67 and later BC/BD only into local comparison values, never into report.
 observed={}
 for row in raw:
  if row['epoch']!=state['epoch'] or row['received_ms']>state['bridge_ms']:continue
  body=bytes.fromhex(row['data'])
  if body[0]==0x67:
   p=pet_entry(body);observed[f"{p['storage']}:{p['slot']}"]=p
  elif body[0] in (0xbc,0xbd) and body[1]<3 and f'0:{body[1]}' in observed:
   event=parse_pet_control(body);p=observed[f"0:{event['active_slot']}"]
   if event['kind']=='active_stats':p['stats']=list(event['stats'])
   else:p['stats'][event['index']]=event['value']
 require(set(observed)==set(state['world']['pets']),'Full original67 membership')
 for key,p in observed.items():
  actual=state['world']['pets'][key]
  require(all(actual[k]==p[k] for k in ('storage','slot','resource','name','level','sex','variant','record91','stats')),'Native67/BC/BD pet projection mismatch')
  pet_snapshot_checks+=1
require(r['refresh_zero_POST'] is True and before['epoch']==after['epoch']==436 and before['transport']==after['transport'] and before['latest']==after['latest'] and v.writes(before)==v.writes(after),'Refresh no replay')
require(r['recovery_no_replay'] is True and rec['epoch']==after['epoch']+1 and rec['retry']==after['retry']+1 and v.writes(rec)=={'zone:send:100':1,'zone:send:105':1} and rec['transport']['last_close']['complete'] is True and rec['world']['player']['cell']==next(m['target'] for m in after['latest'] if m['slot']==0),'Recovery only64/69 and actual position')
require(r['recovery_asset_differences']==v.differences(v.assets(after['world']),v.assets(rec['world'])),'Original recovery difference summary')
checks.append(v.check_assets('recovery_window',after,rec))
entry_details=[]
for label,epoch,map_id in [('fresh_assets',435,'113'),('entered_114',436,'114'),('recovered_assets',437,'114'),('failed_current',438,'113')]:
 state=s[label];rows=[x for x in raw if x['epoch']==epoch and x['data'].startswith('66')]
 require(len(rows)==1 and state['epoch']==epoch and state['world']['map']==map_id,'Exact actual entry')
 decoded=v.map_entry(bytes.fromhex(rows[0]['data']),rows[0]['received_ms'])
 require(decoded['map']==map_id and all(decoded['player'][k]==state['world']['player'][k] for k in ('cell','name','type','gold','experience','base_experience','next_experience','free_points')),'Native66 player/map identity')
 entry_details.append(dict(snapshot=label,epoch=epoch,map=map_id,cell=decoded['player']['cell'],raw_received_ms=rows[0]['received_ms']))
require(sum(x['data'].startswith('66') for x in raw)==4 and {x['epoch'] for x in raw}=={435,436,437,438},'No hidden entries')
for p in r['recovery_raw66']+r['transitions'][0]['proof']:
 require(p in raw,'Recorded proof member')
# Exact original request boundaries; final step retains its original failed_current label.
labels=['move_1','move_2','move_3','move_4','entered_114','move_6','move_7','failed_current']
previous=start;index=0;move_index=0;transitions=[];motion_checks=[];ids=set()
for q in r['requests'][2:-1]:
 if q['path']=='/api/resync':
  require(index==6 and q['body']=={'epoch':436} and v.writes(previous)==v.writes(before),'Resync boundary')
  previous=rec;continue
 state=s[labels[index]];index+=1;body=q['body'];actors=body['actors'];epoch=previous['epoch']
 require(body['epoch']==epoch and [a['slot'] for a in actors]==[0,1,2,3] and all(a['generation']==next(m['generation'] for m in previous['latest'] if m['slot']==a['slot']) for a in actors),'Current complete party intent')
 window=[x for x in raw if x['epoch']==epoch and previous['bridge_ms']<=x['received_ms']<=state['bridge_ms']]
 proofs=[]
 for actor in actors:
  found=[(row,u) for row in window if (u:=v.decode_update(bytes.fromhex(row['data']))) and u['slot']==actor['slot'] and u['target']==actor['target']]
  require(len(found)==1,'Unique actual75/76 for original intent')
  row,decoded=found[0];proofs.append(row)
  if state['epoch']==epoch:
   motion=next(m for m in state['latest'] if m['slot']==actor['slot'])
   require(all(motion[k]==decoded[k] for k in ('cell','target','deadline')) and motion['received_ms']==row['received_ms'] and (actor['slot']==0 or motion['budget']==decoded['budget']),'Native movement feedback')
 motion_checks.append(dict(ordinal=index,epoch=epoch,snapshot=labels[index-1],actor_targets=[a['target'] for a in actors],packet_hashes=[hashlib.sha256(bytes.fromhex(p['data'])).hexdigest() for p in proofs]))
 if state['epoch']==epoch:
  move=r['moves'][move_index];move_index+=1
  require(move['plan']['body']==body and move['reply']['epoch']==epoch and move['reply']['request_id'] not in ids,'Normal move plan/reply')
  ids.add(move['reply']['request_id'])
  require(all(p in raw for p in move['proof']),'Move proof membership')
  require(all(next(m for m in state['latest'] if m['slot']==a['slot'])['request_id']==move['reply']['request_id'] for a in actors),'Current request feedback')
  require(v.writes(state)==v.writes(previous)|{'zone:send:114':v.writes(previous).get('zone:send:114',0)+1},'Move write budget')
 else:
  transition=state['transition'];attr,bounds,to_map,arrival=v.MODES['114']['gates'][previous['world']['map']]
  target=actors[0]['target'];metadata=base64.b64decode(previous['world']['map_collision']['metadata_b64'],validate=True);at=2*(target[0]*256+target[1])
  require(v.box(target,bounds) and int.from_bytes(metadata[at:at+2],'little')==attr,'Actual gate attribute+bbox')
  require(transition in state['transitions'] and transition['previous_epoch']==epoch and transition['epoch']==state['epoch']==epoch+1 and transition['from_map']==previous['world']['map'] and transition['to_map']==state['world']['map']==to_map and transition['cell']==state['world']['player']['cell'] and v.box(transition['cell'],arrival) and state['retry']==previous['retry'],'Current gate/layer/epoch')
  require(any(row['data']=='b0' and row['received_ms']==transition['started_ms'] for row in window),'Native B0 boundary')
  require(transition['new_zone_connection'] is True,'Explicit actual cross-zone handoff')
  old=previous['transport'];new=state['transport'];handoff=new['handoffs'][-1]
  require(new['zone_connections']==old['zone_connections']+1 and new['handoffs'][:-1]==old['handoffs'] and handoff['from_port']==old['zone_port'] and handoff['to_port']==new['zone_port'] and old['zone_port']!=new['zone_port'] and transition['started_ms']<=handoff['received_ms']<=handoff['authenticated_ms']<=transition['completed_ms']<=state['bridge_ms'],'Complete cross-zone transport evidence')
  delta=lambda key:state['packet_counts'].get(key,0)-previous['packet_counts'].get(key,0)
  require(all(delta(k)==1 for k in ('zone:send:100','zone:send:105','zone:send:114','zone:receive:102','zone:receive:176')),'Actual cross-zone64/69/72/B0/66 counts')
  if index==5:require(r['transitions'][0]['transition']==transition,'Recorded forward transition')
  transitions.append(dict(original_snapshot=labels[index-1],gate=attr,transition=transition,handoff=handoff))
 previous=state
require(index==8 and move_index==6 and len(transitions)==2 and sum(x['data'].startswith('75') for x in raw)==8 and sum(x['data'].startswith('76') for x in raw)==24,'Exact finite route/motion coverage')
require(end['bridge_ms']-start['bridge_ms']<=1500000,'Time bound')
require(r['ended_offline'] is True and r['normal_close_verified'] is True and terminal['epoch']==end['epoch']+1==439 and terminal['phase']=='offline' and not terminal['connected'] and terminal['world'] is None and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']['complete'] is True and v.writes(terminal)==v.writes(end),'Complete normal logout')
# Record first entry-time absolute BD corrections; do not claim unrecorded exception state.
corrections=[]
for epoch in range(435,439):
 entries={}
 for row in raw:
  if row['epoch']!=epoch:continue
  b=bytes.fromhex(row['data'])
  if b[0]==0x67 and b[1]==0:entries[b[2]]=(row,pet_entry(b))
 for slot in range(3):
  row,p=entries[slot]
  for stat in ((10,11) if slot==0 else (11,)):
   bd=next(x for x in raw if x['epoch']==epoch and x['received_ms']>row['received_ms'] and x['data'].startswith(bytes([0xbd,slot,stat]).hex()))
   event=parse_pet_control(bytes.fromhex(bd['data']))
   require(event['value']==start['world']['pets'][f'0:{slot}']['stats'][stat],'Entry correction equals observed fresh baseline')
   corrections.append(dict(epoch=epoch,slot=slot,stat_index=stat,entry67=p['stats'][stat],first_bd=event['value'],delay_ms=bd['received_ms']-row['received_ms']))
shots={name:v.sha(FOLDER/name) for name in r['screenshots']}
require(list(shots)==['entered_114.png','interior_114.png','refreshed_114.png','recovered_114.png'],'Existing screenshots only')
require(json.dumps(r,sort_keys=True)==original and v.sha(FOLDER/'report.json')==REPORT_SHA,'Original report unchanged')
result=dict(status='limited_independent_review_of_failed_actual03',original_status=r['status'],source_commit=r['source_commit'],report_sha256=REPORT_SHA,raw_sha256=r['raw_sha256'],raw_rows=len(raw),source_files_verified=len(sources),source_matches=sources,request_counts=dict(counts),entry_observations=entry_details,original_snapshot_asset_checks=checks,native_pet_snapshot_comparisons=pet_snapshot_checks,party_movement=motion_checks,gate_observations=transitions,entry_vital_corrections=corrections,terminal_epoch=439,existing_screenshots_sha256=shots,limits=['Original report remains failed; standard observed-success verifier is not satisfied.','No final_assets label, appended return transition report, returned113 screenshot or final source_hashes_stable attestation exists.','failed_current proves later complete returned state, not the exact unsaved state that raised.','Intermediate regenerated HP/MP gains are not shown to persist through entry/resync; native67 and BD reset to this run fresh baseline.','No SQL/crash durability, Windows comparison, combat/NPC business or full-map acceptance.','Visual review belongs to root; this script hashes only the four existing screenshots.'])
print(json.dumps(result,ensure_ascii=False,indent=2))
