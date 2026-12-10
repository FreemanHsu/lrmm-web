"""Completed owner-to-pet result and optional first reentry position bridge. No authentication, sender, clock or SQL."""
from copy import deepcopy
from types import SimpleNamespace
import json,math
import owner_pet_positive_assets as same
import owner_pet_asset_reentry as p
g=p.base
require,equal=p.require,p.equal
from counter_learning_assets import prefix
from pet_view import PetView
from pet_lifecycle import PetLifecycle
from dye807_assets import command_writes

EXTRA=('tests/browser/completed_owner_pet_assets.py','tests/browser/member_move_assets.py',
 'tests/browser/owner_attack_reentry.py','tests/browser/owner_attack_predecessor.py','tests/browser/owner_attack_timeline.py',
 *same.EXTRA,'tests/browser/owner_pet_asset_reentry.py',
 'tests/browser/test_storage_expansion_recovery.py','gateway/owner_move_plan.py','gateway/protocol.py')


def _history(state,receipt):
 op=state['world'].get('skill_operation')
 # A gateway restart may have no in-memory history. It may never create ACKs.
 require(op is None or equal(op,dict(receipt,prior_session=True)), 'Only exact original prior receipt or absent history')


def _tail(last,rows,end_ms):
 obj=SimpleNamespace(previous=last,initial=last,_prefix=prefix(last,rows))
 return same.OwnerPetPositiveAssets.tail_proof(obj,last,rows,end_ms=end_ms)


def _entry_natural(state,rows):
 rr=prefix(state,rows);i=next(i for i,r in enumerate(rr)if r['data'].startswith('66'))
 life=PetLifecycle(state['epoch']);e=[]
 for row in g.preparation_frames(rr[i+1:],state['epoch'],state['world']['player']['entity_id']):
  b=bytes.fromhex(row['data'])
  if b[0]==0x67:life.apply(b,state['epoch'],(life.snapshot()['last_sequence'] or 0)+1)
  else:e.append(same._pet_update(life,row))
 require(equal(g._rows(life.snapshot()['records']),state['world']['pets']), 'New-entry complete pet replay')
 return e


def _owner_move(previous,previous_rows,value):
 """Actual frozen motion proof plus local completion; only a candidate new66 cell.
 No arrival/save claim, no original state normalization and no repeated move.
 """
 from member_move_assets import move_proof
 require(type(value)is dict and set(value)=={'proof','local_completion','local_projection'},'Exact optional owner movement evidence')
 proof=value['proof'];require(type(proof)is dict and value['local_completion']is True,'Actual motion proof and local completion required')
 require(set(proof)=={'before','after','body','reply','events','raw','transport_confirmed','server_arrival_verified'},'Complete existing movement proof')
 before,after=proof['before'],proof['after']
 require(all(equal(before[k],after[k])and equal(after[k],previous[k])for k in ('epoch','entry_generation','retry')),'Movement and predecessor same frozen context')
 require(g.clock(before)<g.clock(after)<=g.clock(previous),'Completed movement cannot follow predecessor')
 require(equal(proof,move_proof(before,after,proof['body'],proof['reply'],previous_rows,proof['events'])),'Original movement proof must reproduce')
 require(equal(previous['latest'],after['latest'])and equal(previous['world']['owner_motion_eligibility'],after['world']['owner_motion_eligibility']),'No newer motion than original movement proof')
 require(equal(command_writes(previous),command_writes(after)),'No later command write after movement proof')
 for key in ('map',):require(equal(previous['world'][key],after['world'][key]),'Same original map')
 for key in ('name','type','entity_id','cell'):
  require(equal(previous['world']['player'][key],after['world']['player'][key]),'Same owner identity and unchanged cached original cell')
 old_prefix=prefix(after,previous_rows);last_prefix=prefix(previous,previous_rows)
 require(equal(last_prefix[:len(old_prefix)],old_prefix),'Original movement prefix changed')
 require(not any(int(r['data'][:2],16)in(0x75,0x76)for r in last_prefix[len(old_prefix):]),'Later movement cannot reuse old proof')
 local=value['local_projection'];actors=proof['body']['actors']
 require(type(local)is list and len(local)==4,'All four actual local completions')
 for index,(row,actor)in enumerate(zip(local,actors)):
  require(type(row)is dict and set(row)=={'slot','cell','pos','action','route','segment'}and type(row['slot'])is int and row['slot']==actor['slot']==index,'Exact ordered current local actors')
  require(type(row['cell'])is dict and set(row['cell'])=={'x','y'}and all(type(row['cell'][k])is int for k in ('x','y'))and equal(row['cell'],dict(zip(('x','y'),actor['target']))),'Local completed cell must equal original wire target')
  require(type(row['pos'])is dict and set(row['pos'])=={'x','y'}and all(type(v)in(int,float)and math.isfinite(v)for v in row['pos'].values()),'Finite observed local position')
  require(type(row['action'])is int and row['action']==0 and type(row['route'])is list and row['route']==[]and row['segment']is None,'Local animation really idle')
 return dict(target=deepcopy(actors[0]['target']),request_id=proof['reply']['request_id'],
             old_cached_cell=deepcopy(previous['world']['player']['cell']),
             movement_after_ms=after['bridge_ms'],local_completion=True,
             server_arrival_verified=False,persistence_verified=False)


def _owner_party_move(previous,previous_rows,value,*,tail_end_ms):
 """Distinct ordinary72 evidence; no local-arrival or HTTP-reply fabrication."""
 from member_move_assets import motions,integer,finite
 from owner_move_plan import build_owner_move_plan
 from protocol import decode_update
 from collections import Counter
 require(type(value)is dict and set(value)=={'kind','before','after','request','events'}
         and value['kind']=='party72','Exact optional party72 evidence')
 before,after,request,events=(value[k]for k in('before','after','request','events'))
 for state in(before,after):g.scope(state)
 require(all(equal(before[k],after[k])and equal(after[k],previous[k])for k in('epoch','entry_generation','retry')),
         'Party move and predecessor same context')
 require(g.clock(before)<g.clock(after)<=g.clock(previous)<=tail_end_ms
         and g.clock(after)-g.clock(before)<=180000,'Actual bounded last-move endpoints')
 require(type(request)is dict and set(request)=={'path','body','http_status'} and request['path']=='/api/move'
         and type(request['http_status'])is int and request['http_status']==200,'Actual ordinary move HTTP record')
 body=request['body'];require(type(body)is dict and set(body)=={'epoch','actors'}
         and type(body['epoch'])is int and body['epoch']==before['epoch'],'Exact current party body')
 old,new=motions(before),motions(after)
 records={k:dict(generation=v['generation'],projection={'view':deepcopy(v)})for k,v in before['world']['pets'].items()}
 plan=build_owner_move_plan(records,old,body['actors']);actors=plan.public()['actors']
 require(equal(actors,body['actors'])and [a['slot']for a in actors]==[0,1,2,3],'All four current party actors in wire order')
 require(plan.payload[0]==0x72 and len(plan.payload)==9,'Original ordinary party72 shape')
 require(all(a['target']!=old[a['slot']]['target']for a in actors),'Four actually changed targets')
 require(old[0].get('position_valid')is True and old[0].get('position_requires_resync')is False,'No attack-tainted owner move')
 require(before.get('delay_ms')==after.get('delay_ms')==0,'No artificial delay')
 require(type(events)is list and len(events)==5,'Exactly original request and four safe wire events')
 meta={'id','type','epoch','bridge_ms'};last_id=before['last_event_id'];last_time=before['bridge_ms']
 for e in events:
  require(type(e)is dict and e.get('type')in('request','wire_update')and integer(e.get('id'),1)
          and last_id<e['id']<=after['last_event_id']and type(e.get('epoch'))is int and e['epoch']==before['epoch']
          and finite(e.get('bridge_ms'))and last_time<=e['bridge_ms']<=after['bridge_ms'],'Ordered current safe party events')
  last_id=e['id'];last_time=e['bridge_ms']
 sent=events[0];require(set(sent)==meta|{'source','slots','targets'}and sent['type']=='request'
         and sent['source']=='standalone'and equal(sent['slots'],[0,1,2,3])
         and equal(sent['targets'],[a['target']for a in actors]),'Original party request event/source')
 rid=sent['id'];before_prefix=prefix(before,previous_rows);after_prefix=prefix(after,previous_rows)
 require(equal(after_prefix[:len(before_prefix)],before_prefix),'Original party prefix changed')
 interval=after_prefix[len(before_prefix):]
 require(all(r['received_ms']>before['bridge_ms']for r in interval),'Ambiguous last-move snapshot cutoff')
 require(all(r['epoch']==before['epoch']for r in previous_rows if before['bridge_ms']<r['received_ms']<=after['bridge_ms']),
         'Foreign last-move RX')
 raw=[r for r in interval if int(r['data'][:2],16)in(0x75,0x76)]
 require(len(raw)==4,'One original75 and three76 required')
 seen=set()
 for row,event in zip(raw,events[1:]):
  u=decode_update(bytes.fromhex(row['data']));require(u is not None,'Original movement parse')
  slot=u['slot'];require(slot in range(4)and slot not in seen,'Unique current wire slots');seen.add(slot)
  require(row['received_ms']>sent['bridge_ms'],'Wire must strictly follow actual request')
  require(u['target']==actors[slot]['target']and u['cell']==old[slot]['target'],
          'Actual new reported start equals prior reported target, not old cached start')
  require(integer(old[slot].get('generation'))and integer(old[slot].get('motion_revision',0)), 'Current generation/revision')
  if slot==0:u['budget']=before['world']['player']['budget']
  u.update(generation=old[slot]['generation'],motion_revision=old[slot].get('motion_revision',0)+1,
           position_valid=slot==0 or u['cell']==u['target'],position_requires_resync=False,
           received_ms=row['received_ms'],delay_ms=0,request_id=rid,rtt_ms=row['received_ms']-sent['bridge_ms'])
  if slot:u['position_source']='wire_76'
  require(equal(u,new[slot]),'Complete raw party motion projection differs')
  require(event['type']=='wire_update'and set(event)==meta|set(u)and event['id']>rid
          and event['bridge_ms']>=row['received_ms']and equal({k:v for k,v in event.items()if k not in meta},u),
          'Full safe wire event differs from original RX')
 require(seen=={0,1,2,3}and after['pending']is None,'Complete four original updates')
 prior=before['world']['owner_motion_eligibility'];require(integer(prior['generation']),'Prior owner command')
 expected=dict(epoch=before['epoch'],entry_generation=before['entry_generation'],generation=prior['generation']+1,
               kind='move',confirmed=True,target=deepcopy(actors[0]['target']),motion_revision=new[0]['motion_revision'])
 require(equal(after['world']['owner_motion_eligibility'],expected),'Last actual ordinary owner command proof')
 writes=deepcopy(command_writes(before));writes['zone:send:114']=writes.get('zone:send:114',0)+1
 require(equal(command_writes(after),writes),'Exactly one72 in last interval; no other command')
 counts=Counter(int(r['data'][:2],16)for r in interval)
 for key in set(before['packet_counts'])|set(after['packet_counts']):
  if not key.startswith('zone:receive:'):continue
  op=key[13:];require(op.isascii()and op.isdecimal()and str(int(op))==op and 0<=int(op)<=255,'Canonical RX counter')
  a,b=before['packet_counts'].get(key,0),after['packet_counts'].get(key,0)
  require(type(a)is int and type(b)is int and 0<=a<=b<=2**32-1 and b-a==counts.pop(int(op),0),'Last interval complete raw counter')
 require(not counts,'Missing last interval RX counter')
 require(equal(previous['latest'],after['latest'])and equal(previous['world']['owner_motion_eligibility'],expected),
         'No newer motion/owner reservation in final predecessor')
 require(equal(command_writes(previous),command_writes(after)),'No later command after last acknowledged72')
 require(equal(previous['world']['map'],after['world']['map']),'Same previous map')
 require(all(equal(previous['world']['player'][k],after['world']['player'][k])for k in('name','type','entity_id','cell')),
         'Original owner identity/cached cell unchanged')
 # Clock-only cutoff, not a synthesized public state. Includes genuine close tail.
 through_tail=prefix({'epoch':previous['epoch'],'bridge_ms':tail_end_ms},previous_rows)
 require(equal(through_tail[:len(after_prefix)],after_prefix),'Original end/tail prefix changed')
 require(not any(int(r['data'][:2],16)in(0x75,0x76)for r in through_tail[len(after_prefix):]),
         'Later original movement invalidates party candidate')
 return dict(kind='party72',target=deepcopy(actors[0]['target']),request_id=rid,
             old_cached_cell=deepcopy(previous['world']['player']['cell']),actual_reported_start=deepcopy(new[0]['cell']),
             movement_after_ms=after['bridge_ms'],local_completion_verified=False,
             server_arrival_verified=False,persistence_verified=False)


def compare(previous,previous_rows,fresh,rows,*,tail_end_ms,intervals,current_start,current_fresh,receipt,owner_move=None,owner_party_move=None,owner_attack_move=None):
 """Two reviewed actual online envelopes; no old native900 wall deadline."""
 g.scope(previous);g.scope(fresh);p.preparation_lifecycle(previous,previous_rows)
 require(fresh['epoch']>previous['epoch'], 'Actual forward epoch; entry_generation is local to session')
 require(type(intervals)is list and len(intervals)==2,'Exactly previous/current online envelopes')
 budget=p.interval_budget(intervals)
 # Existing non-native partial timing gate applies to a clock window, not pet count.
 p._partial_time(fresh,intervals,budget,current_start,current_fresh)
 require(tail_end_ms<=current_start['monotonic_ms'],'Old tail cannot overlap new entry start')
 require(sum(v is not None for v in (owner_move,owner_party_move,owner_attack_move))<=1,'Choose exactly one optional position evidence family')
 attack=None
 if owner_attack_move is not None:
  from owner_attack_reentry import reviewed_attack_reentry
  attack=reviewed_attack_reentry(previous,previous_rows,owner_attack_move,tail_end_ms=tail_end_ms)
 tail=_tail(previous,previous_rows,tail_end_ms)if attack is None else deepcopy(attack['proof']['tail'])
 proof=p.entry_proof(fresh,rows);entry_events=_entry_natural(fresh,rows)
 selected=prefix(fresh,rows);raw66=next(r for r in selected if r['data'].startswith('66'))
 require(current_start['monotonic_ms']<=raw66['received_ms']<=fresh['bridge_ms'],'Actual new66 belongs to current interval')
 owner66=g.map_entry(bytes.fromhex(raw66['data']),raw66['received_ms'])['player']
 oldowner=deepcopy(tail['owner']);expected=deepcopy(oldowner);expected['entity_id']=owner66['entity_id']
 require(sum(v is not None for v in (owner_move,owner_party_move,owner_attack_move))<=1,'Choose exactly one optional position evidence family')
 position=None if owner_move is None else _owner_move(previous,previous_rows,owner_move)
 if owner_party_move is not None:position=_owner_party_move(previous,previous_rows,owner_party_move,tail_end_ms=tail_end_ms)
 if attack is not None:position=deepcopy(attack['position'])
 if position is not None:expected['cell']=deepcopy(position['target'])
 for key,index in (('hp',10),('mp',11),('max_hp',12),('max_mp',13)):
  if key in expected:
   require(expected[key]==expected['stats'][index], 'Old owner vital mirror differs')
   if key not in owner66:expected.pop(key) # map_entry supplies14stats; host mirrors are derived.
 require(equal(owner66,expected),'New66 owner differs from proven old tail; no guessed MP reset/regeneration')
 require(previous['world']['pets'].keys()==fresh['world']['pets'].keys(),'Eight same addresses')
 evidence=dict(entry=proof,entry_generations=[previous['entry_generation'],fresh['entry_generation']],duration_budget=budget,old_tail=tail,entry_natural=entry_events,
               pet_vitals=[],raw_changes=[],pet_equipment_timers=[],vital_rollback_resolved=False)
 # No inherited pocket3->active0 bridge: actual880 all three budgets already0.
 for key,a in tail['pets'].items():
  b=fresh['world']['pets'][key];ra,rb=g.origin_bytes(a),g.origin_bytes(b)
  initial=PetView.from_packet(b'\x67'+rb).public()['view']
  require(a['storage']==b['storage'] and a['slot']==b['slot'],'Fixed address')
  metadata={'origin','record_hex','raw_hash','generation','projection_revision','provenance','stats_current'}
  if a['storage']==0:
   require(a['resource']==b['resource']==(543,2035,2034)[a['slot']] and a['budget']==b['budget']==0 and type(b['budget'])is int,'Fixed active identity/budget0')
   require(a['origin']['storage']==b['origin']['storage']==0 and ra[:2]==rb[:2],'Actual active origins only')
   p._immutable(a,b,source=True)
   for v in (initial,b):
    require(0<v['stats'][10]<=v['stats'][12] and 0<=v['stats'][11]<=v['stats'][13], 'Living bounded active pet; no death exception')
    require(all(a['stats'][i]==v['stats'][i] for i in range(14)if i not in(10,11)), 'No cross-entry nonvital change')
   ignored=metadata|{'stats','hp','equipment_durations'}
   require(equal({k:v for k,v in a.items()if k not in ignored},{k:v for k,v in b.items()if k not in ignored}), 'Active immutable field changed')
   p._duration(a,b,budget['online_seconds'],evidence['pet_equipment_timers'])
   allowed=set(range(82,86))|set(range(96,100))|set(range(104,108))|set(range(110,114))|set(range(116,120))
   evidence['pet_vitals'].append(dict(key=key,before_tail=deepcopy(a['stats']),new67=deepcopy(initial['stats']),current=deepcopy(b['stats']),
       hp_delta=initial['stats'][10]-a['stats'][10],mp_delta=initial['stats'][11]-a['stats'][11],
       classification='actual_cross_entry_active_vital_difference_not_persistence',persistence_verified=False))
  else:
   require(equal({k:v for k,v in a.items()if k not in metadata},{k:v for k,v in b.items()if k not in metadata}), 'Pocket pet changed')
   allowed=set(range(96,100))
  changes=[i for i in range(120)if ra[i]!=rb[i]]
  expected_raw=ra
  if attack is not None:
   from owner_attack_reentry import experience_origin_expected
   expected_raw,xp_proof=experience_origin_expected(key,a,rb,attack)
   if xp_proof is not None:evidence.setdefault('pet_experience_origin_mapping',[]).append(xp_proof)
  if attack is None:require(set(changes)<=allowed,'Unknown raw120B offset difference')
  else:require(all(expected_raw[i]==rb[i] for i in range(120)if i not in allowed),'Unknown raw120B offset difference')
  evidence['raw_changes'].append(dict(key=key,before=ra.hex(),after=rb.hex(),offsets=changes))
 inv=previous['world']['inventory'];newinv=fresh['world']['inventory']
 known=[(k,v['item'])for k,rs in inv.items()for v in rs.values()if(k,v['item'])in p.EXISTING_TIMERS]
 require(len(known)==9 and set(known)==p.EXISTING_TIMERS,'Nine known timers')
 old68=[r for r in prefix(previous,previous_rows)if r['data'].startswith('68')]
 require(len(old68)==1 and equal(g.inventory_entry(bytes.fromhex(old68[0]['data'])),inv),'Old actual68 anchor')
 evidence['timers']=p.compare_inventory(inv,newinv,fresh_entry=True,budget=budget)
 # Normalize comparison copies ONLY after raw owner/new67/entry and timer proofs.
 x,y=g.full_assets(previous['world']),g.full_assets(fresh['world'])
 x['player']=deepcopy(fresh['world']['player']);y['player']=deepcopy(fresh['world']['player'])
 x['pets']=deepcopy(fresh['world']['pets']);y['pets']=deepcopy(fresh['world']['pets'])
 y['inventory']=deepcopy(inv)
 require(equal(x,y),'Protected map/GP/SP/XP/44/skills/quests/inventory changed')
 _history(fresh,receipt)
 evidence.update(epoch=fresh['epoch'],full_assets_verified=True,persistence_verified=False,effect_observed=False)
 if position is not None:evidence.update(owner_position_reentry_verified=True,owner_position_reentry=position)
 if attack is not None:evidence.update(all_receive_payloads_captured=False,predecessor_combat_history=deepcopy(previous['world']['combat']))
 return evidence


class CompletedOwnerPetAssets:
 def __init__(self,previous,previous_rows,*,tail_end_ms,previous_interval,receipt,owner_move=None,owner_party_move=None,owner_attack_move=None):
  require(receipt['kind']=='owner_pet_positive' and receipt['status']=='result_observed' and receipt['effect_observed']is False,'Completed original result only')
  from test_self_effect_family_live import owner_pet_positive_driver_profile
  self.profile=owner_pet_positive_driver_profile(receipt.get('skill'),receipt.get('level'))
  require(sum(v is not None for v in (owner_move,owner_party_move,owner_attack_move))<=1,'Choose exactly one optional position evidence family')
  self.owner_move=deepcopy(owner_move);self.owner_party_move=deepcopy(owner_party_move);self.owner_attack_move=deepcopy(owner_attack_move)
  self.previous=deepcopy(previous);self.previous_rows=deepcopy(previous_rows)
  self.tail_end_ms=tail_end_ms;self.previous_interval=deepcopy(previous_interval);self.receipt=deepcopy(receipt)
  self.guard=None;self.recovered=False;self.requests=None;self.phase_start=None;self.entry_start=None
 def _http(self,requests,*,cast=False):
  require(cast is False and type(requests)in(list,tuple),'Zero business only')
  want=['/api/login','/api/characters/select']+(['/api/resync']if self.recovered else [])
  require([r['path']for r in requests]==want and all(type(r.get('http_status'))is int and r['http_status']==200 for r in requests),'Only login/select/one completed resync')
  # Exact original two-auth shape, plus fixed previous entry resync body.
  from test_self_effect_family_live import owner_pet_positive_http_budget
  owner_pet_positive_http_budget(requests[:2])
  if self.requests is not None:require(equal(list(requests)[:2],self.requests[:2]),'Authentication prefix changed')
  if self.recovered:require(equal(requests[2]['body'],{'epoch':self.resync_epoch}),'Exact one recovery body')
 def _adopt(self,fresh,rows,start):
  self.guard=same.OwnerPetPositiveAssets(fresh,rows,skill=self.profile['skill'],level=self.profile['level'],completed=True)
  self.guard._requests=self._http # Same-entry replay unchanged; only zero-business HTTP mode.
  self.entry_start=deepcopy(start)
 def bridge(self,fresh,rows,*,current_start,current_fresh):
  require(self.guard is None,'Only one initial fresh')
  intervals=[self.previous_interval,dict(start=current_start['utc'],end=current_fresh['utc'],source='actual_current_fresh')]
  proof=compare(self.previous,self.previous_rows,fresh,rows,tail_end_ms=self.tail_end_ms,intervals=intervals,current_start=current_start,current_fresh=current_fresh,receipt=self.receipt,owner_move=self.owner_move,owner_party_move=self.owner_party_move,owner_attack_move=self.owner_attack_move)
  self.phase_start=deepcopy(current_start);self._adopt(fresh,rows,current_start)
  return proof
 def observe(self,state,rows,requests=()):
  require(self.guard is not None and self.guard.cast is None,'Fresh bridge required; no cast permitted')
  require(0<=state['bridge_ms']-self.phase_start['monotonic_ms']<=180000,'Whole new phase180s')
  _history(state,self.receipt);proof=self.guard.observe(state,rows,requests=requests)
  self.requests=deepcopy(list(requests));return proof
 def recover(self,fresh,rows,*,old_rows,old_end,current_start,current_fresh,requests):
  require(self.guard is not None and self.requests is not None and not self.recovered,'Exactly one explicit completed recovery')
  old=self.guard.previous
  require(0<=current_fresh['monotonic_ms']-self.phase_start['monotonic_ms']<=180000,'Total recovery phase180s')
  require(old['bridge_ms']<=old_end['monotonic_ms']<=current_start['monotonic_ms'],'Actual old tail/new connection clock order')
  intervals=[dict(start=self.entry_start['utc'],end=old_end['utc'],source='actual_before_resync'),dict(start=current_start['utc'],end=current_fresh['utc'],source='actual_recovered_fresh')]
  # Bind previous interval UTC to the same monotonic host clock.
  from datetime import datetime
  wall=(datetime.fromisoformat(old_end['utc'])-datetime.fromisoformat(self.entry_start['utc'])).total_seconds()
  require(abs(wall-(old_end['monotonic_ms']-self.entry_start['monotonic_ms'])/1000)<=1,'Old recovery clock drift')
  proof=compare(old,old_rows,fresh,rows,tail_end_ms=old_end['monotonic_ms'],intervals=intervals,current_start=current_start,current_fresh=current_fresh,receipt=self.receipt)
  # Check HTTP before changing class phase; on failure do not authorize follow-up.
  require(len(requests)==3 and equal(list(requests)[:2],self.requests[:2]) and requests[2]['path']=='/api/resync'
          and equal(requests[2]['body'],{'epoch':old['epoch']}) and type(requests[2]['http_status'])is int and requests[2]['http_status']==200,'One actual completed resync')
  self.recovered=True;self.resync_epoch=old['epoch'];self._adopt(fresh,rows,current_start)
  self.observe(fresh,rows,requests=requests)
  return proof
 def tail_proof(self,state,rows,*,end_ms):
  require(self.guard is not None and end_ms-self.phase_start['monotonic_ms']<=180000,'Total bounded close tail')
  return self.guard.tail_proof(state,rows,end_ms=end_ms)
