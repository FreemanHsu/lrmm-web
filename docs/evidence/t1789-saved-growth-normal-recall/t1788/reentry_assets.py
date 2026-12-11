"""Fixed bounded observation997 -> future active208. Strict saved210/62; older986 BA debt retained."""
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
PINS=json.loads((Path(__file__).parent/'pins.json').read_text())
KEYS={'0:0','1:0','1:2','1:3','1:4','1:5'}
META={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current'}
CASE='var/t1787-growth01'
AUDIT='var/t1787/root-audit.json'
LEASE='var/t1787-lease01.json'
OPAQUE_EVIDENCE=tuple(p for p in PINS if p.endswith('/execution-sources.tar.gz'))
EXTRA=('var/t1788/reentry_assets.py','var/t1788/pins.json',*tuple(p for p in PINS if p not in OPAQUE_EVIDENCE))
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

def origin_bytes(p):return _same_level_origin_bytes(p)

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
  active=initial['0:0'];require(active['resource']==208 and active['level']==22 and active['stats'][10:14]==[210,62,211,62] and active['experience']=='104969','Fixed actual997 active208 Lv22 HP210/MP62/XP104969')
  require(role['stats'][10:14]==[76,15,76,15],'Fixed full owner vitals')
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
 """Fixed997 settled growth endpoint; second recall rejected, not replayable."""
 for path,h in PINS.items():require(file_sha(path)==h,'Pinned997 evidence changed: '+path)
 r=fixed(CASE+'/report.json');a=fixed(AUDIT);lease=fixed(LEASE);post=fixed('var/t1787/root-replay/partial-replayed.json')
 require(r['status']==a['original_status']=='failed' and r['failure']['message']=='HTTP operation rejected/unknown; stop without retry' and not r['errors'],'Preserve exact original HTTP409 failure')
 require(a['status']=='root_actual997_two_settlements_and_rejected_second_recall_verified' and all(a[k]is True for k in ('full_assets_verified','full_motion_verified','full_RX_payload_coverage','prior995_saved_fields_verified')),'Exact full root observation')
 require(a['normal_recall_count']==1 and a['second_recall_HTTP_status']==409 and a['second_recall_wire_sent']is False and a['complete_six_pockets']is False,'Second recall remains unfinished')
 require(a['source_count']==len(r['source_sha256'])==616 and a['report_sha256']==lease['report_sha256']==PINS[CASE+'/report.json'] and a['raw_sha256']==lease['raw_sha256']==r['raw_sha256']==PINS[CASE+'/packets.ndjson'] and a['source_archive_sha256']==PINS[CASE+'/execution-sources.tar.gz'],'Exact original source/report/raw binding')
 require(lease['status']=='released' and lease['slot']==2 and lease['offline_epoch']==a['offline_epoch']==998 and lease['normal_close_verified']is True and lease['root_audit_sha256']==PINS[AUDIT],'Root fresh released998')
 require(post['last_full_proof']['full_assets_verified']is True and post['last_full_proof']['motion']['full_motion_verified']is True and post['original_second_HTTP409']is True and post['second_recall_no_wire']is True,'Full separate last-state replay')
 rows=[json.loads(v)for v in fixed_bytes(CASE+'/packets.ndjson').splitlines()if v.strip()]
 last=one_state(r,'root_failed_current_candidate_unvalidated');w=last['world'];p=w['pets']['0:0']
 require(last['epoch']==997 and len(rows)==170 and set(w['pets'])==KEYS and p['level']==22 and p['experience']=='104969' and p['stats'][10:14]==[210,62,211,62] and w['player']['level']==21 and w['player']['experience']=='97139' and w['player']['gold']==18762232 and w['skill_points']==4 and w['player']['stats'][10:14]==[76,15,76,15],'Exact current997 complete values')
 require(command_writes(last)=={'zone:send:100':1,'zone:send:105':1,'zone:send:141':2,'zone:send:122':2,'zone:send:140':1},'Two summons/attacks, only one recall')
 require([q['path']for q in r['requests']]==['/api/login','/api/characters/select',*(['/api/pets/summon','/api/attack','/api/pets/recall']*2),'/api/logout'] and [q['http_status']for q in r['requests']]==[200]*7+[409,200],'Exact HTTP sequence; no second recall wire')
 require(len(r['root_settlement_checks'])==2 and len(r['cycle_checkpoints'])==1 and a['attacks']==2 and a['moves']==0,'Both attacks already settled; no reuse')
 life=preparation_lifecycle(last,rows);require(equal(_rows(life.snapshot()['records']),w['pets']),'All actual canonical pets')
 op=r['growth_cycles'][1]['summon'];summon=positive_lifecycle(op['before'],op['after'],op['body'],op['body']['request_id'],preparation_lifecycle(op['before'],rows),rows,summon=True,pocket_slot=1,active_slot=0)
 require(summon['receipt']['status']=='confirmed' and equal(summon['receipt'],w['pet_operation']),'Second actual summon remains latest lifecycle operation')
 origin=origin_bytes(p);require(origin==origin_bytes(op['before']['world']['pets']['1:1']),'Exact second summon immutable source')
 import struct
 expected=bytearray(origin);expected[:2]=bytes((0,0));expected[61]=0
 for start,key in((37,'experience'),(45,'base_experience'),(53,'next_experience')):expected[start:start+8]=int(p[key]).to_bytes(8,'little')
 struct.pack_into('<14H',expected,62,*p['stats']);expected[100]=p['synergy']
 expectedview=view(p);expectedview['budget']=0
 require(equal(PetView.from_packet(bytes((0x67,))+expected).public()['view'],expectedview),'Expected serializer copy decodes every observed field')
 original=[q for q in c.logical_rows(rows)if q['data']=='67'+origin.hex()];require(len(original)==1,'Unique source67 from first actual recall')
 updates=[q for q in c.logical_rows(rows)if original[0]['received_ms']<q['received_ms']<=last['bridge_ms']and q['data'][:4]in('bc00','bd00','b600','b800')]
 require(not any(q['data'].startswith('b8')for q in updates) and len([q for q in updates if q['data'].startswith('b600')])==1,'One second-cycle pet XP update, no level substitution')
 tail=[q for q in rows if q['received_ms']>last['bridge_ms']];require(equal(tail,a['tail']),'Exact observed997 tail')
 from owner_pet_positive_assets import _remote_monster_tail
 entities=deepcopy(w['entities']);generation=w['entity_generation'];proof=[]
 for row in tail:generation,item=_remote_monster_tail(entities,generation,997,row);proof.append(item)
 require(equal(proof,a['tailproof'])and a['tail_owned_assets_changed']is False,'Actual remote-only tail proofs')
 t=r['terminal_state'];require(t['epoch']==998 and t['phase']=='offline'and t['world']is None and not t['latest']and t['pending']is None and equal(t['transport'],dict(last_close=dict(epoch=997,complete=True,roles=['login','manager','zone']),manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]))and r['normal_close_verified']is True,'Normal close997/offline998')
 counts=Counter(int(q['data'][:2],16)for q in c.logical_rows(rows));rx={int(k[13:]):v for k,v in t['packet_counts'].items()if k.startswith('zone:receive:')};gaps={k:rx.get(k,0)-counts.get(k,0)for k in set(rx)|set(counts)if rx.get(k,0)!=counts.get(k,0)}
 require(gaps=={0x65:1,0xce:1},'Full997 RX payload coverage with entry metadata only')
 mapping=dict(classification='fixed997_settled_current_active208_next_expected67',source_generation=p['generation'],resource=208,level=22,active_slot=0,origin_hex=origin.hex(),expected_hex=bytes(expected).hex(),offsets=[i for i in range(120)if origin[i]!=expected[i]],raw_updates=deepcopy(updates),budget=dict(before=3,expected_new67=0,offset=61),received_new67=False,persistence_verified=False)
 return dict(state=last,rows=rows,tail=tail,prior_combat=deepcopy(w['combat']),prior_pet_operation=deepcopy(w['pet_operation']),online_interval={'start':r['clock_start']['utc'],'end':r['clock_end']['utc']},offline_epoch=998,source_sha256=deepcopy(PINS),active_origin_mapping=mapping,original_run_status='failed',historical_full_RX_payload_coverage=True,historical986_missing_BA_preserved=True,historical_opaque_rehashed=False,authorization_granted=False,persistence_verified=False)

def compare_fresh(fresh,rows,*,current_start,current_fresh):
 ref=load_reference();old=ref['state']
 for v in(current_start,current_fresh):require(type(v)is dict and set(v)=={'utc','monotonic_ms'},'Exact actual clock');c.clock(v['monotonic_ms'])
 wall=utc_seconds(current_fresh['utc'])-utc_seconds(current_start['utc']);mono=(current_fresh['monotonic_ms']-current_start['monotonic_ms'])/1000
 require(0<=wall<=180 and 0<=mono<=180 and abs(wall-mono)<=1 and utc_seconds(current_start['utc'])>=utc_seconds(ref['online_interval']['end']),'Forward actual180s window')
 require(type(fresh['epoch'])is int and fresh['epoch']>998,'Fresh after released998')
 proof=entry_proof(fresh,rows);selected=c.prefix(fresh,rows)
 require(current_start['monotonic_ms']<=min(q['received_ms']for q in selected)<=fresh['bridge_ms']<=current_fresh['monotonic_ms'],'Actual entry in bounded time')
 want=deepcopy(old['world']['player']);want['entity_id']=proof['initial_owner']['entity_id']
 for k in('hp','mp','max_hp','max_mp'):want.pop(k,None)
 require(equal(want,proof['initial_owner']),'Original new66 all owner fields exact including HP76 MP15 XP/GP/cell')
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
 return dict(status='strict_slot2_active208_fresh_assets_verified',prior_epoch=997,fresh_epoch=fresh['epoch'],full_assets=True,full_assets_verified=True,entry_proof=proof,raw_changes=changes,active_origin_mapping=deepcopy(ref['active_origin_mapping']),initial_natural_pet_updates=deepcopy(proof['initial_natural_pet_updates']),prior_combat=ref['prior_combat'],prior_pet_operation=ref['prior_pet_operation'],prior_tail=ref['tail'],owner_cell=[196,135],pet_prior_auto76_target=old['latest'][1]['target'],pet_server_arrival_verified=False,persistence_verified=False,global_vital_rollback_resolved=False,original_snapshots_modified=False,authorization_granted=False,historical_missing_BA_preserved=True,historical_full_RX_payload_coverage=True)

def entry(state,rows):return entry_proof(state,rows,fresh=True)
