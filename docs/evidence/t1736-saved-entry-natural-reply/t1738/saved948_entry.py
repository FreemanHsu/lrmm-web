"""Fixed observed actual948 -> fresh023 active208. No auth/sender; strict75/17; unresolved settlement retained."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
from collections import Counter
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
import slot2_exit_assets as route
from test_pet_target_live import preparation_lifecycle,positive_lifecycle,full_assets,origin_bytes as _same_level_origin_bytes
from owner_pet_session import OwnerPetSession,_rows
from pet_lifecycle import PetLifecycle
from pet_view import PetView
from pet_control import parse_pet_control
from gameplay import ground_entry
from skill_effects import apply_skill_effect_snapshot,reset_skill_effect_state
from dye807_assets import command_writes,heartbeat_count
from test_storage_expansion_recovery import utc_seconds
require,equal=c.require,c.raw_equal
PINS=json.loads((Path(__file__).parent/'pins948.json').read_text())
KEYS={'0:0','1:0','1:2','1:3','1:4','1:5'}
META={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current'}
CASE='var/t1730-growth01'
AUDIT='var/t1730/root-audit.json'
LEASE='var/t1730-lease01.json'
OPAQUE_EVIDENCE=tuple(p for p in PINS if p.endswith('/execution-sources.tar.gz'))
EXTRA=('var/t1738/saved948_entry.py','var/t1738/pins948.json',*tuple(p for p in PINS if p not in OPAQUE_EVIDENCE))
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

def origin_bytes(p):
 """Only actual948's proved B8 level transition may differ from immutable origin."""
 try:return _same_level_origin_bytes(p)
 except AssertionError:
  origin=p.get('origin',{});raw=bytes.fromhex(origin.get('record_hex',''))
  require(len(raw)==120 and sha(raw)==origin.get('raw_hash')=='13dbed8aa09d4d137f7b9e236923c29dd247357d79ecfa7d002ee2e34a9566b0','Exact actual948 immutable Lv20 origin')
  require(origin['storage']==origin['slot']==1 and raw[:2]==b'\x01\x01' and p['storage']==p['slot']==0 and p['generation']==10 and p['resource']==208 and p['variant']==0 and p['level']==21 and p['experience']=='82869','Only fixed observed948 level-up current identity')
  original=PetView.from_packet(b'\x67'+raw).public()['view']
  require(original['level']==20 and original['experience']=='81569' and original['name']==p['name'],'Original20 source from immediately preceding recall')
  return raw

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
  active=initial['0:0'];require(active['resource']==208 and active['level']==21 and active['stats'][10:14]==[75,17,196,60] and active['experience']=='82869','Fixed actual948 active208 Lv21 HP75/MP17/XP82869')
  require(role['stats'][10:14]==[73,15,73,15],'Fixed full owner vitals')
  eligible=w['owner_motion_eligibility'];require(type(state['entry_generation'])is int and type(eligible['generation'])is int and eligible['generation']>0 and equal(eligible,dict(epoch=state['epoch'],entry_generation=state['entry_generation'],generation=eligible['generation'],kind='entry',confirmed=False,target=None,motion_revision=None)),'Fresh entry owner command provenance')
  require(set(initial)==KEYS and w['pet_operation']is None and w['combat']=={'target':None,'events':[]} and state['pending']is None and not w['pickup_pending'],'Fresh has no new or inherited active operation')
  require([m['slot']for m in state['latest']]==[0,1],'Exactly owner and active0 motions')
  own=dict(slot=0,cell=role['cell'],target=role['cell'],budget=role['budget'],deadline=decoded['clock']['server_tick'],received_ms=raw66['received_ms'],delay_ms=0,position_valid=True,generation=0)
  require(equal(state['latest'][0],own),'Fresh owner original66 stationary seed')
  rec=life.snapshot()['records']['0:0'];row=next(r for r in petrows if bytes.fromhex(r['data'])[1:3]==b'\x00\x00')
  seed=OwnerPetSession._owner_pet_seed(SimpleNamespace(latest={0:own},pending=None,world=w,motion_proof=True,motion_attack_tainted=False),1,rec,row['received_ms'],True)
  require(equal(state['latest'][1],seed),'Actual owner-pet entry seed, not historical auto76 target')
  # Initial67 is the saved-value proof; the actual complete snapshot can be later.
  active_row=next(r for r in petrows if r['data'].startswith('670000'))
  current_view=deepcopy(initial['0:0']);updates=[]
  for row in logical:
   b=bytes.fromhex(row['data'])
   if row['received_ms']<=active_row['received_ms'] or b[0]not in(0xbc,0xbd) or b[1]!=0:continue
   require(b[0]==0xbd,'Fresh active state after67 only natural BD; no BC substitution')
   v=parse_pet_control(b);require(v['index']in(10,11),'Only active HP/MP natural entry deltas')
   i=v['index'];prior=current_view['stats'][i]
   require(prior<=v['value']<=current_view['stats'][i+2],'Original67 to current BD monotone bounded')
   current_view['stats'][i]=v['value'];current_view['hp']=current_view['stats'][10]
   updates.append(dict(raw=deepcopy(row),index=i,before=prior,after=v['value']))
  for key,p in w['pets'].items():require(equal(view(p),current_view if key=='0:0'else initial[key]),'Full original67 plus explicit naturalBD differs from current view')
 return dict(epoch=state['epoch'],raw_count=len(selected),initial_owner=decoded['player'],owner=role,initial_pets=initial,raw67=deepcopy(petrows),raw68=deepcopy(raw68),early_active_notifications=deepcopy(early),lifecycle_revision=life.snapshot()['revision'],ground_visibility=ground,full_drop_world_verified=False,initial_natural_pet_updates=updates if fresh else [])

def load_reference():
 """Pin accepted observation, not second settlement or permission to replay."""
 for path,h in PINS.items():require(file_sha(path)==h,'Fixed948 source/evidence changed: '+path)
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);l=fixed(LEASE);ind=fixed('var/t1732/audit.json');replay=fixed('var/t1730/root-replay/replayed.json')
 require(r['status']==a['original_status']==ind['original_status']=='failed' and equal(r['failure'],a['original_failure']) and r['failure']['message']=='Current monster identity required','Original second-target failure retained')
 require(a['status']=='root_actual948_failed_run_and_postfailure_assets_verified' and ind['status']=='independent_actual948_failed_run_and_postfailure_assets_verified','Fixed root and independent observation reviews')
 for audit in(a,ind):
  require(audit['source_count']==len(r['source_sha256'])==617 and audit['growth_proofs']==31 and audit['prewrites']==10 and audit['http_registrations']==5 and audit['settlements_accepted']==1 and audit['checkpoints']==1,'Original accepted proof counts')
  require(audit['postfailure_full_owned_asset_observation_verified']is True and audit['postfailure_full_motion_verified']is True and audit['postfailure_full_raw_sse_lifecycle_verified']is True,'Full failed endpoint observation proven')
  require(audit['postfailure_settlement_accepted']is False and audit['postfailure_settlement_rejection']=='Settlement target disappeared inside batch' and audit['health_stop']=='pet_half_health_or_death_stop' and audit['second_deaths']==[],'Unresolved second settlement and original low-health stop retained')
  for path,h in audit['source_sha256'].items():require(PINS.get(path)==h,'Reviewed actual source binding: '+path)
 require(l['status']=='released' and l['offline_epoch']==949 and l['normal_close_verified']is True and l['root_audit_sha256']==PINS[AUDIT] and l['slot']==2 and l['character']=='1707120702','Actual released949')
 require(l['report_sha256']==PINS[CASE+'/report.json'] and l['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'],'Original report and raw binding')
 require(equal(r['opaque_evidence_sha256'],a['opaque_external_only']) and all(PINS.get(p)==h and p not in r['source_sha256']for p,h in r['opaque_evidence_sha256'].items()),'External opaque archive bindings only')
 accepted=replay['accepted'];require(len(accepted['checks'])==31 and len(accepted['settlements'])==1 and len(accepted['registrations'])==5 and len(accepted['checkpoints'])==1 and replay['protected_full_field_equal']is True and replay['postfailure_motion']['full_motion_verified']is True,'Pinned original full replay boundaries')
 collection=fixed('var/t1730/post-failure-review/collection.json');events=fixed('var/t1730/post-failure-review/growth-safe-events.json');original=fixed(CASE+'/growth-safe-events.json');boundary=fixed('var/t1730/post-failure-review/growth_journal_boundary.json')
 require(collection['original_report_sha256']==PINS[CASE+'/report.json'] and collection['original_events_sha256']==PINS[CASE+'/growth-safe-events.json'] and collection['source_reader_sha256']==PINS['var/t1730/growth_root.py'] and collection['synthetic_events']is False,'Original journal collector provenance; reader is original root module')
 require(len(original)==138 and len(events)==149 and equal(events[:138],original) and collection['through_event_id']==boundary['through_id']==events[-1]['id']==5728 and equal(collection['original_boundary'],r['growth_journal_boundary']),'Original138 prefix plus11 actual events')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 require(len(rows)==142 and {q['epoch']for q in rows}=={948},'Complete original948 captured rows')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select','/api/pets/summon','/api/attack','/api/pets/recall','/api/pets/summon','/api/attack','/api/logout'] and all(type(q['http_status'])is int and q['http_status']==200 for q in r['requests']),'Actual two attacks and only first recall; never replay')
 last=one_state(r,'root_failed_current_candidate_unvalidated');w=last['world'];p=w['pets']['0:0']
 require(last['epoch']==948 and last['last_event_id']==5728 and replay['postfailure_motion']['after_ms']==last['bridge_ms'] and set(w['pets'])==KEYS and w['map']=='023','Actual full last948 endpoint')
 require(w['player']['cell']==[177,140] and w['player']['level']==20 and w['player']['stats'][10:14]==[73,15,73,15] and w['player']['experience']=='75039' and w['player']['gold']==10925871 and w['skill_points']==3,'Exact owner endpoint')
 require(p['resource']==208 and p['variant']==0 and p['level']==21 and p['stats'][10:14]==[75,17,196,60] and p['experience']=='82869' and p['base_experience']=='81751' and p['next_experience']=='102368' and p['budget']==3,'Exact living ordinary208 observed endpoint, no health normalization')
 life=preparation_lifecycle(last,rows);require(equal(_rows(life.snapshot()['records']),w['pets']),'Every original pet field replays')
 op=r['growth_cycles'][1]['summon'];before=preparation_lifecycle(op['before'],rows)
 summon=positive_lifecycle(op['before'],op['after'],op['body'],op['body']['request_id'],before,rows,summon=True,pocket_slot=1,active_slot=0)
 require(summon['receipt']['status']=='confirmed' and equal(summon['receipt'],w['pet_operation']) and op['after']['world']['pets']['0:0']['generation']==p['generation'],'Actual second summon identity, no fake recall')
 origin=origin_bytes(p);require(origin==origin_bytes(op['before']['world']['pets']['1:1']) and origin[:2]==b'\x01\x01' and origin[61]==3,'Actual immutable pocket origin120B')
 # Expected serializer bytes are a comparison specification, never a fabricated received67.
 # Only current fields evidenced by canonical B8/B6/BC/BD replace their original slots.
 import struct
 expected=bytearray(origin);expected[:2]=b'\x00\x00';expected[35:37]=p['level'].to_bytes(2,'little');expected[61]=0
 for start,key in((37,'experience'),(45,'base_experience'),(53,'next_experience')):expected[start:start+8]=int(p[key]).to_bytes(8,'little')
 struct.pack_into('<14H',expected,62,*p['stats']);expected[100]=p['synergy']
 expectedview=view(p);expectedview['budget']=0
 require(equal(PetView.from_packet(b'\x67'+expected).public()['view'],expectedview),'Expected complete120B must decode to exact observed current view')
 prefix=c.prefix(last,rows);updates=[q for q in prefix if q['received_ms']>op['after']['bridge_ms'] and q['data'][:2]in('b8','b6','bc','bd') and bytes.fromhex(q['data'])[1]==0]
 require([q['data'][:2]for q in updates]==['b8','b6','bc','bd','bd'] and updates[-2]['data']=='bd000a4b00' and updates[-1]['data']=='bd000b1100','Exact level/XP/stats/75/17 original chain')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']]
 require(equal(tail,a['tail']) and equal(tail,ind['tail']) and len(tail)==4 and all(q['data'][:2]in('78','6a')for q in tail),'Exactly four observed remote tail packets')
 # Full tail proof is frozen in both accepted audits; no second-state/death substitution.
 require(len(a['tailproof'])==4 and all(q['kind']in('remote_monster_motion','remote_monster_entry')for q in a['tailproof']) and a['tail_owned_updates']is False and a['full_world_after_tail_verified']is False,'Tail excludes owned mutation; full world not inferred')
 require(not any(q['data'].startswith('75')for q in rows) and last['latest'][0]['cell']==last['latest'][0]['target']==[177,140],'No owner position exception')
 t=r['terminal_state'];require(t['epoch']==949 and t['phase']=='offline' and t['world']is None and not t['latest'] and t['pending']is None and not t['ready'] and not t['connected'] and equal(t['transport']['last_close'],dict(epoch=948,complete=True,roles=['login','manager','zone'])) and r['normal_close_verified']is True and r['ended_offline']is True,'Original normalclose948/offline949')
 mapping=dict(classification='fixed948_observed_B8_B6_BC_BD_to_expected_active67',source_generation=p['generation'],resource=208,level=21,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_updates=updates,summon_proof=summon,budget=dict(before=3,expected_new67=0,offset=61,classification='T270_T129_pocket_base_to_active_serialization'),received_new67=False,persistence_verified=False)
 return dict(state=last,rows=rows,tail=tail,prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=949,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',second_settlement_accepted=False,original_health_stop='pet_half_health_or_death_stop',root_full_asset_motion_observation_trusted=True,authorization_granted=False,persistence_verified=False)
def compare_fresh(fresh,rows,*,current_start,current_fresh):
 ref=load_reference();old=ref['state']
 for v in(current_start,current_fresh):require(type(v)is dict and set(v)=={'utc','monotonic_ms'},'Exact actual clock');c.clock(v['monotonic_ms'])
 wall=utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc']);mono=(current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
 require(0<=wall<=180 and 0<=mono<=180 and abs(wall-mono)<=1 and utc_seconds(current_start['utc'])>=utc_seconds(ref['online_interval']['end']),'Forward actual180s window')
 require(type(fresh['epoch'])is int and fresh['epoch']>949,'Fresh after released949')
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
 # Original initial67 equality and full BD current-view replay were proved above.
 y['pets']['0:0']['stats']=deepcopy(x['pets']['0:0']['stats'])
 # Full pet equality was proved above; full_assets omits budget/raw metadata.
 require(equal(x,y),'Complete remaining inventory/timer/skills/SP/44/quests mismatch')
 return dict(status='strict_slot2_active208_fresh_assets_verified',prior_epoch=948,fresh_epoch=fresh['epoch'],full_assets=True,full_assets_verified=True,entry_proof=proof,raw_changes=changes,active_origin_mapping=deepcopy(ref['active_origin_mapping']),initial_natural_pet_updates=deepcopy(proof['initial_natural_pet_updates']),prior_combat=ref['prior_combat'],prior_pet_operation=ref['prior_pet_operation'],prior_tail=ref['tail'],owner_cell=[177,140],pet_prior_auto76_target=old['latest'][1]['target'],pet_server_arrival_verified=False,persistence_verified=False,global_vital_rollback_resolved=False,original_snapshots_modified=False,authorization_granted=False)

def entry(state,rows):return entry_proof(state,rows,fresh=True)
