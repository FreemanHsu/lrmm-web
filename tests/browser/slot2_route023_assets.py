"""T1666 pure003->006->023 six-pocket route. No auth/adoption or sender.
B1 private payload is never consumed: only exact cumulative counters plus the
production safe handoff/transition projections prove the reviewed zone change.
"""
from copy import deepcopy
from collections import Counter
import base64
import slot2_exit_assets as old
from single7_assets import _protect
from test_map113_live import GATES014
from gameplay import ground_entry
c=old.c
require,equal=c.require,c.equal
GATES={k:GATES014[k]for k in('003','006')}
MAPS=('003','006','023')
ALLOWED=c.ENTRY|c.VISIBILITY|{0x78,0xbd,0x75}
EXTRA=('tests/browser/slot2_route023_assets.py','tests/browser/slot2_exit_assets.py',
       'tests/browser/counter_learning_assets.py','tests/browser/single7_assets.py',
       'tests/browser/test_map113_live.py','tests/browser/owner_pet_positive_assets.py',
       'tests/browser/dye807_assets.py')

def box(cell,b):return old.cell(cell)and b[0]<=cell[0]<=b[1]and b[2]<=cell[1]<=b[3]

def intent(before,body,geometry,*,final_gate=False,allow_terminal_interior=False):
 require(type(allow_terminal_interior)is bool,'Explicit terminal-interior boolean')
 map_id=before['world']['map'];require(map_id in GATES or map_id=='023'and allow_terminal_interior and final_gate is False,'No terminal023 exit or implicit interior movement')
 c.current(before,map_id=map_id)
 attr,bounds=(GATES[map_id][0],GATES[map_id][1])if map_id in GATES else(None,None)
 require(type(final_gate)is bool and type(body)is dict and set(body)=={'epoch','actors'} and type(body['epoch'])is int and body['epoch']==before['epoch'],'Exact current move body')
 require(type(body['actors'])is list and len(body['actors'])==1,'One owner only')
 actor=body['actors'][0];m=before['latest'][0]
 require(type(actor)is dict and set(actor)=={'slot','generation','target'} and type(actor['slot'])is int and actor['slot']==0 and type(actor['generation'])is int and actor['generation']>=0 and equal(actor['generation'],m['generation'])and old.cell(actor['target']),'Current owner identity/target')
 meta=before['world']['map_collision']
 require(meta['status']=='active' and meta['width']==meta['height']==256 and meta['map']==map_id and equal(meta['epoch'],before['epoch'])and equal(meta['entry_generation'],before['entry_generation']),'Current original collision identity')
 raw=base64.b64decode(meta['metadata_b64'],validate=True);require(len(raw)==131072,'Full256 metadata')
 attribute=lambda p:int.from_bytes(raw[2*(p[0]*256+p[1]):2*(p[0]*256+p[1])+2],'little')
 require((box(actor['target'],bounds)and attribute(actor['target'])==attr)if final_gate else attribute(actor['target'])<100,'Exact final gate or ordinary metadata only')
 require(type(geometry)is dict and set(geometry)=={'local_start','local_path','reported_path'} and old.cell(geometry['local_start']),'Exact observed native paths')
 for name,start,limit in(('local_path',geometry['local_start'],17),('reported_path',m['cell'],49)):
  path=geometry[name]
  require(type(path)is list and 1<=len(path)<=limit and all(old.cell(v)for v in path)and equal(path[0],start)and equal(path[-1],actor['target']),'Native endpoints/length')
  for i,v in enumerate(path):
   value=attribute(v);require(value<100 or final_gate and value==attr and box(v,bounds),'No foreign gate on either native path')
   if i:require(max(abs(v[j]-path[i-1][j])for j in(0,1))==1,'Native path adjacency')
 return deepcopy(actor)

def _entry(s,rows,moves=(),base=None):
 map_id=s['world']['map'];require(map_id in MAPS,'Only003/006/023')
 require(set(s['world']['pets'])=={f'1:{i}'for i in range(6)}and len(s['world']['inventory']['pocket'])==18,'Exact six pockets and18 inventory entries')
 require(any(r['item']==8326 for r in s['world']['inventory']['pocket'].values()),'Original8326 retained')
 selected=c.logical_rows(c.prefix(s,rows))
 require(all(bytes.fromhex(r['data'])[0]in ALLOWED for r in selected),'Unknown route business RX')
 for row in selected:
  packet=bytes.fromhex(row['data'])
  if packet[0]==0x70:ground_entry(packet)
  elif packet[0]in(0x71,0x77):require(len(packet)==3,'Exact remote ground removal length')
 proof=old.entry(s,rows,map_id=map_id,moves=moves,counter_base=base)
 require(type(s['latest'][0].get('generation'))is int and s['latest'][0]['generation']>=0,'True current owner generation')
 return proof

def _rx(s):
 result={}
 for k,v in s['packet_counts'].items():
  if not k.startswith('zone:receive:'):continue
  text=k[len('zone:receive:'):]
  require(text.isascii()and text.isdecimal()and str(int(text))==text and 0<=int(text)<=255 and type(v)is int and 0<=v<=4294967295,'Canonical bounded RX counters')
  result[int(text)]=v
 return result

def _delta(before,after,rows,*,handoff=False,gate=False):
 # All actual rows after the frozen before up to after, both epochs retained.
 part=[r for r in rows if before['bridge_ms']<c.clock(r['received_ms'])<=after['bridge_ms']]
 require(all(r['epoch']in(before['epoch'],after['epoch'])for r in part),'Foreign entry in action window')
 observed=Counter(bytes.fromhex(r['data'])[0]for r in c.logical_rows(part))
 if gate:
  require(observed.get(0xce,0)==0,'This reviewed capture has CE counter only')
  observed.update({0xce:1})
 if handoff:observed.update({0xb1:1,0x65:1})
 a,b=_rx(before),_rx(after)
 if not gate:require(observed.get(0xce,0)==0 and b.get(0xce,0)==a.get(0xce,0),'No same-entry CE exception')
 require(all(b.get(op,0)-a.get(op,0)==observed.get(op,0)for op in set(a)|set(b)|set(observed)),'All changed RX counters require exact raw or fixed gate CE/B1/65 safe metadata')
 return part

def _writes(before,after,*,move=False,gate=False,handoff=False):
 want=old.command_writes(before)
 for op,count in((0x72,int(move)),(0x69,int(gate)),(0x64,int(handoff))):
  if count:want['zone:send:'+str(op)]=want.get('zone:send:'+str(op),0)+count
 require(equal(want,old.command_writes(after)),'Only actual route72/new69/necessary64; no other business')
 old.heartbeat_progress(before,after,limit=61)

def _update(row,actor,before):
 require(len(bytes.fromhex(row['data']))==9,'Exact75 length')
 decoded=c.decode_update(bytes.fromhex(row['data']))
 require(decoded is not None and equal(decoded['target'],actor['target'])and equal(decoded['cell'],before['latest'][0]['target']),'Original75 target and accepted previous target as new start')
 return decoded

class Route023Assets:
 def __init__(self,fresh,rows,*,allow_terminal_interior=False):
  require(type(allow_terminal_interior)is bool,'Explicit terminal-interior boolean');self.allow_terminal_interior=allow_terminal_interior
  self.initial=deepcopy(fresh);self.previous=deepcopy(fresh)
  self.fresh=_entry(fresh,rows);self.counter_base=None;self.moves=[];self.records=[]
  require(equal(old.command_writes(fresh),{'zone:send:100':1,'zone:send:105':1}),'Fresh route has no business commands')
  old.transport(fresh);self._all=deepcopy(self._prefix(fresh,rows));self.arrived=fresh['world']['map']=='023'
 def _prefix(self,s,rows):
  c.prefix(s,rows) # Validate every original row and ordering, not just this epoch.
  return [r for r in rows if r['received_ms']<=s['bridge_ms']]
 def _window(self,s,rows):
  require(0<=c.clock(s['bridge_ms'])-self.initial['bridge_ms']<=1800000 and s['bridge_ms']>=self.previous['bridge_ms'],'Whole route1800s, no entry reset')
  require(c.raw_equal(self._prefix(self.previous,rows),self._all),'All previously accepted entry prefixes immutable')
  require(equal(s['retry'],self.initial['retry']),'No recovery/retry in route')
 def observe(self,s,rows):
  self._window(s,rows);before=self.previous
  require(equal(s['epoch'],before['epoch'])and s['world']['map']==before['world']['map'],'Only accepted current route context')
  proof=_entry(s,rows,self.moves,self.counter_base)
  _delta(before,s,rows);_writes(before,s)
  require(c.raw_equal(old.transport(before),old.transport(s)),'Unrequested transport change')
  _protect(before,s)
  self.previous=deepcopy(s);self._all=deepcopy(self._prefix(s,rows))
  return dict(epoch=s['epoch'],full_assets_verified=True,entry=proof,ownership_adopted=False,persistence_verified=False)
 def accept_move(self,after,body,requests,rows,geometry,final_gate=False):
  self._window(after,rows);before=self.previous
  require((not self.arrived or self.allow_terminal_interior)and len(self.records)<140,'At most140 moves; terminal023 remains opt-in')
  actor=intent(before,body,geometry,final_gate=final_gate,allow_terminal_interior=self.allow_terminal_interior);request=old.recorded(body,requests)
  _entry(before,rows,self.moves,self.counter_base)
  require(after['bridge_ms']>before['bridge_ms'],'Actual action needs later snapshot')
  if not final_gate:
   require(equal(after['epoch'],before['epoch'])and equal(after['entry_generation'],before['entry_generation'])and after['world']['map']==before['world']['map'],'Ordinary move same entry')
   part=_delta(before,after,rows);updates=[r for r in part if r['data'].startswith('75')]
   require(len(updates)==1,'Unique actual75');_update(updates[0],actor,before)
   proof=_entry(after,rows,[*self.moves,actor['target']],self.counter_base)
   require(c.raw_equal(old.transport(before),old.transport(after)),'Ordinary move same transport')
   _writes(before,after,move=True);_protect(before,after)
   result=dict(kind='ordinary_route72',entry=proof,raw75=deepcopy(updates[0]))
   next_moves=[*self.moves,actor['target']];base=self.counter_base
  else:
   attr,bounds,dest,arrival=GATES[before['world']['map']];handoff=before['world']['map']=='003'
   require(type(after['epoch'])is int and after['epoch']==before['epoch']+1 and type(after['entry_generation'])is int and after['entry_generation']>before['entry_generation']and after['world']['map']==dest and box(after['world']['player']['cell'],arrival),'Exact original destination entry and arrival box')
   part=_delta(before,after,rows,handoff=handoff,gate=True)
   oldtail=c.logical_rows([r for r in part if r['epoch']==before['epoch']]);newrows=c.prefix(after,rows)
   require(oldtail and newrows and max(r['received_ms']for r in oldtail)<min(r['received_ms']for r in newrows),'No retired-entry RX after new entry')
   b0=[r for r in oldtail if r['data']=='b0'];updates=[r for r in oldtail if r['data'].startswith('75')]
   require(len(b0)==len(updates)==1 and updates[0]['received_ms']<b0[0]['received_ms'],'Exactly75 thenB0')
   _update(updates[0],actor,before)
   old.remote_visibility(before['epoch'],[*c.prefix(before,rows),*oldtail])
   base=deepcopy(before['packet_counts']);role=deepcopy(before['world']['player'])
   for r in oldtail:
    b=bytes.fromhex(r['data']);require(b[0]in c.VISIBILITY|{0xbd,0x75,0xb0,0x78},'Unknown old gate tail')
    key='zone:receive:'+str(b[0]);base[key]=base.get(key,0)+1
    if b[0]==0xbd:c.natural(role,b)
   proof=_entry(after,rows,base=base)
   t1=deepcopy(old.transport(before));t2=old.transport(after)
   transitions=[t for t in after['transitions']if t['epoch']==after['epoch']]
   require(len(transitions)==1,'One current transition');t=transitions[0]
   require(t['from_map']==before['world']['map']and t['to_map']==dest and equal(t['previous_epoch'],before['epoch'])and equal(t['cell'],after['world']['player']['cell'])and t['started_ms']==b0[0]['received_ms']and min(r['received_ms']for r in newrows)<=c.clock(t['completed_ms'])<=after['bridge_ms'],'Original B0/current transition binding')
   if handoff:
    require(t.get('new_zone_connection')is True and t1['zone_port']==20167 and t2['zone_port']==20168 and len(t2['handoffs'])==len(t1['handoffs'])+1,'Only reviewed003->006 zone handoff')
    h=t2['handoffs'][-1]
    require(h['from_port']==20167 and h['to_port']==20168 and b0[0]['received_ms']<=h['received_ms']<=h['authenticated_ms']<=min(r['received_ms']for r in newrows),'Current bounded safe handoff chronology')
    t1.update(zone_port=20168,zone_connections=t1['zone_connections']+1,handoffs=[*t1['handoffs'],deepcopy(h)])
   else:require(not t.get('new_zone_connection')and t1['zone_port']==20168,'Only reviewed006->023 same-zone')
   require(c.raw_equal(t1,t2),'Exact reviewed transport delta')
   _writes(before,after,move=True,gate=True,handoff=handoff)
   left,right=deepcopy(role),deepcopy(proof['player66'])
   for p in(left,right):
    for key in('entity_id','hp','max_hp','mp'):p.pop(key,None)
   left['cell']=deepcopy(right['cell'])
   require(equal(left,right),'New66 full native owner including HPMP must equal proved old tail')
   # Expected comparison copy ONLY for proved gate map/cell. Never changes input
   # or feeds a fake003 to entry; actual destination raw66 was verified above.
   expected=deepcopy(before);expected['world']['map']=dest;expected['world']['player']['cell']=deepcopy(after['world']['player']['cell'])
   _protect(expected,after,cross=True)
   result=dict(kind='gate_route72',old_tail=deepcopy(oldtail),transition=deepcopy(t),handoff=handoff,entry=proof,rx_counter_baseline=deepcopy(base),b1_payload_verified=False,uncaptured_entry_opcodes=[0xce]+([0xb1,0x65]if handoff else[]),owner_vitals_equal_at_new66=True)
   next_moves=[]
  result.update(epoch=after['epoch'],full_assets_verified=True,ownership_adopted=False,persistence_verified=False,server_arrival_verified=False,body=deepcopy(body),request=request,geometry=deepcopy(geometry))
  self.records.append(deepcopy(result));self.moves=deepcopy(next_moves);self.counter_base=deepcopy(base)
  self.previous=deepcopy(after);self._all=deepcopy(self._prefix(after,rows));self.arrived=after['world']['map']=='023'
  return result
