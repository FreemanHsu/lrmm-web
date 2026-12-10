"""Finite read-only reentry/recovery after actual874; never permits allocate/cast."""
from copy import deepcopy
import single7_assets as a
from dye807_assets import command_writes,heartbeat_count,heartbeat_progress
require,equal=a.require,a.equal

def exact_role(left,right):
 left,right=deepcopy(left),deepcopy(right);left.pop('entity_id');right.pop('entity_id')
 require(equal(left,right),'Reentry owner66 differs from fully proved prior endpoint')

def idle_entry(state,rows):
 p=a._replay(state,rows)
 require(not p['allocated'] and not p['cast'] and not p['effects'] and equal(a._single(state['world']['skills']),a.AFTER) and state['world']['skill_points']==3,'Only completed7 zero-business entry')
 require(equal(command_writes(state),{'zone:send:100':1,'zone:send:105':1}),'No business write permitted')
 heartbeat_count(state,7);return p

class CompletedSevenAssets:
 def __init__(self,prior,prior_rows,fresh,rows):
  old=a._replay(prior,prior_rows);require(old['allocated'] and old['cast'] and old['ended'] and len(old['owner_end_bc'])==1,'Actual874 completed cast/end/ownerBC required')
  require(not [r for r in prior_rows if r['epoch']==prior['epoch'] and r['received_ms']>prior['bridge_ms']],'Old raw tail requires explicit root review')
  now=idle_entry(fresh,rows);a._protect(prior,fresh,cross=True);exact_role(old['player'],now['initial_player'])
  self.initial=deepcopy(fresh);self.previous=deepcopy(fresh);self.prefixes={fresh['epoch']:deepcopy(a.c.prefix(fresh,rows))};self.recovery_epoch=None;self.requests=[]
  self.mapping=dict(prior_epoch=prior['epoch'],fresh_epoch=fresh['epoch'],full_assets=True,owner_exact=True,zero_business=True)
 def observe(self,state,rows,requests=()):
  require(0<=a.c.clock(state['bridge_ms'])-a.c.clock(self.initial['bridge_ms'])<=180000 and state['bridge_ms']>=self.previous['bridge_ms'],'New bounded180s monotonic observation')
  now=idle_entry(state,rows);cross=state['epoch']!=self.initial['epoch']
  if cross:
   require(type(state['epoch'])is int and state['epoch']>self.initial['epoch'] and self.recovery_epoch in(None,state['epoch']),'Only one new completed recovery')
   if state['epoch']!=self.previous['epoch']:
    cutoff=min(r['received_ms']for r in a.c.prefix(state,rows));tail=deepcopy(self.previous);tail['bridge_ms']=cutoff
    selected=a.c.prefix(tail,rows)
    prior_prefix=self.prefixes[self.previous['epoch']]
    require(a.c.raw_equal(selected[:len(prior_prefix)],prior_prefix),'Previously observed old raw prefix changed')
    logical=a.c.logical_rows(selected);role=deepcopy(self.previous['world']['player'])
    for row in logical:
     if row['received_ms']<=self.previous['bridge_ms']:continue
     b=bytes.fromhex(row['data']);require(b[0]in a.c.VISIBILITY|{0xbd},'Unexpected old read-only entry tail')
     if b[0]==0xbd:a.c.natural(role,b)
    tail['world']['player']=role
    for op in a.PROTECTED:tail['packet_counts']['zone:receive:'+str(op)]=sum(bytes.fromhex(r['data'])[0]==op for r in logical)
    old=idle_entry(tail,rows);exact_role(old['player'],now['initial_player']);a._protect(tail,state,cross=True)
   else:a._protect(self.previous,state)
   self.recovery_epoch=state['epoch']
  else:a._protect(self.previous,state)
  prefix=a.c.prefix(state,rows);old=self.prefixes.get(state['epoch'],[]);require(a.c.raw_equal(prefix[:len(old)],old),'Prior raw prefix changed')
  allowed={'/api/login':1,'/api/characters/select':1,'/api/resync':int(cross)}
  req=list(requests);require(a.c.raw_equal(req[:len(self.requests)],self.requests),'Read-only request history regressed')
  require(all(r['path']in allowed for r in req),'Only login/select/one recovery')
  for request in req:
   if request['path']=='/api/resync':require(equal(request['body'],dict(epoch=self.initial['epoch'])),'Exact original read-only recovery body')
  for path,limit in allowed.items():require(sum(r['path']==path for r in req)<=limit,'Unexpected repeated read-only request')
  heartbeat_progress(self.previous,state,limit=7,reset=state['epoch']!=self.previous['epoch'])
  self.prefixes[state['epoch']]=deepcopy(prefix);self.previous=deepcopy(state);self.requests=deepcopy(req)
  return dict(epoch=state['epoch'],full_assets=True,zero_business=True,recovered=cross,owner=now['player'],selected_save_observed=False)
