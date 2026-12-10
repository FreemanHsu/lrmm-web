"""T1615 pure slot2 owner-only movement and exact057 gate101->003 proof.
No authentication/adoption, transport, plan generation or gameplay calls.
"""
from copy import deepcopy
from pathlib import Path
import base64,math,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import counter_learning_assets as c
from single7_assets import _protect
from owner_pet_positive_assets import _remote_monster_tail
from entry import entity_entry
from dye807_assets import command_writes,heartbeat_progress
from test_quest_collection_live import transition as original_transition
require,equal=c.require,c.equal
COUNT_OPS=(0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x49,0xbe,0x75)

def cell(v):return type(v)is list and len(v)==2 and all(type(x)is int and 0<=x<=255 for x in v)
def gate(v):return cell(v) and 179<=v[0]<=181 and 83<=v[1]<=86

def intent(before,body,geometry,*,final_gate=False):
 c.current(before,map_id='057')
 require(type(final_gate)is bool and type(body)is dict and set(body)=={'epoch','actors'} and type(body['epoch'])is int and body['epoch']==before['epoch'],'Exact current move body')
 require(type(body['actors'])is list and len(body['actors'])==1,'One owner only')
 actor=body['actors'][0];m=before['latest'][0]
 require(set(actor)=={'slot','generation','target'} and type(actor['slot'])is int and actor['slot']==0 and type(actor['generation'])is int and equal(actor['generation'],m['generation']) and cell(actor['target']),'Current owner slot/generation/target')
 require(final_gate==gate(actor['target']),'Only explicitly final gate may target original101 box')
 meta=before['world']['map_collision']
 require(meta['status']=='active' and meta['width']==256 and meta['height']==256 and meta['map']=='057' and equal(meta['epoch'],before['epoch']) and equal(meta['entry_generation'],before['entry_generation']),'Current active collision identity')
 raw=base64.b64decode(meta['metadata_b64'],validate=True);require(len(raw)==131072,'Full256 metadata')
 require(type(geometry)is dict and set(geometry)=={'local_start','local_path','reported_path'} and cell(geometry['local_start']),'Exact observed native paths')
 for name,start,limit in [('local_path',geometry['local_start'],17),('reported_path',m['cell'],49)]:
  p=geometry[name];require(type(p)is list and 1<=len(p)<=limit and all(cell(v)for v in p) and equal(p[0],start) and equal(p[-1],actor['target']),'Native path endpoints/length')
  for i,v in enumerate(p):
   attr=int.from_bytes(raw[2*(v[0]*256+v[1]):2*(v[0]*256+v[1])+2],'little')
   require(attr<100 or final_gate and attr==101 and gate(v),'Interior metadata or exact original101 only')
   if i:require(max(abs(v[j]-p[i-1][j])for j in(0,1))==1,'Native path adjacency')
 return actor

def recorded(body,requests):
 rows=[r for r in requests if r.get('path')=='/api/move' and equal(r.get('body'),body)]
 require(len(rows)==1 and type(rows[0].get('http_status'))is int and rows[0]['http_status']==200,'Unique actual matching move HTTP200 required')
 return deepcopy(rows[0])


def remote_visibility(epoch,selected):
 """Replay current entry visibility; only proved kind4 78 may be separated.
 NPC/other original entry rows remain in the asset validator unchanged. Global
 generation counts every production entity entry, not just monsters.
 """
 require(type(epoch)is int and epoch>0,'Current remote entry epoch')
 entities={};generation=0;seen=False;events=[];motions=[]
 for row in c.logical_rows(selected):
  require(row['epoch']==epoch,'Foreign epoch in remote prefix')
  b=bytes.fromhex(row['data']);op=b[0]
  if op==0x66:
   require(not seen,'Unique complete remote entry anchor');seen=True
  if op not in (0x6a,0x6b,0x6c,0x6d,0x78):continue
  require(seen and len(b)>=3,'Visibility requires its own current66')
  kind=int.from_bytes(b[1:3],'little')>>13
  if kind==4:
   generation,event=_remote_monster_tail(entities,generation,epoch,row)
   events.append(event)
   if op==0x78:motions.append(deepcopy(row))
  elif op==0x78:
   require(False,'Only proved current kind4 78 allowed')
  elif op in(0x6a,0x6b,0x6c):
   parsed=entity_entry(b)
   require(type(parsed['kind'])is int and parsed['kind']in(0,1,2,3,5),'Known original non-monster entity entry')
   generation+=1
   events.append(dict(kind='non_monster_entry_metadata',raw=deepcopy(row),entity=parsed,entry_generation=generation))
  else:
   require(len(b)==3 and kind in(0,1,2,3,5),'Exact non-monster removal metadata')
   events.append(dict(kind='non_monster_removal_metadata',raw=deepcopy(row)))
 require(seen,'Complete current66 remote anchor required')
 return dict(entities=entities,entity_generation=generation,events=events,proved78=motions,
             visibility_only=True,owner_or_pet_projection_changed=False)

def entry(state,rows,*,map_id='057',moves=(),counter_base=None):
 """Only counter comparison copy rebased for same-zone B0 cumulative counters.
 Root gate_proof supplies proved old+tail baseline; raw/map/asset bytes unchanged.
 """
 s=deepcopy(state)
 if counter_base is not None:
  require(map_id in('003','006','023'),'Counter baseline only explicit reviewed gate new entry')
  for op in COUNT_OPS:
   k='zone:receive:'+str(op);actual=s['packet_counts'].get(k,0);old=counter_base.get(k,0)
   require(type(actual)is int and type(old)is int and actual>=old>=0,'Exact cumulative RX baseline')
   s['packet_counts'][k]=actual-old
 selected=c.prefix(state,rows);visibility=remote_visibility(state['epoch'],selected)
 require(('entity_generation' in state['world'] and type(state['world']['entity_generation'])is int and equal(visibility['entity_generation'],state['world']['entity_generation']))
         or ('entity_generation' not in state['world'] and visibility['entity_generation']==0 and state['world']['entities']=={}),
         'Full current remote generation differs; absent only before all entity entries')
 actual={k:v for k,v in state['world']['entities'].items()if v.get('kind')==4}
 require(set(actual)==set(visibility['entities']),'Current monster visibility keys differ')
 for key,entity in visibility['entities'].items():
  require(c.raw_equal({k:actual[key].get(k)for k in entity},entity),'Current monster visibility projection differs')
 expected78=len(visibility['proved78']);base78=(counter_base or{}).get('zone:receive:120',0)
 count78=state['packet_counts'].get('zone:receive:120',0)
 require(type(count78)is int and type(base78)is int and count78-base78==expected78,'Original78 count/base differs')
 # Only matched current-prefix78 rows are omitted from c.entry's comparison
 # input. Original rows/snapshot and all non78 packets remain untouched.
 filtered=[r for r in rows if not(r['epoch']==state['epoch'] and r['received_ms']<=state['bridge_ms'] and r['data'].startswith('78'))]
 proof=c.entry(s,filtered,moves=moves,map_id=map_id)
 proof['filtered_entry_raw_count']=proof['raw_count'];proof['raw_count']=len(selected)
 proof['remote_visibility']=visibility
 return proof

def move_proof(before,after,body,requests,rows,geometry,*,previous_moves=()):
 actor=intent(before,body,geometry);request=recorded(body,requests)
 require(after['epoch']==before['epoch'] and after['entry_generation']==before['entry_generation'] and after['retry']==before['retry'] and 0<c.clock(after['bridge_ms'])-c.clock(before['bridge_ms'])<=600000,'Same bounded movement context')
 require(type(previous_moves)in(tuple,list) and len(previous_moves)<32,'At most32 moves')
 entry(before,rows,moves=previous_moves);proof=entry(after,rows,moves=[*previous_moves,actor['target']])
 interval=[r for r in c.logical_rows(c.prefix(after,rows))if r['received_ms']>before['bridge_ms']]
 updates=[r for r in interval if r['data'].startswith('75')]
 require(len(updates)==1 and equal(c.decode_update(bytes.fromhex(updates[0]['data']))['target'],actor['target']),'Unique actual75 for this body')
 wanted=command_writes(before);wanted['zone:send:114']=wanted.get('zone:send:114',0)+1
 require(equal(command_writes(after),wanted),'Exactly one native72 and no other business')
 heartbeat_progress(before,after,limit=21);_protect(before,after)
 return dict(body=deepcopy(body),request=request,raw75=deepcopy(updates[0]),entry=proof,geometry=deepcopy(geometry),server_arrival_verified=False)

def transport(state):
 t=state['transport'];h=t['handoffs']
 require(type(t['zone_connections'])is int and 1<=t['zone_connections']<=5 and len(h)==t['zone_connections']-1 and t['zone_port']in(20167,20168),'Configured bounded zone chain')
 for i,r in enumerate(h):
  require(set(r)=={'from_port','to_port','received_ms','authenticated_ms'} and {r['from_port'],r['to_port']}=={20167,20168} and all(type(r[k])in(int,float) and math.isfinite(r[k]) and r[k]>0 for k in ('received_ms','authenticated_ms')) and r['received_ms']<=r['authenticated_ms'] and (not i or r['from_port']==h[i-1]['to_port'] and r['received_ms']>=h[i-1]['authenticated_ms']),'Exact ordered transport')
 require(not h or h[-1]['to_port']==t['zone_port'],'Current configured port');return t

def gate_proof(before,after,body,requests,rows,geometry,*,previous_moves=()):
 actor=intent(before,body,geometry,final_gate=True);request=recorded(body,requests)
 oldproof=entry(before,rows,moves=previous_moves)
 original=original_transition(before,after)
 require(after['phase']=='online' and after['connected']is True and after['ready']is True and type(after['entry_generation'])is int and after['entry_generation']>before['entry_generation'],'Complete new entry generation')
 require(equal(transport(before),transport(after)),'Original same configured transport')
 delta=lambda k:after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)
 require(delta('zone:receive:103')==6 and delta('zone:send:105')==1 and delta('zone:send:100')==delta('zone:receive:101')==0,'Six67/69 no new zone handshake')
 wanted=command_writes(before);wanted['zone:send:114']=wanted.get('zone:send:114',0)+1;wanted['zone:send:105']=wanted.get('zone:send:105',0)+1
 require(equal(command_writes(after),wanted),'Only gate72 and new69 writes')
 require(len(previous_moves)<32 and 0<c.clock(after['bridge_ms'])-c.clock(before['bridge_ms'])<=600000,'Bounded gate action')
 allprefix=[r for r in rows if before['bridge_ms']<r['received_ms']<=after['bridge_ms']]
 oldtail=c.logical_rows([r for r in allprefix if r['epoch']==before['epoch']]);newrows=c.prefix(after,rows)
 require(newrows and oldtail and max(r['received_ms']for r in oldtail)<min(r['received_ms']for r in newrows),'Old gate packets strictly precede new entry')
 b0=[r for r in oldtail if r['data']=='b0'];updates=[r for r in oldtail if r['data'].startswith('75')]
 require(len(b0)==len(updates)==1 and updates[0]['received_ms']<b0[0]['received_ms'] and equal(c.decode_update(bytes.fromhex(updates[0]['data']))['target'],actor['target']),'Exactly raw75 target then rawB0')
 old_remote=remote_visibility(before['epoch'],[*c.prefix(before,rows),*oldtail])
 baseline=deepcopy(before['packet_counts']);role=deepcopy(before['world']['player'])
 for r in oldtail:
  b=bytes.fromhex(r['data']);require(b[0]in c.VISIBILITY|{0xbd,0x75,0xb0,0x78},'Unknown old gate tail')
  k='zone:receive:'+str(b[0]);baseline[k]=baseline.get(k,0)+1
  if b[0]==0xbd:c.natural(role,b)
 fresh=entry(after,rows,map_id='003',counter_base=baseline)
 transitions=[r for r in after['transitions']if r['epoch']==after['epoch']]
 require(len(transitions)==1 and transitions[0]['previous_epoch']==before['epoch'] and equal(transitions[0]['cell'],after['world']['player']['cell']),'Full actual transition binding')
 left,right=deepcopy(role),deepcopy(fresh['player66'])
 # map-entry decoder lacks convenience hp/max_hp; compare complete native fields.
 for p in (left,right):
  p.pop('entity_id');p.pop('hp',None);p.pop('max_hp',None);p.pop('mp',None)
 left['cell']=deepcopy(right['cell'])
 require(equal(left,right),'New003 raw66 differs from fully replayed old owner (including HPMP)')
 oldnorm=deepcopy(before);oldnorm['world']['map']='003';oldnorm['world']['player']['cell']=deepcopy(after['world']['player']['cell'])
 _protect(oldnorm,after,cross=True)
 heartbeat_progress(before,after,limit=21)
 return dict(kind='slot2_gate101_complete_entry',original=original,body=deepcopy(body),request=request,
  old_tail=deepcopy(oldtail),old_remote_visibility=old_remote,entry=fresh,rx_counter_baseline=baseline,full_assets=True,
  owner_vitals_equal_at_new66=True,original_snapshots_modified=False,ownership_adopted=False,persistence_verified=False)

class Slot2ExitAssets:
 """Optional stateful pure ledger:600s/32 verified moves/one gate; no auth.
 Caller first obtains T1613 fresh acceptance; observe immediately before write,
 then accept_move only with actual HTTP and raw. Failure does not advance ledger.
 """
 def __init__(self,fresh,rows):
  self.initial=deepcopy(fresh);self.previous=deepcopy(fresh)
  self.fresh=entry(fresh,rows);self.moves=[];self.records=[];self.counter_base=None;self.arrived=False
  require(equal(command_writes(fresh),{'zone:send:100':1,'zone:send:105':1}),'Fresh has no business writes')
  self.prefix=deepcopy(c.prefix(fresh,rows))
 def _window(self,state,rows):
  require(0<=c.clock(state['bridge_ms'])-c.clock(self.initial['bridge_ms'])<=600000 and state['bridge_ms']>=self.previous['bridge_ms'],'Whole route600s no reset')
  old=c.prefix(self.previous,rows)
  require(c.raw_equal(old,self.prefix),'Previously proved raw prefix changed')
 def observe(self,state,rows):
  self._window(state,rows)
  require(state['epoch']==self.previous['epoch'],'Unaccepted gate context')
  proof=entry(state,rows,map_id='003' if self.arrived else '057',moves=() if self.arrived else self.moves,counter_base=self.counter_base)
  _protect(self.previous,state);require(equal(command_writes(state),command_writes(self.previous)),'Unproved command during idle observation')
  heartbeat_progress(self.previous,state,limit=21)
  self.previous=deepcopy(state);self.prefix=deepcopy(c.prefix(state,rows));return proof
 def accept_move(self,after,body,requests,rows,geometry,*,final_gate=False):
  self._window(after,rows);require(not self.arrived and len(self.records)<32,'Only bounded pre-gate route')
  before=self.previous
  proof=(gate_proof if final_gate else move_proof)(before,after,body,requests,rows,geometry,previous_moves=self.moves)
  if final_gate:self.counter_base=deepcopy(proof['rx_counter_baseline']);self.arrived=True
  else:self.moves.append(deepcopy(body['actors'][0]['target']))
  self.records.append(deepcopy(proof));self.previous=deepcopy(after);self.prefix=deepcopy(c.prefix(after,rows));return proof
