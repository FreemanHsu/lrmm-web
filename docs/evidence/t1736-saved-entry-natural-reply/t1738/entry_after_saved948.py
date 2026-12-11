"""Same-entry read-only continuation after separately accepted strict T1738 fresh.
No transport; no synthetic snapshot/raw substitution. Only active0 natural BD.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib,importlib.util,json
ROOT=Path(__file__).resolve().parents[2]
PINS={'var/t1738/saved948_entry.py': '5b1ff08d474343e2fe03fa97ec83642095b8b947a806fa207e9c7ad40cf5d40e', 'var/t1738/pins948.json': '80fdd74fa248cd29ef4faa25f92802771db326bc012379f2c0aa94ce7e6b9ecf'}
for path,want in PINS.items():
 if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=want:raise AssertionError('Frozen strict fresh dependency changed: '+path)
spec=importlib.util.spec_from_file_location('_t1713_frozen_strict_fresh',ROOT/'var/t1738/saved948_entry.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
from dye807_assets import heartbeat_progress
require,equal=base.require,base.equal
EXTRA=('var/t1738/entry_after_saved948.py',*base.EXTRA)
OPAQUE_EVIDENCE=base.OPAQUE_EVIDENCE
REMOTE={0x6a,0x6b,0x6c,0x6d,0x78,0x70,0x71,0x77}

def entry_after_fresh(fresh,fresh_rows,state,rows):
 """Root must first accept compare_fresh; this rechecks its unmodified entry.
 fresh_rows may include later rows, but only the actual frozen prefix is anchor.
 """
 initial=base.entry(fresh,fresh_rows)
 for k in ('epoch','entry_generation','retry'):
  require(type(state.get(k))is int and type(fresh.get(k))is int and state[k]==fresh[k],'Same true current entry identity')
 elapsed=base.c.clock(state['bridge_ms'])-base.c.clock(fresh['bridge_ms'])
 require(0<=elapsed<=180000,'Same-entry bounded180s observation')
 require(type(state.get('last_event_id'))is int and type(fresh.get('last_event_id'))is int and state['last_event_id']>=fresh['last_event_id'],'No event waterline regression')
 for k in ('transport','mode','latest','pending'):
  require(equal(state[k],fresh[k]),'No transport/movement/pending change: '+k)
 oldprefix=base.c.prefix(fresh,fresh_rows);prefix=base.c.prefix(state,rows)
 require(equal(base.c.prefix(fresh,rows),oldprefix) and equal(prefix[:len(oldprefix)],oldprefix),'Original exact ordered prefix cannot change or gain same-clock rows')
 interval=prefix[len(oldprefix):]
 stats=deepcopy(fresh['world']['pets']['0:0']['stats']);updates=[]
 for r in interval:
  b=bytes.fromhex(r['data'])
  if b[0] in REMOTE:continue # Full exact visible/ground parsers below.
  require(b[0]==0xbd,'Only visibility or active0 naturalBD; no BC/B6/B8/motion/business')
  v=base.parse_pet_control(b)
  require(v['active_slot']==0 and v['index']in(10,11),'Only current active0 HP/MP BD')
  i=v['index'];before=stats[i]
  require(before<=v['value']<=stats[i+2],'Natural active HP/MP cannot decrease or overflow')
  stats[i]=v['value'];updates.append(dict(raw=deepcopy(r),index=i,before=before,after=stats[i]))
 # fresh=False skips only T1738's explicit saved-entry initial fields and initial-view=current
 # equalities plus count/seed checks; all replacements are explicit below.
 current=base.entry_proof(state,rows,fresh=False)
 require(equal(current['initial_owner'],initial['initial_owner']) and equal(current['initial_pets'],initial['initial_pets']) and equal(current['raw67'],initial['raw67']) and equal(current['raw68'],initial['raw68']),'All original complete entry packets unchanged')
 require(equal(state['world']['clock'],fresh['world']['clock']),'Original66 clock unchanged')
 count=Counter(int(r['data'][:2],16)for r in base.c.logical_rows(prefix))
 actual={}
 for k,v in state['packet_counts'].items():
  require(type(k)is str and type(v)is int and 0<=v<=2**32-1,'True bounded packet counters')
  if k.startswith('zone:receive:'):
   op=k[len('zone:receive:'):];require(op.isascii() and op.isdecimal() and str(int(op))==op and 0<=int(op)<=255,'Canonical RX counter')
   actual[int(op)]=v
 require({k:actual.get(k,0)-count.get(k,0)for k in set(actual)|set(count)if actual.get(k,0)!=count.get(k,0)}=={0x65:1,0xce:1},'Every current RX body counted exactly with original entry metadata')
 require(equal(base.command_writes(state),base.command_writes(fresh)),'Zero new commands')
 heartbeat_progress(fresh,state,limit=7,reset=False)
 w,z=fresh['world'],state['world']
 require(equal(z['player'],w['player']) and equal(z['owner_motion_eligibility'],w['owner_motion_eligibility']),'Owner full14stats/identity/command state unchanged')
 for k in ('pet_operation','combat','pickup_pending','inventory_operation'):
  require(equal(z[k],w[k]),'No new current business: '+k)
 for k in ('shop_session','storage_session'):
  require(equal(state[k],fresh[k]),'No shop/storage change')
 for key,p in w['pets'].items():
  q=z['pets'][key]
  if key!='0:0':require(equal(p,q),'Other pet complete raw/view/generation unchanged');continue
  require(type(q['generation'])is int and q['generation']==p['generation'] and equal(q['origin'],p['origin']) and base.origin_bytes(q)==base.origin_bytes(p),'Current active identity and full120B origin unchanged')
  want=base.view(p);want['stats']=stats;want['hp']=stats[10]
  require(equal(base.view(q),want),'Only fully replayed active vital fields may change')
 # entry_proof already independently replays canonical PetLifecycle metadata,
 # revision and current view; this assets copy is not a fabricated snapshot.
 expected=base.full_assets(w);expected['pets']['0:0']['stats']=deepcopy(stats)
 require(equal(expected,base.full_assets(z)),'All protected inventory/timers/skills/SP/GP/XP/44/quests remain exact')
 return dict(epoch=state['epoch'],full_entry=True,full_assets_verified=True,same_entry=True,
  fresh_bridge_ms=fresh['bridge_ms'],bridge_ms=state['bridge_ms'],fresh_entry_proof=initial,entry_proof=current,
  natural_pet_updates=updates,initial_active_stats=deepcopy(w['pets']['0:0']['stats']),current_active_stats=deepcopy(stats),
  original_inputs_modified=False,persistence_verified=False,global_vital_rollback_resolved=False,authorization_granted=False)
