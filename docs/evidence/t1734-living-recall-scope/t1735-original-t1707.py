"""Fixed accepted actual939 -> fresh023 active208. No auth/sender; strict HP180."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
import slot2_exit_assets as route
from test_pet_target_live import preparation_lifecycle,positive_lifecycle,full_assets,origin_bytes
from owner_pet_session import OwnerPetSession,_rows
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from pet_control import parse_pet_control
from gameplay import ground_entry
from skill_effects import apply_skill_effect_snapshot,reset_skill_effect_state
from dye807_assets import command_writes,heartbeat_count
from test_storage_expansion_recovery import utc_seconds
require,equal=c.require,c.raw_equal
PINS=json.loads((Path(__file__).parent/'pins.json').read_text())
KEYS={'0:0','1:0','1:2','1:3','1:4','1:5'}
META={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current'}
CASE='var/t1703-growth01'
AUDIT='var/t1703/root-audit.json'
LEASE='var/t1703-lease01.json'
OPAQUE_EVIDENCE=tuple(p for p in PINS if p.endswith('/execution-sources.tar.gz'))
EXTRA=('var/t1707/reentry_assets.py','var/t1707/pins.json',*tuple(p for p in PINS if p not in OPAQUE_EVIDENCE))
def file_sha(path):
 h=hashlib.sha256()
 with (ROOT/path).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def sha(b):return hashlib.sha256(b).hexdigest()
def fixed_bytes(path):
 b=(ROOT/path).read_bytes();require(sha(b)==PINS[path],'Pinned input changed: '+path);return b
def fixed(path):return json.loads(fixed_bytes(path))
def view(p):return {k:deepcopy(v)for k,v in p.items()if k not in META}
def one_state(report,name):
 found=[x['state']for x in report['steps']if x['step']==name];require(len(found)==1,'One original '+name);return deepcopy(found[0])

def entry_proof(state,rows,*,fresh=True):
 """Six real67 + complete independent assets; never counter.entry's pocket scope."""
 w=state['world'];require(type(state['epoch'])is int and state['epoch']>0 and state['phase']=='online' and state['ready']is True and state['connected']is True,'Complete current online entry')
 require(w['map']=='023' and w['player']['name']=='1707120702' and type(w['player']['type'])is int and w['player']['type']==0,'Fixed slot2/map023')
 require(all(w[k]is True for k in('pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete','synthesis_techniques_complete')) and set(w['pets'])==KEYS,'Complete five pockets plus active0')
 selected=c.prefix(state,rows);logical=c.logical_rows(selected);packets=[bytes.fromhex(x['data'])for x in logical]
 def one(op):
  found=[(r,b)for r,b in zip(logical,packets)if b[0]==op];require(len(found)==1,'One complete asset packet '+hex(op));return found[0]
 raw66,b66=one(0x66);decoded=c.map_entry(b66,raw66['received_ms']);require(decoded['map']=='023','Original map023')
 first=logical.index(raw66);early=logical[:first]
 for row in early:
  b=bytes.fromhex(row['data']);require(b[0]in(0xbc,0xbd) and len(b)>1 and b[1]==0,'Only parsed pre66 active0 notification');parse_pet_control(b)
 allowed={0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x6a,0x6b,0x6c,0x6d,0x78,0x70,0x71,0x77,0xbc,0xbd}
 if not fresh:allowed|={0x8f,0x76}
 require(all(b[0]in allowed for b in packets),'Unknown business/effect/movement in complete entry')
 ground=[]
 for row,b in zip(logical,packets):
  if b[0]==0x70:ground.append(dict(raw=deepcopy(row),parsed=ground_entry(b)))
  elif b[0]in(0x71,0x77):
   require(len(b)==3,'Exact remote ground removal3B');ground.append(dict(raw=deepcopy(row),opcode=b[0]))
 counts=Counter(b[0]for b in packets)
 if fresh:
  for k,v in state['packet_counts'].items():
   require(type(v)is int and 0<=v<=2**32-1,'True bounded packet counter')
   if k.startswith('zone:receive:'):
    op=k[13:];require(op.isdecimal()and str(int(op))==op and 0<=int(op)<=255,'Canonical RX counter')
    n=int(op)
    # 65 handshake and CE initial control are outside public packet capture.
    require(v==counts.pop(n,0) if n not in (0x65,0xce) else v==1,'Full captured RX counts differ')
  require(not counts,'Missing actual RX counter')
  require(equal(command_writes(state),{'zone:send:100':1,'zone:send:105':1}),'Zero-business fresh only');heartbeat_count(state,7)
 petrows=[r for r in logical[first+1:]if r['data'].startswith('67')]
 raw68,b68=one(0x68)
 require(len(petrows)==6 and all(raw66['received_ms']<=r['received_ms']<=raw68['received_ms']for r in petrows),'Six initial67 before inventory barrier')
 require(equal(c.inventory_entry(b68),w['inventory']) and len(w['inventory']['pocket'])==18,'Complete18 inventory/timers')
 for op,parse,key in((0x43,c.parse_quest_snapshot,'quests'),(0x44,c.parse_synthesis_techniques,'synthesis_techniques'),(0x4a,c.skill_list,'skills'),(0x46,c.skill_points,'skill_points')):
  _,b=one(op);require(equal(parse(b),w[key]),'Complete asset projection '+key)
 _,b44=one(0x44);require(equal(w['initial_sections']['0x44'],dict(bytes=len(b44)-1,payload_hex=b44[1:].hex())),'Exact44 source')
 role=deepcopy(decoded['player']);role.update(hp=role['stats'][10],max_hp=role['stats'][12])
 if 'mp'in w['player']:role['mp']=role['stats'][11]
 for row in logical[first+1:]:
  b=bytes.fromhex(row['data'])
  if b[0]in(0xbc,0xbd)and b[1]==3:
   require(b[0]==0xbd,'No owner BC in this fixed bridge');c.natural(role,b)
 require(equal(role,w['player']),'Complete owner original66/naturalBD projection')
 fx=apply_skill_effect_snapshot(reset_skill_effect_state(state['epoch'],role['entity_id']),b66[-(1+2*len(decoded['player']['effects'])):],epoch=state['epoch'],entity=role['entity_id']).public()
 require(not role['effects'] and equal(fx,w['skill_effects']),'Complete empty original effects')
 life=preparation_lifecycle(state,rows)
 visibility=route.remote_visibility(state['epoch'],selected)
 if 'entity_generation' not in w:
  require(visibility['entity_generation']==0 and type(w['entities'])is dict and not w['entities'],'Missing remote generation only before any actual entity entry')
 else:
  require(type(w['entity_generation'])is int and 0<=w['entity_generation']<=2**53-1 and visibility['entity_generation']==w['entity_generation'],'True current remote generation')
 actual={k:v for k,v in w['entities'].items()if v['kind']==4}
 require(set(actual)==set(visibility['entities']),'Current monster keys')
 for k,e in visibility['entities'].items():require(equal(e,{f:actual[k].get(f)for f in e}),'Current original remote fields')
 initial={}
 for row in petrows:
  p=PetView.from_packet(bytes.fromhex(row['data'])).public()['view'];key=f"{p['storage']}:{p['slot']}";require(key not in initial,'No duplicate initial67');initial[key]=p
 if fresh:
  require(equal(w['clock'],decoded['clock']),'Actual raw66 clock binding')
  active=w['pets']['0:0'];require(active['resource']==208 and active['level']==20 and active['stats'][10:14]==[180,58,182,58] and active['experience']=='75069','Fixed actual939 active208 HP180/MP58/XP75069')
  require(role['stats'][10:14]==[73,15,73,15],'Fixed full owner vitals')
  eligible=w['owner_motion_eligibility'];require(type(state['entry_generation'])is int and type(eligible['generation'])is int and eligible['generation']>0 and equal(eligible,dict(epoch=state['epoch'],entry_generation=state['entry_generation'],generation=eligible['generation'],kind='entry',confirmed=False,target=None,motion_revision=None)),'Fresh entry owner command provenance')
  require(set(initial)==KEYS and w['pet_operation']is None and w['combat']=={'target':None,'events':[]} and state['pending']is None and not w['pickup_pending'],'Fresh has no new or inherited active operation')
  require([m['slot']for m in state['latest']]==[0,1],'Exactly owner and active0 motions')
  own=dict(slot=0,cell=role['cell'],target=role['cell'],budget=role['budget'],deadline=decoded['clock']['server_tick'],received_ms=raw66['received_ms'],delay_ms=0,position_valid=True,generation=0)
  require(equal(state['latest'][0],own),'Fresh owner original66 stationary seed')
  rec=life.snapshot()['records']['0:0'];row=next(r for r in petrows if bytes.fromhex(r['data'])[1:3]==b'\x00\x00')
  seed=OwnerPetSession._owner_pet_seed(SimpleNamespace(latest={0:own},pending=None,world=w,motion_proof=True,motion_attack_tainted=False),1,rec,row['received_ms'],True)
  require(equal(state['latest'][1],seed),'Actual owner-pet entry seed, not historical auto76 target')
  for key,p in w['pets'].items():require(equal(view(p),initial[key]),'Fresh initial67 cannot be masked by later pet BC/BD')
 return dict(epoch=state['epoch'],raw_count=len(selected),initial_owner=decoded['player'],owner=role,initial_pets=initial,raw67=deepcopy(petrows),raw68=deepcopy(raw68),early_active_notifications=deepcopy(early),lifecycle_revision=life.snapshot()['revision'],ground_visibility=ground,full_drop_world_verified=False)

def load_reference():
 for path,h in PINS.items():require(file_sha(path)==h,'Fixed939 source/evidence changed: '+path)
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);l=fixed(LEASE);replay=fixed('var/t1703/root-replay/replayed.json')
 require(a['status']=='root_actual939_growth_settlement_and_unsent_recall_verified' and r['status']==a['original_status']=='failed' and equal(r['failure'],a['failure']) and r['failure']['message']=='Current full pet prewrite selection differs','Original unsent stale recall failure retained')
 require(a['full_assets_verified']is True and a['full_motion_verified']is True and a['last_full_asset_motion_replayed']is True and a['source_count']==len(r['source_sha256'])==615,'Accepted complete actual root replay')
 for path in PINS:
  if path.startswith(('gateway/','tests/browser/')):require(r['source_sha256'].get(path)==PINS[path],'Actual frozen pure reducer source differs: '+path)
 require(a['report_sha256']==l['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==l['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'] and a['root_replay_sha256']==PINS['var/t1703/root-replay/audit.json'],'Exact actual report/raw/replay/archive')
 require(a['root_growth_proofs']==len(replay['root_growth_checks'])==17 and a['settlement_proofs']==len(replay['settlement'])==1 and replay['last_full_proof']['full_assets_verified']is True and replay['last_full_proof']['motion']['full_motion_verified']is True,'Pinned full replay endpoints')
 require(l['status']=='released' and l['offline_epoch']==a['offline_epoch']==940 and l['normal_close_verified']is True and l['root_audit_sha256']==PINS[AUDIT] and l['slot']==2 and l['character']=='1707120702','Latest accepted normal release940')
 require(equal(r['opaque_evidence_sha256'],a['opaque_evidence_external_only']) and all(PINS.get(p)==h and p not in r['source_sha256']for p,h in r['opaque_evidence_sha256'].items()),'Original opaque archives externally pinned')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 require(len(rows)==a['raw_count']==77 and {q['epoch']for q in rows}=={939},'Complete original939 raw')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/logout'] and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests']) and a['moves']==a['recalls']==0 and a['summons']==a['attacks']==1,'One actual summon/attack, no recall or motion replay')
 last=one_state(r,'root_failed_current_candidate_unvalidated');w=last['world'];p=w['pets']['0:0']
 require(replay['last_full_proof']['epoch']==939 and equal(replay['last_full_proof']['motion']['after_ms'],last['bridge_ms']),'Accepted complete replay ends at exact original candidate snapshot')
 require(last['epoch']==939 and w['map']=='023' and set(w['pets'])==KEYS and w['player']['cell']==[177,140] and w['player']['stats'][10:14]==[73,15,73,15] and w['player']['experience']=='67239' and w['player']['gold']==8375576 and w['skill_points']==3,'Exact full accepted owner/roster endpoint')
 require(p['resource']==208 and p['variant']==0 and p['level']==20 and p['stats'][10:14]==[180,58,182,58] and p['experience']=='75069' and p['budget']==3,'Exact living actual208 endpoint')
 life=preparation_lifecycle(last,rows)
 require(equal(_rows(life.snapshot()['records']),w['pets']),'Every actual original pet projection replays')
 op=r['growth_cycles'][0]['summon'];before=preparation_lifecycle(op['before'],rows)
 summon=positive_lifecycle(op['before'],op['after'],op['body'],op['body']['request_id'],before,rows,summon=True,pocket_slot=1,active_slot=0)
 require(summon['receipt']['status']=='confirmed' and equal(summon['receipt'],w['pet_operation']) and equal(op['after']['world']['pets']['0:0']['generation'],p['generation']),'Actual8F/BC same active generation')
 source=op['before']['world']['pets']['1:1'];origin=origin_bytes(p)
 require(origin_bytes(source)==origin and origin[:2]==b'\x01\x01' and origin[61]==3 and int.from_bytes(origin[37:45],'little')==73769 and int.from_bytes(origin[82:84],'little')==182 and int.from_bytes(origin[84:86],'little')==58,'Actual immutable original pocket120B')
 prefix=c.prefix(last,rows);xp=[q for q in prefix if q['data'].startswith('b600')]
 require(len(xp)==1 and len(bytes.fromhex(xp[0]['data']))==10 and int.from_bytes(bytes.fromhex(xp[0]['data'])[2:],'little')==75069 and op['after']['bridge_ms']<xp[0]['received_ms'],'Actual same-generation B6 plus1300')
 # Prove the original complete sequence, never a reconstructed HTTP snapshot:
 controls=[q for q in prefix if bytes.fromhex(q['data'])[:2]in(b'\xbc\x00',b'\xbd\x00')]
 require(len(controls)==4 and controls[0]['data'].startswith('bc00') and [q['data']for q in controls[1:]]==['bd000ab000','bd000ab200','bd000ab400'],'Actual BC followed by HP176/178/180 raw chain')
 require(equal(a['actual_natural_hp_packet'],controls[-1]) and a['pet_xp']==[73769,75069] and a['owner_xp']==[65939,67239] and a['gold']==[8004624,8375576],'Accepted actual settlement values')
 expected=bytearray(origin);expected[:2]=b'\x00\x00';expected[61]=0;expected[37:45]=bytes.fromhex(xp[0]['data'])[2:];expected[82:84]=int(p['hp']).to_bytes(2,'little')
 expectedview=view(p);expectedview['budget']=0
 decoded=PetView.from_packet(b'\x67'+expected).public()['view']
 require(equal(decoded,expectedview),'All expected raw120B decode exactly to proved current view except known serialization budget')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
 require(equal(tail,a['tail']) and len(tail)==1 and tail[0]['data']=='78a58002b69db69dc8e11b20','Only fixed known remote78 tail')
 remote=route.remote_visibility(939,rows);require(equal(remote['proved78'][-1],tail[0]),'Known remote tail source')
 require(not any(q['data'].startswith('75')for q in rows) and last['latest'][0]['cell']==last['latest'][0]['target']==[177,140],'No owner movement position exception')
 t=r['terminal_state'];require(t['epoch']==940 and t['phase']=='offline' and t['world']is None and not t['latest'] and t['pending']is None and not t['ready'] and not t['connected'] and equal(t['transport']['last_close'],dict(epoch=939,complete=True,roles=['login','manager','zone'])) and t['transport']['zone_connections']==0 and r['normal_close_verified']is True and r['ended_offline']is True,'Exact normalclose939/offline940')
 mapping=dict(classification='fixed939_actual8F_B6_BCBD_to_new67_expected_bytes',source_generation=p['generation'],resource=208,level=20,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_xp=deepcopy(xp[0]),raw_stats=deepcopy(controls),summon_proof=summon,budget=dict(before=3,expected_new67=0,offset=61,classification='T270_T129_inherited_pocket_base_to_active_serialization_not_speed_or_persistence'),persistence_verified=False)
 return dict(state=last,rows=rows,tail=tail,prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=940,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',root_full_asset_motion_replay_trusted=True,persistence_verified=False)

def compare_fresh(fresh,rows,*,current_start,current_fresh):
 ref=load_reference();old=ref['state']
 for v in(current_start,current_fresh):require(type(v)is dict and set(v)=={'utc','monotonic_ms'},'Exact actual clock');c.clock(v['monotonic_ms'])
 wall=utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc']);mono=(current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
 require(0<=wall<=180 and 0<=mono<=180 and abs(wall-mono)<=1 and utc_seconds(current_start['utc'])>=utc_seconds(ref['online_interval']['end']),'Forward actual180s window')
 require(type(fresh['epoch'])is int and fresh['epoch']>940,'Fresh after released940')
 proof=entry_proof(fresh,rows);selected=c.prefix(fresh,rows)
 require(current_start['monotonic_ms']<=min(q['received_ms']for q in selected)<=fresh['bridge_ms']<=current_fresh['monotonic_ms'],'Actual entry in bounded time')
 want=deepcopy(old['world']['player']);want['entity_id']=proof['initial_owner']['entity_id']
 for k in('hp','mp','max_hp','max_mp'):want.pop(k,None)
 require(equal(want,proof['initial_owner']),'Original new66 all owner fields exact including HP73 MP15 XP/GP/cell')
 changes=[]
 for key,p in old['world']['pets'].items():
  q=fresh['world']['pets'][key];initial=proof['initial_pets'][key];expectedview=view(p);before=origin_bytes(p);after=origin_bytes(q)
  expectedraw=before
  if key=='0:0':
   expectedview['budget']=0;expectedraw=bytes.fromhex(ref['active_origin_mapping']['expected_hex'])
   require(q['origin']['storage']==q['origin']['slot']==0 and after[:2]==b'\x00\x00' and type(q['budget'])is int and q['budget']==after[61]==0,'New actual active0 zero budget serialization')
  require(equal(expectedview,initial),'New67 full current pet fields exact, no HP rollback or regeneration guess')
  require(all(expectedraw[i]==after[i]for i in range(120)if i not in range(96,100)),'Every other120B exact; only existing96..99 cross-entry rule')
  changes.append(dict(key=key,before=before.hex(),after=after.hex(),expected=expectedraw.hex(),offsets=[i for i in range(120)if before[i]!=after[i]],source_generation=p['generation'],new_generation=q['generation']))
 x,y=full_assets(old['world']),full_assets(fresh['world'])
 x['player']=deepcopy(fresh['world']['player']);y['player']=deepcopy(fresh['world']['player'])
 # Full pet equality was proved above; full_assets omits budget/raw metadata.
 require(equal(x,y),'Complete remaining inventory/timer/skills/SP/44/quests mismatch')
 return dict(status='strict_slot2_active208_fresh_assets_verified',prior_epoch=939,fresh_epoch=fresh['epoch'],full_assets=True,full_assets_verified=True,entry_proof=proof,raw_changes=changes,active_origin_mapping=deepcopy(ref['active_origin_mapping']),prior_combat=ref['prior_combat'],prior_pet_operation=ref['prior_pet_operation'],prior_tail=ref['tail'],owner_cell=[177,140],pet_prior_auto76_target=old['latest'][1]['target'],pet_server_arrival_verified=False,persistence_verified=False,global_vital_rollback_resolved=False,original_snapshots_modified=False,authorization_granted=False)

def entry(state,rows):return entry_proof(state,rows,fresh=True)
