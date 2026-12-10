"""T1503 closed-profile same-entry full assets; promoted from frozen T1475; no sender, historical bridge or persistence claim."""
from pathlib import Path
from copy import deepcopy
from functools import partial
from collections import Counter
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
# Reviewed pure asset/reducer library, never a root execution envelope.
import owner_pet_asset_scope as g
from counter_learning_assets import prefix
from dye807_assets import command_writes, heartbeat_count, heartbeat_progress
from test_pet_target_live import full_assets, preparation_lifecycle, origin_bytes, _rows
from npc300_recall_preparation import owner_packets

EXTRA = ('tests/browser/owner_pet_positive_assets.py', 'tests/browser/owner_pet_asset_scope.py',
         'tests/browser/counter_learning_assets.py', 'tests/browser/dye807_assets.py',
         'tests/browser/test_pet_target_live.py', 'tests/browser/npc300_recall_preparation.py',
         'tests/browser/test_self_effect_family_live.py', 'docs/tasks/T1468-owner-pet-positive-contract.md','docs/tasks/T1499-owner-pet-shield-contract.md')
require, equal = g.require, g.equal
REMOTE = {0x6a,0x6b,0x6c,0x6d,0x76,0x77,0x78}


def _pet_update(life, row):
    b = bytes.fromhex(row['data']); old = _rows(life.snapshot()['records'])
    require(len(b)>1 and b[0] in (0xbc,0xbd) and b[1] in (0,1,2), 'Only current active BC/BD')
    key = '0:'+str(b[1]); require(key in old, 'Existing active update only')
    life.apply(b, life.snapshot()['epoch'], life.snapshot()['last_sequence']+1)
    new = _rows(life.snapshot()['records']); a,c = old[key],new[key]
    require(all(a['stats'][i] <= c['stats'][i] <= c['stats'][i+2] if i in (10,11)
                else a['stats'][i] == c['stats'][i] for i in range(14)), 'Pet HP/MP decrease or nonvital change')
    g._immutable(a,c)
    require(a['equipment_durations']==c['equipment_durations'] and a['budget']==c['budget'], 'Pet timer/budget changed')
    require(origin_bytes(a)==origin_bytes(c), 'Same-entry full120B origin changed')
    return dict(raw=deepcopy(row),key=key,before=deepcopy(a['stats']),after=deepcopy(c['stats']),effect_observed=False)


class OwnerPetPositiveAssets:
    def __init__(self, fresh, rows, *, skill=2, level=7, completed=False):
        # Fail closed until the reviewed T1473 function is publicly integrated.
        from test_self_effect_family_live import (owner_pet_positive_proof,
            owner_pet_positive_target, owner_pet_positive_http_budget, owner_pet_positive_driver_profile)
        require(type(completed)is bool, 'Explicit completed-only mode')
        self.completed = completed
        self.profile=owner_pet_positive_driver_profile(skill,level)
        self.cast_proof = partial(owner_pet_positive_proof,skill=skill,level=level)
        self._target = partial(owner_pet_positive_target,skill=skill,level=level,
                               map_id=fresh['world']['map'] if completed else '057')
        self._requests = owner_pet_positive_http_budget
        self.initial = deepcopy(fresh); self.previous = deepcopy(fresh)
        self.cast = None; self._sealed_cast = None; self._request_prefix = None
        self._target(fresh); self.entry = g.entry_proof(fresh,rows)
        self._prefix = deepcopy(prefix(fresh,rows)); self._initial_prefix = deepcopy(self._prefix)
        self._scope(fresh)
        known=[(group,v['item']) for group,rs in fresh['world']['inventory'].items()
               for v in rs.values() if (group,v['item']) in g.EXISTING_TIMERS]
        require(len(known)==9 and set(known)==g.EXISTING_TIMERS, 'Exact nine known inventory timers')
        require(command_writes(fresh)=={'zone:send:100':1,'zone:send:105':1}, 'No business before fresh')

    def _scope(self, state):
        g.scope(state); self._target(state)
        require(all(equal(state[k],self.initial[k]) for k in ('epoch','entry_generation','retry')), 'Same entry/context only')
        require(g.clock(self.initial)<=g.clock(state)<=g.clock(self.initial)+180000, 'Same-entry180s maximum')
        require(equal(state['latest'],self.initial['latest']), 'No owner/pet movement or position generation change')
        require(equal(state['world']['skill_effects'],self.initial['world']['skill_effects']), 'No owner effect exception')
        require(all(p['stats_current'] is True for p in state['world']['pets'].values()), 'Eight current stat projections')
        require([state['world']['pets']['0:'+str(i)]['resource'] for i in range(3)]==[543,2035,2034], 'Fixed existing three active identities')
        for key in ('inventory_operation','inventory_previous','shop_operation','pet_operation'):
            require(equal(state['world'].get(key),self.initial['world'].get(key)), 'Unowned operation/history changed')

    def _replay(self, state, rows, cast):
        selected=prefix(state,rows)
        require(all(r['epoch']==state['epoch'] for r in rows
                    if self.initial['bridge_ms']<r['received_ms']<=state['bridge_ms']), 'Foreign entry RX in current interval')
        require(equal(selected[:len(self._initial_prefix)],self._initial_prefix), 'Full original entry prefix changed')
        interval=selected[len(self._initial_prefix):]
        require(all(r['received_ms']>self.initial['bridge_ms'] for r in interval), 'Ambiguous initial snapshot time boundary')
        life=preparation_lifecycle(self.initial,rows); role=deepcopy(self.initial['world']['player'])
        debits=[] if cast is None else [d for d in cast['raw']['owner_deltas'] if d['debit']]
        alarms=[] if cast is None else [a['raw'] for a in cast['raw']['success99']]
        require(len(debits)==len(alarms)==int(cast is not None), 'One proof debit/alarm only')
        used_debit=used_alarm=0; events=[]
        for row in interval:
            b=bytes.fromhex(row['data']); op=b[0]
            if op in (0xbc,0xbd):
                require(len(b)>1 and b[1]<=3, 'Unknown owner/active update')
                if b[1]<3:events.append(_pet_update(life,row));continue
                if debits and equal(row,debits[0]['raw']):
                    d=debits[0];require(not used_debit and equal(role['stats'],d['before']), 'Debit preimage/duplicate mismatch')
                    require(d['before'][11]-d['after'][11]==self.profile['mp_cost'], 'Exact selected owner MP debit')
                    role['stats']=deepcopy(d['after'])
                    for k,i in (('hp',10),('mp',11),('max_hp',12),('max_mp',13)):
                        if k in role:role[k]=role['stats'][i]
                    events.append(deepcopy(d));used_debit+=1
                else:role=owner_packets(role,[row],events)
            elif op==0x99:
                require(alarms and not used_alarm and equal(row,alarms[0]), 'Unowned or repeated99')
                used_alarm+=1
            else:require(op in REMOTE, 'Unclassified asset/effect/movement/business RX')
        require(used_debit==used_alarm==int(cast is not None), 'Missing complete cast evidence')
        require(not life.snapshot()['retired'] and equal(_rows(life.snapshot()['records']),state['world']['pets'])
                and life.snapshot()['revision']==state['world']['pet_roster_revision'], 'Complete eight-pet reducer mismatch')
        # full_assets deliberately omits some owner fields; replace the entire owner
        # and the entire replayed PetView rows, including origin, budget and generation.
        expected=full_assets(self.initial['world']); actual=full_assets(state['world'])
        expected['player']=role; actual['player']=deepcopy(state['world']['player'])
        expected['pets']=_rows(life.snapshot()['records']); actual['pets']=deepcopy(state['world']['pets'])
        require(equal(expected,actual), 'Full inventory/equipment/timers/owner/skills/SP/44/quests/pets changed')
        require(equal(state['world'].get('pet_operation'),self.initial['world'].get('pet_operation')), 'Unexpected pet operation')
        return selected,events

    def observe(self, state, rows, requests=()):
        require(not self.completed or self.cast is None, 'Completed mode cannot accept a new cast')
        self._scope(state)
        require(g.clock(self.previous)<=g.clock(state), 'Snapshot clock regressed')
        selected=prefix(state,rows)
        require(equal(selected[:len(self._prefix)],self._prefix), 'Observed RX prefix changed')
        require(all(r['received_ms']>self.previous['bridge_ms'] for r in selected[len(self._prefix):]), 'Ambiguous later snapshot time boundary')
        if self._request_prefix is None:
            require(equal(state,self.initial), 'First observation must be actual construction snapshot')
            self._requests(requests)
        else:require(equal(list(requests)[:len(self._request_prefix)],self._request_prefix), 'Recorded HTTP prefix changed')
        cast=self.cast
        if cast is not None:
            require(type(cast)is dict and set(cast)=={'before','after','body','receipt','raw'}, 'Actual complete cast proof only')
            require(all(equal(cast[k][f],self.initial[f]) for k in ('before','after') for f in ('epoch','entry_generation','retry')), 'Foreign cast proof')
            require(g.clock(self.initial)<=g.clock(cast['before'])<=g.clock(cast['after'])<=g.clock(state), 'Cast proof time window')
            require(equal(cast,self.cast_proof(cast['before'],cast['after'],cast['body'],rows)), 'Stored proof must reproduce T1473')
            # Both complete cast endpoint assets are independently rederived from fresh.
            self._scope(cast['before']);self._scope(cast['after'])
            self._replay(cast['before'],rows,None);self._replay(cast['after'],rows,cast)
            require(self._sealed_cast is None or equal(cast,self._sealed_cast), 'Cast proof replaced')
        else:require(self._sealed_cast is None, 'Cast proof removed')
        self._requests(requests,cast=cast is not None)
        if cast is not None:require(equal(requests[2]['body'],cast['body']), 'Actual dispatch body differs')
        selected,events=self._replay(state,rows,cast)
        expected={'zone:send:100':1,'zone:send:105':1}
        if cast is not None:expected['zone:send:152']=1
        require(command_writes(state)==expected, 'Unexpected/missing business send')
        heartbeat_progress(self.initial,state,limit=7);heartbeat_progress(self.previous,state,limit=7)
        # RX counters bind every later raw event; capture duplicates at entry are
        # already retained there and never turned into new network messages.
        counts=Counter(int(r['data'][:2],16) for r in selected[len(self._initial_prefix):])
        before=self.initial['packet_counts'];after=state['packet_counts']
        for key in set(before)|set(after):
            if not key.startswith('zone:receive:'):continue
            op=key[len('zone:receive:'):]
            require(op.isascii() and op.isdecimal() and str(int(op))==op and 0<=int(op)<=255, 'Unknown receive counter')
            a,b=before.get(key,0),after.get(key,0)
            require(type(a)is int and type(b)is int and 0<=a<=b<=4294967295 and b-a==counts[int(op)], 'RX counter/raw mismatch')
        require(all('zone:receive:'+str(op) in after for op in counts), 'Missing receive counter')
        op=state['world'].get('skill_operation')
        require(equal(op,cast['receipt'] if cast else self.initial['world'].get('skill_operation')), 'Operation projection changed')
        self.previous=deepcopy(state);self._prefix=deepcopy(selected);self._request_prefix=deepcopy(list(requests))
        self._sealed_cast=deepcopy(cast)
        return dict(epoch=state['epoch'],full_assets_verified=True,entry=deepcopy(self.entry),
                    events=events,raw_count=len(selected),effect_observed=False,persistence_verified=False)

    def tail_proof(self, state, rows, *, end_ms):
        """Natural BC/BD and idle exact monster6C after last VERIFIED snapshot.
        Returned derived fields are NOT a later public snapshot or full close proof.
        """
        require(equal(state,self.previous), 'Tail must start at last verified snapshot')
        require(type(end_ms)in(int,float) and __import__('math').isfinite(end_ms)
                and state['bridge_ms']<=end_ms<=self.initial['bridge_ms']+180000, 'Bounded actual tail clock')
        selected=prefix(dict(epoch=state['epoch'],bridge_ms=end_ms),rows)
        require(all(r['epoch']==state['epoch'] for r in rows if state['bridge_ms']<r['received_ms']<=end_ms), 'Foreign entry tail')
        require(equal(selected[:len(self._prefix)],self._prefix), 'Tail prefix changed')
        tail=selected[len(self._prefix):];life=preparation_lifecycle(state,rows);role=deepcopy(state['world']['player']);events=[]
        for row in tail:
            b=bytes.fromhex(row['data'])
            require(row['received_ms']>state['bridge_ms'], 'Ambiguous tail time boundary')
            if b and b[0]==0x6c:
                combat=state['world'].get('combat')
                require(state.get('phase')=='online' and state.get('ready')is True
                        and state.get('pending',False)is None and type(combat)is dict
                        and 'target'in combat and combat['target']is None and combat.get('events')==[],
                        'Monster entry tail requires idle completed state')
                require(len(b)==26 and int.from_bytes(b[1:3],'little')>>13==4,
                        'Only exact26B kind4 moving monster tail')
                from entry import entity_entry
                entity=entity_entry(b)
                require(entity['kind']==4, 'Only remote monster observation')
                events.append(dict(kind='remote_monster_entry',raw=deepcopy(row),entity=deepcopy(entity)))
                continue
            require(b and b[0]in(0xbc,0xbd) and len(b)>1 and b[1]<=3, 'Only actual natural tail; other tail requires review')
            if b[1]==3:role=owner_packets(role,[row],events)
            else:events.append(_pet_update(life,row))
        return dict(epoch=state['epoch'],raw=deepcopy(tail),owner=role,pets=_rows(life.snapshot()['records']),events=events,
                    complete_public_snapshot_after_tail=False,full_assets_verified=False,persistence_verified=False)
