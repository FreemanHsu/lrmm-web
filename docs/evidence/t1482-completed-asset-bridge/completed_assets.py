"""T1482 pure completed-result bridge. No authentication, sender, clock or SQL."""
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import importlib.util,hashlib,json,math
ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
same=load('t1482_same','var/t1475/owner_pet_positive_assets.py')
p=load('t1482_cross_parts','var/t1417/partial_assets_budget_bridge.py')
g=p.base
require,equal=p.require,p.equal
from counter_learning_assets import prefix
from pet_view import PetView
from pet_lifecycle import PetLifecycle
from dye807_assets import command_writes

EXTRA=('var/t1482/completed_assets.py','var/t1475/owner_pet_positive_assets.py',
 'var/t1417/partial_assets_budget_bridge.py','var/t1413/asset_guard.py',
 'tests/browser/test_storage_expansion_recovery.py','tests/browser/test_self_effect_family_live.py')
PINS={
 'var/t1477-cast01/report.json':'c7648ed99e3377ba94d476f6efbf7261f9bdea5fbdd01afdc039822226f495df',
 'var/t1477-cast01/packets.ndjson':'298c35dca1d235c28d496a2fd87e568cb5a225b36da33fd5b36ed40673027235',
 'var/t1477-cast01/root-audit.json':'6a38a5217c27d04e8e8fb5ddff59cde1f8a0ac9f091a0cf88d772684619f488f',
}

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


def compare(previous,previous_rows,fresh,rows,*,tail_end_ms,intervals,current_start,current_fresh,receipt):
 """Two reviewed actual online envelopes; no old native900 wall deadline."""
 g.scope(previous);g.scope(fresh);p.preparation_lifecycle(previous,previous_rows)
 require(fresh['epoch']>previous['epoch'], 'Actual forward epoch; entry_generation is local to session')
 require(type(intervals)is list and len(intervals)==2,'Exactly previous/current online envelopes')
 budget=p.interval_budget(intervals)
 # Existing non-native partial timing gate applies to a clock window, not pet count.
 p._partial_time(fresh,intervals,budget,current_start,current_fresh)
 require(tail_end_ms<=current_start['monotonic_ms'],'Old tail cannot overlap new entry start')
 tail=_tail(previous,previous_rows,tail_end_ms)
 proof=p.entry_proof(fresh,rows);entry_events=_entry_natural(fresh,rows)
 selected=prefix(fresh,rows);raw66=next(r for r in selected if r['data'].startswith('66'))
 require(current_start['monotonic_ms']<=raw66['received_ms']<=fresh['bridge_ms'],'Actual new66 belongs to current interval')
 owner66=g.map_entry(bytes.fromhex(raw66['data']),raw66['received_ms'])['player']
 oldowner=deepcopy(tail['owner']);expected=deepcopy(oldowner);expected['entity_id']=owner66['entity_id']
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
  require(set(changes)<=allowed,'Unknown raw120B offset difference')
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
 return evidence


class CompletedOwnerPetAssets:
 def __init__(self,previous,previous_rows,*,tail_end_ms,previous_interval,receipt):
  require(receipt['kind']=='owner_pet_positive' and receipt['status']=='result_observed' and receipt['effect_observed']is False,'Completed original result only')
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
  self.guard=same.OwnerPetPositiveAssets(fresh,rows)
  self.guard._requests=self._http # Same-entry replay unchanged; only zero-business HTTP mode.
  self.entry_start=deepcopy(start)
 def bridge(self,fresh,rows,*,current_start,current_fresh):
  require(self.guard is None,'Only one initial fresh')
  intervals=[self.previous_interval,dict(start=current_start['utc'],end=current_fresh['utc'],source='actual_current_fresh')]
  proof=compare(self.previous,self.previous_rows,fresh,rows,tail_end_ms=self.tail_end_ms,intervals=intervals,current_start=current_start,current_fresh=current_fresh,receipt=self.receipt)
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


def load_completed_reference():
 """Fixed root-accepted880 artifacts; read only, never import an execution wrapper."""
 values={}
 for path,digest in PINS.items():
  data=(ROOT/path).read_bytes();require(hashlib.sha256(data).hexdigest()==digest,'Fixed original changed');values[path]=data
 report=json.loads(values['var/t1477-cast01/report.json']);audit=json.loads(values['var/t1477-cast01/root-audit.json'])
 rows=[json.loads(v)for v in values['var/t1477-cast01/packets.ndjson'].splitlines()]
 lease_path=ROOT/'var/t1477-lease01.json';data=lease_path.read_bytes()
 require(hashlib.sha256(data).hexdigest()==LEASE_SHA,'Fixed released lease changed');lease=json.loads(data)
 require(audit['status']=='root_owner2_pet_first_cast_verified' and lease['status']=='released' and lease['normal_close_verified']is True
         and lease['offline_epoch']==881 and lease['audit_sha256']==PINS['var/t1477-cast01/root-audit.json'],'Accepted completed original and release')
 for key,path in (('report_sha256','var/t1477-cast01/report.json'),('raw_sha256','var/t1477-cast01/packets.ndjson')):
  require(audit[key]==lease[key]==PINS[path],'Original binding')
 states=[x['state']for x in report['steps']if x['state'].get('epoch')==880 and x['state'].get('ready')is True]
 fresh=next(x['state']for x in report['steps']if x['step']=='fresh_complete')
 guard=same.OwnerPetPositiveAssets(fresh,rows);cast=report['owner_pet_positive_receipt']
 for state in states:
  if state['bridge_ms']<fresh['bridge_ms']:continue
  if state['bridge_ms']>=cast['after']['bridge_ms']:guard.cast=cast
  guard.observe(state,rows,requests=report['requests'][:3 if guard.cast else 2])
 last=next(x['state']for x in report['steps']if x['step']=='before_normal_close')
 tail=guard.tail_proof(last,rows,end_ms=report['clock_end']['monotonic_ms'])
 require(equal(tail,audit['tail']),'Root actual tail differs')
 return dict(previous=last,previous_rows=rows,tail_end_ms=report['clock_end']['monotonic_ms'],
   previous_interval=dict(start=report['observed_start_utc'],end=report['observed_end_utc'],source='T1477_actual880'),receipt=cast['receipt'])

LEASE_SHA='b80633689d8ef5d7caa6214386024eb5915b52ef1250fa072051052844847c4d'
