"""T1619 pure, same-entry slot2/003 single208 growth sub-ledger.
No sender/auth/recovery/motion implementation. Callback authority stays root-owned.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import importlib.util
import sys
import hashlib,json
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
import fireball_prerequisite_growth as growth
from dye807_assets import command_writes,heartbeat_progress
from test_pet_target_live import preparation_lifecycle,positive_lifecycle
from battle_feedback import decode_battle_feedback
from protocol import decode_update
from player_growth import player_growth_notice,level_alarm
from entry import entity_entry,entity_motion
from gameplay import attack_event,ground_entry
from skills import skill_points
from pet_lifecycle import PetLifecycle
from pet_control import parse_pet_control
from owner_pet_session import _rows
spec=importlib.util.spec_from_file_location('_t1619_private_growth',ROOT/'tests/browser/test_pet_leaf_collection_live.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
g.q.GATES={'003':None,'023':None}
# Private reducer dispatches the already instance-validated map explicitly.
def _settlement_batch(s,events,**kwargs):
 return growth.settlement_batch(s,events,map_id=s['world']['map'],**kwargs)
g.settlement_batch=_settlement_batch
require,equal=c.require,c.raw_equal
REMOTE={0x6a,0x6b,0x6c,0x6d,0x70,0x71,0x77,0x78}
BUSINESS={0x8f,0xbc,0xbd,0x53,0x8e,0x67,0xb6,0xb8,0xba,0x46,0xbe,0x6e,0x7b,0x7c,0x75,0x76,0x92,0x5f}
STAGES={'summon_prewrite','attack_prewrite','recall_prewrite','fresh','before_summon','summon','before_attack','attack_observation','settled','recall_eligibility','before_recall','recall','complete'}

def digest(s):return hashlib.sha256(json.dumps(s,sort_keys=True,allow_nan=False).encode()).hexdigest()

def _counts(s,prefix):
 out={}
 for k,v in s['packet_counts'].items():
  require(type(k)is str and type(v)is int and 0<=v<=2**32-1,'True bounded packet count')
  if k.startswith(prefix):
   op=k[len(prefix):]
   require(op.isascii() and op.isdecimal() and str(int(op))==op and 0<=int(op)<=255,'Canonical RX opcode')
   out[int(op)]=v
 return out

def _events(s,events):
 values=growth.current_events(s,events)
 require(all(e['bridge_ms']<=s['bridge_ms'] for e in values),'Event beyond frozen snapshot')
 return values

def _wire_events(s,events,rows,floor_ms):
 """Old reducer is complemented with raw->SSE coverage and owner BD aliases.
 Only actual RX clocks bind mutation payloads; SSE IDs are never inferred.
 """
 proof=g.growth_raw_proof(s,events,rows)
 life=PetLifecycle(s['epoch'])
 for e in events:
  if e['type']!='owner_pets':continue
  matches=[r for r in rows if r['received_ms']==e.get('received_ms')]
  require(len(matches)==1,'One exact pet RX')
  b=bytes.fromhex(matches[0]['data'])
  if b[0]==0x6e:life.observe_state(0,b[3],s['epoch'],e['sequence'])
  else:life.apply(b,s['epoch'],e['sequence'])
  require(equal(_rows(life.snapshot()['records']),e['pets']),'Strict canonical full PetLifecycle event')
 require(equal(_rows(life.snapshot()['records']),s['world']['pets']),'Strict canonical full current PetLifecycle')
 for row in rows:
  if row['received_ms']<=floor_ms:continue
  b=bytes.fromhex(row['data']);op=b[0]
  kind=None
  if op in(0x67,0x8f,0x53,0x8e) or op in(0xbc,0xbd,0xb6,0xb8) and b[1]<3:kind='owner_pets'
  elif op in(0xb6,0xb8) and b[1]==3:kind='player_growth'
  elif op==0xbc and b[1]==3:kind='player_stats'
  elif op==0xbe:kind='gold'
  elif op in(0x7b,0x7c):kind='combat'
  if kind:
   matched=[e for e in events if e['type']==kind and e.get('received_ms')==row['received_ms']]
   require(len(matched)==1,'Every actual mutation needs one matching safe SSE: '+hex(op))
 # Vitals have no received_ms in real production. Check ordered original
 # owner BD and derived BC/B8 notification values; never assign an RX time.
 expected=[]
 for row in rows:
  if row['received_ms']<=floor_ms:continue
  b=bytes.fromhex(row['data'])
  if b[0]==0xbd and b[1]==3:
   require(len(b)==5 and b[2]<14,'Full owner BD');expected.append((3,b[2],int.from_bytes(b[3:],'little')))
  elif b[:2]in(b'\xbc\x03',b'\xb8\x03'):
   stats=list(g.q.struct.unpack_from('<14H',b,2)) if b[0]==0xbc else player_growth_notice(b)['stats']
   expected.extend((3,i,stats[i])for i in(10,12))
 observed=[(e.get('actor_kind'),e.get('index'),e.get('value'))for e in events if e['type']=='vitals' and e['bridge_ms']>floor_ms and e.get('actor_kind')==3]
 require(equal(expected,observed),'Complete ordered owner vitals notifications differ')
 return proof

def _health(initial,s,rows):
 """Owner first damage remains a stop even if later original BD restores HP."""
 p=deepcopy(initial['world']['player']);owner=p['entity_id'];health=[]
 for r in rows:
  if r['received_ms']<=initial['bridge_ms']:continue
  b=bytes.fromhex(r['data']);op=b[0]
  if op in(0x7b,0x7c):
   e=attack_event(b,owner)
   require(not(e['target']=='3:'+str(owner) and e['damage']>0),'Owner first damage stop')
  if op==0x6e:
   require(len(b)==11,'Full6E');identity=int.from_bytes(b[1:3],'little')
   require(identity!=(3<<13|owner) or b[3]!=1,'Owner death stop')
  if op in(0xbc,0xbd,0xb6,0xb8) and b[1]==3:
   old=p['stats'][10]
   if op in(0xb6,0xb8):p.update(player_growth_notice(b))
   elif op==0xbc:
    require(len(b)==33,'Full owner33B BC');p['stats']=list(g.q.struct.unpack_from('<14H',b,2))
   else:
    require(len(b)==5 and b[2]in(10,11),'Only natural owner HP/MP BD');value=int.from_bytes(b[3:],'little')
    require(p['stats'][b[2]]<=value<=p['stats'][b[2]+2],'Owner natural vital decrease or overflow');p['stats'][b[2]]=value
   require(p['stats'][10]>=old,'Owner first HP decrease stop')
   require(0<p['stats'][10]<=p['stats'][12] and 0<=p['stats'][11]<=p['stats'][13],'Owner vitals bounds')
   health.append(dict(raw=deepcopy(r),owner_stats=deepcopy(p['stats'])))
 return health

def recovery_history(initial, rows, summon, recall):
 """No battle or spending; every living-pet change is actual natural BD.

 Equal BC is accepted only inside a confirmed normal summon/recall receipt.
 A later positive value never erases damage, a decrease or a missing frame.
 """
 pet=initial['world']['pets']['1:1'];vitals=list(pet['stats'])
 owner=initial['world']['player']['entity_id'];bc_counts={'summon':0,'recall':0}
 updates=[]
 for row in rows:
  if row['received_ms']<=initial['bridge_ms']:continue
  wire=bytes.fromhex(row['data']);op=wire[0]
  require(op not in (0xb6,0xb8,0x46,0xbe),'Recovery-only forbids XP/level/SP/gold changes')
  if op in (0x7b,0x7c):
   hit=attack_event(wire,owner)
   require(hit['target']not in ('0:'+str(owner),'3:'+str(owner)) or hit['damage']==0,'Recovery-only owned damage stop')
  if op==0x6e:
   require(len(wire)==11,'Recovery-only full state frame')
   require(int.from_bytes(wire[1:3],'little')not in (owner,(3<<13)|owner) or wire[3]!=1,'Recovery-only owned death stop')
  if op not in (0xbc,0xbd):continue
  parsed=parse_pet_control(wire)
  require(parsed['active_slot']==0,'Recovery-only permits only active0 vital updates')
  if op==0xbc:
   operations=[(kind,operation)for kind,operation in (('summon',summon),('recall',recall))
               if operation is not None and operation['before']['bridge_ms']<row['received_ms']<=operation['after']['bridge_ms']]
   require(len(operations)==1,'Recovery-only BC must belong to a confirmed lifecycle operation')
   kind,operation=operations[0]
   require(operation['proof']['receipt']['status']=='confirmed' and row['epoch']==initial['epoch'], 'Confirmed current lifecycle BC')
   require(any(equal(frame,row)for frame in operation['proof']['raw']),'BC must be in the complete original lifecycle proof')
   source=operation['body']['expected_source']
   require(equal(list(parsed['stats']),vitals) and equal(vitals,source['stats']) and parsed['synergy']==source['synergy'],'Recovery-only BC must retain all current stats and synergy')
   bc_counts[kind]+=1;require(bc_counts[kind]==1,'Only one equal BC per lifecycle operation')
  else:
   require(parsed['index']in (10,11),'Recovery-only permits natural HP/MP BD only')
   index=parsed['index'];value=parsed['value']
   require(vitals[index]<=value<=vitals[index+2],'Recovery-only vital decrease or overflow')
   updates.append(dict(raw=deepcopy(row),index=index,before=vitals[index],after=value))
   vitals[index]=value
 return dict(natural_updates=updates,bc_counts=bc_counts,final_stats=vitals)


def target_raw(state,rows,events,binding):
 """Only the selected remote identity/visibility/HP subprojection, not a world model."""
 key=binding['entity']['key'];entities={};generation=0;observations=[]
 for row in rows:
  b=bytes.fromhex(row['data']);op=b[0];changed=None
  if op in(0x6a,0x6b,0x6c):
   e=entity_entry(b);generation+=1
   e.update(received_ms=row['received_ms'],entry_generation=generation)
   if e['kind']==4:e['motion_revision']=0
   entities[e['key']]=e;changed=e if e['key']==key else None
  elif op==0x78:
   e=entity_motion(b);old=entities.get(e['key'])
   if old is not None:
    if old['kind']==4:old['motion_revision']+=1
    old.update(e,received_ms=row['received_ms']);changed=old if e['key']==key else None
  elif op==0x6e:
   require(len(b)==11,'Full state frame');i=int.from_bytes(b[1:3],'little');k=str(i>>13)+':'+str(i&8191)
   old=entities.get(k)
   if old is not None:
    if old['kind']==4:old['motion_revision']+=1
    old.update(status=b[3],cell=list(b[4:6]),target=list(b[4:6]),received_ms=row['received_ms'])
    if b[3]==1:old['hp']=0
    changed=old if k==key else None
  elif op==0x6d:
   require(len(b)==3,'Full remove frame');i=int.from_bytes(b[1:3],'little');k=str(i>>13)+':'+str((i>>3)&1023)
   entities.pop(k,None)
   if k==key:observations.append(dict(type='entity_removed',key=k))
  elif op in(0x7b,0x7c):
   hit=attack_event(b,state['world']['player']['entity_id']);old=entities.get(hit['target'])
   if old is not None and 'hp'in old:
    old['hp']=max(0,old['hp']-hit['damage']);changed=old if hit['target']==key else None
  if changed is not None:observations.append(dict(type='entity',entity=deepcopy(changed)))
 observed=[e for e in events if e['type']=='entity' and e.get('entity',{}).get('key')==key or e['type']=='entity_removed'and e.get('key')==key]
 require(len(observed)==len(observations),'Every selected target visibility update requires safe SSE')
 for a,e in zip(observations,observed):
  require(a['type']==e['type'],'Selected target event order')
  if a['type']=='entity':require(equal(a['entity'],{k:e['entity'].get(k)for k in a['entity']}),'Target raw/SSE fields differ')
  else:require(a['key']==e['key'],'Target removed identity')
 actual=state['world']['entities'].get(key);want=entities.get(key)
 require((actual is None)==(want is None),'Target removal differs')
 if want is not None:require(equal(want,{k:actual.get(k)for k in want}),'Actual target projection differs from received frames')
 return dict(key=key,observations=observations,current=deepcopy(want),visibility_only=True)

def progress_prefix(initial,state,rows):
 """The shared threshold model also applies before a partial batch closes."""
 p=deepcopy(initial['world']['player']);points=initial['world']['skill_points'];pending=False
 for r in rows:
  if r['received_ms']<=initial['bridge_ms']:continue
  b=bytes.fromhex(r['data'])
  if b[0]in(0xb6,0xb8) and b[1]==3:
   v=player_growth_notice(b)
   if b[0]==0xb8:
    require(not pending and p['level']<22 and v['level']==p['level']+1 and v['free_points']==p['free_points']+5 and v['base_experience']==p['next_experience'],'Adjacent owner B8 threshold/free points only')
    require(int(v['next_experience'])>int(v['base_experience']) and (v['level']!=21 or v['next_experience']=='102368'),'Actual next level threshold')
    pending=True
   else:require(not pending and int(v['experience'])>int(p['experience']),'Positive B6 only after complete B8/46')
   p.update(v)
  elif b[0]==0x46:
   value=skill_points(b);require(pending and value==points+1,'Extra or unrelated46/SP not growth');points=value;pending=False
 require(all(equal(state['world']['player'][k],p[k])for k in ('level','experience','base_experience','next_experience','free_points')) and equal(state['world']['skill_points'],points),'Full actual growth prefix differs')
 return dict(awaiting_level46=pending,level=p['level'],skill_points=points)


def positive_pet_experience(before,after,rows):
 """Original selected208 B6 must increase; a receipt/presence cannot prove gain."""
 from pet_growth import parse_pet_growth
 a=before['world']['pets']['0:0'];b=after['world']['pets']['0:0']
 require(type(a['generation'])is int and equal(a['generation'],b['generation']) and equal(a['resource'],b['resource']) and a['resource']==208,'Same selected208 generation through settlement')
 last=growth.xp(a['experience']);proof=[]
 for row in c.logical_rows(c.prefix(after,rows)):
  if row['received_ms']<=before['bridge_ms']:continue
  raw=bytes.fromhex(row['data'])
  if raw[:2]!=b'\xb6\x00':continue
  value=parse_pet_growth(raw)['experience']
  require(type(value)is int and value>last,'Selected208 B6 must be a strictly positive adjacent XP gain')
  proof.append(dict(received_ms=row['received_ms'],data=row['data'],before=last,after=value));last=value
 require(proof and last==growth.xp(b['experience']),'Selected208 final XP needs its actual positive B6 chain')
 return proof

def _recall_source(p, *, storage=0, slot=0):
    """Closed recovery scope, not a battle health policy or save proof."""
    stats=p.get('stats')
    return (type(stats)is list and len(stats)==14 and all(type(v)is int and 0<=v<=65535 for v in stats)
        and all(type(p.get(k))is int for k in ('resource','variant','level','storage','slot','hp','max_hp'))
        and (p['resource'],p['variant'],p['storage'],p['slot'])==(208,0,storage,slot)
        and 20<=p['level']<=22 and p.get('stats_current')is True
        and 0<p['hp']==stats[10]<=p['max_hp']==stats[12] and 0<=stats[11]<=stats[13])


class GrowthAssets:
 def __init__(self,fresh,rows,events,*,entry_check,motion_check,prepared_active=False,map_id='003',recall_only=False,wounded023_growth=False,recovery_only=False):
  require(callable(entry_check) and callable(motion_check),'Real entry and motion callbacks are mandatory')
  require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023'),'Recall-only requires prepared023')
  self.recall_only=recall_only
  require(type(recovery_only)is bool and (not recovery_only or map_id=='023' and prepared_active is False and recall_only is False and wounded023_growth is False),'Recovery-only requires separate six-pocket023 scope')
  self.recovery_only=recovery_only
  require(type(wounded023_growth)is bool and (not wounded023_growth or map_id=='023' and prepared_active is False and recall_only is False),'Wounded growth requires explicit six-pocket023 without recall-only')
  self.wounded023_growth=wounded023_growth
  self.map_id=growth.growth_map(map_id)
  require(fresh['world']['map']==self.map_id and fresh['world']['player']['name']=='1707120702' and fresh['world']['player']['type']==0,'Only selected slot2 growth map')
  require(type(prepared_active)is bool,'Explicit prepared_active boolean')
  require(recall_only or self.map_id=='003' or not prepared_active,'Map023 starts from six pockets only')
  self.prepared_active=prepared_active
  wanted={f'1:{i}'for i in range(6)}
  if prepared_active:wanted.remove('1:1');wanted.add('0:0')
  require(set(fresh['world']['pets'])==wanted,'Exact six-pet initial layout')
  p=fresh['world']['pets']['0:0'if prepared_active else'1:1'];owner=fresh['world']['player']
  if prepared_active:
   require(p['storage']==0 and p['slot']==0 and (_recall_source(p) if recall_only else p['hp']==182 and p['stats'][11]==58) and p['stats_current']is True and type(p['generation'])is int and p['generation']>0,'Prepared current active208 HP182/MP58')
   require(fresh['pending']is None and not fresh['world']['combat']['target'] and not fresh['world']['pickup_pending'],'Peaceful prepared entry')
  pet_level=(type(p['level'])is int and 20<=p['level']<=65535) if self.map_id=='023' else p['level']==20
  normal_source=(p['resource'],p['variant'])==(208,0) and pet_level and (type(p['hp'])is int and type(p['max_hp'])is int and 0<p['hp']<=p['max_hp'] and 2*p['hp']>p['max_hp'] if wounded023_growth else (0<p['hp']<=p['max_hp'] if recall_only else p['hp']==p['max_hp']>0)) and (_recall_source(p) if recall_only else p['stats'][11]==p['stats'][13])
  require(_recall_source(p,storage=1,slot=1) if recovery_only else normal_source,'Ordinary208 source for explicit scope')
  if recall_only:
   require(_recall_source(p) and type(owner['level'])is int and type(fresh['world']['skill_points'])is int and (owner['level'],fresh['world']['skill_points'])in((20,3),(21,4)),'Living208 recall-only source and owner20/SP3 or21/SP4')
  elif self.map_id=='023':
   require(type(owner['level'])is int and type(fresh['world']['skill_points'])is int and (owner['level'],fresh['world']['skill_points'])in((20,3),(21,4)),'Map023 owner20/SP3 or21/SP4')
   require(p['storage']==1 and p['slot']==1 and p['stats_current']is True and type(p['generation'])is int and p['generation']>0,'Map023 current pocket1 source')
  else:require(owner['level']==20 and fresh['world']['skill_points']==3,'Fresh owner20/SP3')
  require(owner['hp']==owner['max_hp']>0,'Fresh full ownerHP')
  require(len(fresh['world']['inventory']['pocket'])==18 and any(x['item']==8326 for x in fresh['world']['inventory']['pocket'].values()),'Full18 pocket inventory including8326')
  self.entry=entry_check(deepcopy(fresh),deepcopy(rows))
  require(type(self.entry)is dict,'Complete selected-map entry evidence required')
  self.motion_check=motion_check;self.initial=deepcopy(fresh);self.previous=deepcopy(fresh)
  self.prefix=deepcopy(c.prefix(fresh,rows));self.events=deepcopy(_events(fresh,events))
  self.reference=g.growth_reference(fresh);self.reference['_battle_binding']=None
  self.base_counts=_counts(fresh,'zone:receive:');self.base_writes=command_writes(fresh)
  self.initial_raw_counts=Counter(bytes.fromhex(r['data'])[0]for r in c.logical_rows(self.prefix))
  self.summon=None;self.attack=None;self.recall=None;self.settled=False;self.attack_sent=False
  self.accepted={digest(fresh)}
  _wire_events(fresh,self.events,c.logical_rows(self.prefix),fresh['bridge_ms'])

 @classmethod
 def from_checkpoint(cls,previous,fresh,rows,events,*,motion_check):
  """Start one further round from an ACTUAL completed same-entry recall.
  This is not entry proof, recovery, or a replacement/synthetic 66 snapshot.
  The caller supplies a new real MotionLedger rooted at this same checkpoint.
  """
  require(isinstance(previous,cls),'Previous real GrowthAssets ledger required')
  complete=previous.check('complete',previous.initial,fresh,None,rows,events)
  require(complete['full_assets_verified']is True and callable(motion_check),'Completed assets and real next motion callback required')
  require(previous.summon is not None and previous.attack is not None and previous.attack_sent and previous.settled and previous.recall is not None,'Checkpoint needs completed summon/positive settlement/recall round')
  owner=fresh['world']['player'];pet=fresh['world']['pets']['1:1']
  require(type(owner['level'])is int and type(fresh['world']['skill_points'])is int and (owner['level'],fresh['world']['skill_points'])in((20,3),(21,4)),'Proved owner20/SP3 or21/SP4 only')
  require(fresh['pending']is None and not fresh['world']['combat']['target'],'Peaceful completed checkpoint required')
  require(pet['resource']==208 and pet['variant']==0 and pet['storage']==1 and pet['slot']==1 and pet['stats_current']is True and type(pet['level'])is int and pet['level']>=20,'Current recalled ordinary208 required')
  require(owner['hp']==owner['max_hp']>0 and (type(pet['hp'])is int and type(pet['max_hp'])is int and 0<pet['hp']<=pet['max_hp'] and 2*pet['hp']>pet['max_hp'] if previous.wounded023_growth else pet['hp']==pet['max_hp']>0) and pet['stats'][11]==pet['stats'][13],'Next round requires full owner HP and full pet HP/MP')
  result=cls.__new__(cls)
  result.map_id=previous.map_id
  result.wounded023_growth=previous.wounded023_growth
  require(not result.wounded023_growth or result.map_id=='023' and not previous.prepared_active and not previous.recall_only,'Wounded checkpoint inherits only six-pocket023 mode')
  require(not previous.recall_only and not previous.recovery_only,'Recovery/recall-only cannot start another growth cycle')
  result.prepared_active=False
  result.recall_only=False
  result.recovery_only=False
  result.entry=dict(kind='same_entry_completed_checkpoint',new_entry_verified=False,
   checkpoint_sha256=digest(fresh),previous_initial_sha256=digest(previous.initial),complete=deepcopy(complete))
  result.motion_check=motion_check;result.initial=deepcopy(fresh);result.previous=deepcopy(fresh)
  # Whole accepted raw/event prefix remains immutable; only the per-round
  # cumulative counter and settlement baselines advance to this exact snapshot.
  result.prefix=deepcopy(previous.prefix);result.events=deepcopy(previous.events)
  result.reference=g.growth_reference(fresh);result.reference['_battle_binding']=None
  result.base_counts=_counts(fresh,'zone:receive:');result.base_writes=command_writes(fresh)
  result.initial_raw_counts=Counter(bytes.fromhex(r['data'])[0]for r in c.logical_rows(result.prefix))
  result.summon=None;result.attack=None;result.recall=None;result.settled=False;result.attack_sent=False
  result.accepted={digest(fresh)}
  result._checkpoint_start_ms=getattr(previous,'_checkpoint_start_ms',previous.initial['bridge_ms'])
  result.checkpoints=deepcopy(getattr(previous,'checkpoints',[]))+[deepcopy(result.entry)]
  # Run actual full asset/RX/SSE and new motion acceptance before publishing.
  result.check('fresh',fresh,fresh,None,rows,events)
  return result

 def _context(self,s):
  a=self.initial;w=s['world'];p=w['player']
  require(all(type(s[k])is int and s[k]==a[k]for k in('epoch','entry_generation','retry')) and s['phase']=='online' and s['ready']is True and s['connected']is True,'Exact same live entry')
  require(w['map']==a['world']['map']==growth.growth_map(self.map_id) and equal(p['entity_id'],a['world']['player']['entity_id']) and equal(p['cell'],a['world']['player']['cell']),'Map/entity/cache cell cannot be omitted by old ledger')
  require(all(type(v)is int and 0<=v<=65535 for v in p['stats']) and len(p['stats'])==14 and all(type(p[k])is int for k in ('level','gold','free_points','budget','hp','max_hp')) and type(w['skill_points'])is int,'True complete owner integers')
  for k in ('inventory','skills','quests','synthesis_techniques','synthesis_techniques_complete'):
   require(equal(w[k],a['world'][k]),'Strict unchanged '+k)
  require(equal(w['initial_sections'].get('0x44'),a['world']['initial_sections'].get('0x44')),'Full original44 unchanged')
  require(equal(w['skill_effects'],a['world']['skill_effects']) and equal(p['effects'],a['world']['player']['effects']),'Full effect projection unchanged')
  require(equal(s['transport'],a['transport']),'Same transport/no recovery')
  require(0<=c.clock(s['bridge_ms'])-getattr(self,'_checkpoint_start_ms',a['bridge_ms'])<600000,'600s same-entry subledger')
  require(all(w[k]is True for k in(*g.FIELDS[-3:],*g.GROWTH_EXTRA[-1:])) and len(w['pets'])==6,'Complete six-pet asset state')
  require(not w['pickup_pending'] and w['inventory_operation']is None,'No inventory/pickup business')
  for k in ('shop_session','storage_session'):
   require(equal(s[k],a[k]),'Unchanged shop/storage session')

 def _raw(self,s,rows,events):
  raw=c.prefix(s,rows)
  require(equal(c.prefix(self.previous,rows),self.prefix),'Previously accepted raw prefix changed')
  es=_events(s,events)
  require(equal([e for e in es if e['id']<=self.previous['last_event_id']],self.events),'Previously accepted safe event prefix changed')
  logical=c.logical_rows(raw);now=_counts(s,'zone:receive:');counts=Counter(bytes.fromhex(r['data'])[0]for r in logical)
  for op in set(now)|set(self.base_counts)|set(counts)|set(self.initial_raw_counts):
   require(now.get(op,0)-self.base_counts.get(op,0)==counts.get(op,0)-self.initial_raw_counts.get(op,0),'Every cumulative RX needs exact captured body: '+hex(op))
  for row in logical:
   if row['received_ms']<=self.initial['bridge_ms']:continue
   b=bytes.fromhex(row['data']);op=b[0]
   require(op in REMOTE|BUSINESS,'Unknown/new business RX '+hex(op))
   if op==0xba:level_alarm(b) # Presentation only, no asset/event inference.
   if op in(0x92,0x5f):decode_battle_feedback(b)
   if op in(0x6a,0x6b,0x6c):
    entity=entity_entry(b)
    if entity['kind']==4:require(len(b)==(26 if op==0x6c else 20),'Exact monster entry length')
   if op==0x78:entity_motion(b)
   if op==0x70:ground_entry(b)
   if op in(0x6d,0x71,0x77):require(len(b)==3,'Exact visibility removal length')
   if op in(0xbc,0xbd,0xb6,0xb8):require(len(b)>1 and b[1]in(0,3),'Only owner and selected208 updates')
   if op==0x76:
    update=decode_update(b)
    require(len(b)==10 and update is not None and update['slot']==1,'Only selected active0 motion')
   if op==0x75:require(len(b)==9,'Full owner motion')
  return raw,logical,es

 def _pet(self,kind,before,after,body,logical):
  require(type(body)is dict and type(body.get('request_id'))is str and body['request_id'],'Real pet request ID')
  wanted=dict(epoch=before['epoch'],active_slot=0,expected_source=deepcopy(before['world']['pets']['1:1'if kind=='summon'else'0:0']),request_id=body['request_id'])
  if kind=='summon':wanted.update(pocket_slot=1,expected_target=None)
  require(equal(wanted,body),'Exact current full pet source/body')
  life=preparation_lifecycle(before,logical)
  proof=positive_lifecycle(before,after,body,body['request_id'],life,logical,summon=kind=='summon',pocket_slot=1,active_slot=0)
  require(proof['receipt']['status']=='confirmed','Only complete confirmed lifecycle')
  return dict(before=deepcopy(before),body=deepcopy(body),after=deepcopy(after),proof=proof)

 def check(self,stage,before,after,body,rows,events,binding=None):
  require(stage in STAGES,'Closed root hook stage')
  require(not self.recovery_only or stage not in ('before_attack','attack_prewrite','attack_observation','settled'),'Recovery-only forbids attack or settlement')
  require(not self.recall_only or stage in ('fresh','recall_eligibility','before_recall','recall_prewrite','recall','complete'),'Recall-only rejects non-recall stage')
  require(not self.prepared_active or stage not in('before_summon','summon_prewrite','summon'),'Prepared active cannot summon')
  self._context(before);self._context(after)
  require(self.previous['bridge_ms']<=after['bridge_ms'],'Observation order')
  raw,logical,es=self._raw(after,rows,events)
  summon,attack,recall=deepcopy(self.summon),deepcopy(self.attack),deepcopy(self.recall)
  if stage=='fresh':require(equal(before,self.initial) and equal(after,self.initial),'Only original fresh hook')
  attack_sent=self.attack_sent or stage in('attack_observation','settled')
  if stage=='before_summon':require(summon is None and equal(before,after) and equal(before['world']['pets'],self.initial['world']['pets']),'One initial summon only')
  if stage=='summon':
   require(summon is None and attack is None and recall is None,'No repeated summon')
   require(digest(before)in self.accepted,'Summon source must be a fully proved observation')
   summon=self._pet('summon',before,after,body,logical)
  if stage=='before_attack':
   require((summon is not None or self.prepared_active) and attack is None and recall is None and equal(before,after),'One attack reservation')
   require(type(body)is dict and set(body)=={'epoch','target','expected_target','actor','generation'} and type(body['actor'])is int and body['actor']==0 and equal(body['epoch'],after['epoch']) and equal(body['generation'],after['world']['pets']['0:0']['generation']),'Exact selected pet attack intent')
   actual=growth.current_target(before,body['target'],map_id=self.map_id)
   target_raw(before,logical,es,actual)
   require(equal(body['expected_target'],{k:actual['entity'][k]for k in('resource','entry_generation')}),'Current target resource/generation')
   if binding is not None:require(equal(binding,actual),'External target binding differs')
   attack=dict(before=deepcopy(before),body=deepcopy(body),binding=actual)
  if stage in('attack_observation','settled'):
   require(attack is not None and equal(before,attack['before']) and equal(body,attack['body']),'Only bound single attack observations')
  if stage in('recall_eligibility','before_recall'):
   require((summon is not None or self.prepared_active) and recall is None and (attack is None or self.settled),'No recall with unresolved settlement')
  if stage=='recall':
   require((summon is not None or self.prepared_active) and recall is None and (attack is None or self.settled),'Only one clean recall')
   require(digest(before)in self.accepted,'Recall source must be a fully proved observation')
   recall=self._pet('recall',before,after,body,logical)
  if stage.endswith('_prewrite'):
   require(equal(before,after),'Prewrite requires one actual current observation')
   kind=stage.removesuffix('_prewrite')
   if kind=='attack':
    require(attack is not None and not self.attack_sent and recall is None and equal(body,attack['body']),'Same unspent attack reservation only')
    growth.current_target(after,body['target'],attack['binding'],map_id=self.map_id)
    require(equal(body['generation'],after['world']['pets']['0:0']['generation']),'Current attack actor generation')
   else:
    require(kind=='summon' and summon is None and attack is None or kind=='recall' and (summon is not None or self.prepared_active) and recall is None and (attack is None or self.settled),'Unspent current pet operation only')
    wanted_body=dict(epoch=after['epoch'],active_slot=0,expected_source=deepcopy(after['world']['pets']['1:1'if kind=='summon'else'0:0']))
    if kind=='summon':wanted_body.update(pocket_slot=1,expected_target=None)
    if 'request_id'in body:
     require(type(body['request_id'])is str and body['request_id'],'Actual pet request ID');wanted_body['request_id']=body['request_id']
    require(equal(body,wanted_body),'Current full pet prewrite selection differs')
  if self.recall_only:
   vitals=list(self.initial['world']['pets']['0:0']['stats']);recall_bc_count=0
   for row in logical:
    if row['received_ms']<=self.initial['bridge_ms']:continue
    wire=bytes.fromhex(row['data'])
    # Zero battle policy: no new progression, owner BC, owned hit or death,
    # even if a later frame would restore the final numerical values.
    require(wire[0] not in (0xb6,0xb8,0x46),'Recall-only forbids new XP/level/SP')
    require(wire[0]!=0xbc or len(wire)>1 and wire[1]==0,'Recall-only BC is bound to active0 recall only')
    if wire[0] in (0x7b,0x7c):
     hit=attack_event(wire,self.initial['world']['player']['entity_id'])
     require(hit['target'] not in ('0:'+str(self.initial['world']['player']['entity_id']),'3:'+str(self.initial['world']['player']['entity_id'])) or hit['damage']==0,'Recall-only owned damage stop')
    if wire[0]==0x6e:
     require(len(wire)==11,'Recall-only full state frame')
     identity=int.from_bytes(wire[1:3],'little')
     require(identity not in (self.initial['world']['player']['entity_id'],(3<<13)|self.initial['world']['player']['entity_id']) or wire[3]!=1,'Recall-only owned death stop')
    if wire[0] in (0xbc,0xbd,0xb6,0xb8) and len(wire)>1 and wire[1]==0:
     if wire[0]==0xbc:
      require(recall is not None and recall['proof']['receipt']['status']=='confirmed','Recall-only BC needs confirmed current recall')
      require(recall['before']['bridge_ms']<row['received_ms']<=recall['after']['bridge_ms'] and row['epoch']==recall['before']['epoch'],'Recall-only BC outside accepted recall interval')
      frames=recall['proof']['raw'];matches=[i for i,q in enumerate(frames)if equal(q,row)]
      removal=[i for i,q in enumerate(frames)if q['data']=='5300']
      require(len(matches)==len(removal)==1 and matches[0]<removal[0],'Recall-only BC must precede actual active0 removal')
      decoded=parse_pet_control(wire);source=recall['body']['expected_source']
      require(decoded['active_slot']==0 and equal(list(decoded['stats']),vitals) and equal(vitals,source['stats']) and decoded['synergy']==source['synergy'],'Recall-only BC must retain all14 current source stats and synergy')
      recall_bc_count+=1;require(recall_bc_count==1,'Only one exact same-value recall BC')
      continue
     require(wire[0]==0xbd and len(wire)==5 and wire[2] in (10,11),'Recall-only active208 changes require natural BD')
     index=wire[2];value=int.from_bytes(wire[3:],'little')
     require(vitals[index]<=value<=vitals[index+2],'Recall-only active208 vital decrease or overflow')
     vitals[index]=value
  recovery_proof=recovery_history(self.initial,logical,summon,recall) if self.recovery_only else None
  if stage=='complete':require(recall is not None and set(after['world']['pets'])=={f'1:{i}'for i in range(6)},'Actual six-pocket recall required')
  wanted=deepcopy(self.base_writes)
  for item,op in ((summon,0x8d),(attack if attack_sent else None,0x7a),(recall,0x8c)):
   if item is not None:wanted['zone:send:'+str(op)]=wanted.get('zone:send:'+str(op),0)+1
  require(equal(command_writes(after),wanted),'Only one summon/attack/recall, no other command')
  heartbeat_progress(self.previous,after,limit=21)
  # Control packets cannot appear outside the confirmed submitted operation.
  controls=[bytes.fromhex(r['data'])[0]for r in logical if r['received_ms']>self.initial['bridge_ms'] and bytes.fromhex(r['data'])[0]in(0x8f,0x53,0x8e,0x67)]
  require(controls==([0x8f]if summon else [])+([0x53,0x8e,0x67]if recall else []),'No unsolicited or repeated lifecycle controls')
  reference=deepcopy(self.reference)
  if attack is not None:
   reference.update(_battle_binding=attack['binding'],_battle_floor=attack['before']['last_event_id'])
  proof=_wire_events(after,es,logical,self.initial['bridge_ms'])
  health=_health(self.initial,after,logical)
  progression=progress_prefix(self.initial,after,logical)
  if self.recall_only or self.recovery_only:
   owner=after['world']['player']
   require(owner['hp']==owner['max_hp']==self.initial['world']['player']['max_hp'] and owner.get('status')!=1,'Recall-only owner remains full and alive')
  else:require(g.growth_health(reference,after,es)is None,'Historical health stop; no further business')
  pending=None
  try:g.growth_assets(reference,after,es)
  except g.SettlementPending as error:
   require(stage=='attack_observation' and attack is not None,'Pending only in bound attack poll')
   pending=deepcopy(error.batch)
  batch=growth.settlement_batch(after,es,binding=attack['binding']if attack else None,
   floor=attack['before']['last_event_id']if attack else self.initial['last_event_id'],initial_gold=self.initial['world']['player']['gold'],initial_sp=self.initial['world']['skill_points'],map_id=self.map_id)
  target_evidence=target_raw(after,logical,es,attack['binding']) if attack else None
  if stage=='attack_observation' and batch is None:
   requests=[e for e in es if e['id']>attack['before']['last_event_id'] and e['type']=='attack_requested']
   require(len(requests)==1 and requests[0].get('actor')==0 and requests[0].get('target')==attack['body']['target'],'Pending target requires actual unique request')
   pending=dict(kind='pending_target',binding=deepcopy(attack['binding']),request=deepcopy(requests[0]))
  if stage=='settled':
   require(batch is not None and batch['complete'],'Complete same target settlement required')
   growth.threshold_proof(attack['before'],after,rows,map_id=self.map_id)
   positive_pet_experience(attack['before'],after,rows)
   changed=[e for e in es if e['id']>attack['before']['last_event_id']]
   require(any(e['type']=='owner_pets'and e.get('opcode')==0xb6 for e in changed) and any(e['type']=='player_growth'and 'experience'in e for e in changed),'Both owner/pet B6 required')
  motion_before=before if stage in('summon','recall','attack_observation','settled') else self.previous
  motion=self.motion_check(stage,deepcopy(motion_before),deepcopy(after),deepcopy(body),deepcopy(rows),deepcopy(es))
  require(type(motion)is dict and motion.get('full_motion_verified')is True and equal(motion.get('epoch'),after['epoch']) and equal(motion.get('before_ms'),motion_before['bridge_ms']) and equal(motion.get('after_ms'),after['bridge_ms']),'Mandatory bound actual motion proof; bool/placeholder rejected')
  # Publish ledger only after every proof passed; unknown errors never become pending.
  self.summon,self.attack,self.recall=summon,attack,recall
  self.attack_sent=attack_sent;self.accepted.add(digest(after))
  if stage=='settled':self.settled=True
  self.previous=deepcopy(after);self.prefix=deepcopy(raw);self.events=deepcopy(es)
  return dict(epoch=after['epoch'],stage=stage,status=('pending_target'if pending.get('kind')=='pending_target'else'pending_settlement')if pending else'assets_observed',
   full_assets_verified=True,settlement_complete=bool(batch and batch['complete']),pending=pending,
   raw=proof,growth_prefix=progression,health_history=health,target=target_evidence,motion=motion,raw_count=len(raw),logical_count=len(logical),
   persistence_verified=False,server_arrival_verified=False,
   **({'recovery_only':True,'pet_recovery_history':recovery_proof}if self.recovery_only else {}))

 def prewrite(self,kind,state,body,rows,events):
  require(kind in('summon','attack','recall'),'Closed prewrite kind')
  return self.check(kind+'_prewrite',state,state,body,rows,events)

 def settle(self,before,after,body,rows,events):
  return self.check('settled',before,after,body,rows,events)
