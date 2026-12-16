"""Replay 8a-03's single stun from local checkpoints and structured events only."""
import json
import re
import sys

from review_client_saves import ROOT, Mismatch, check, snapshot
from review_remote_appearances import digest
from review_tree_contacts import LOG_ROOT

sys.path.insert(0, str(ROOT.parent/'gateway'))
from gameplay import remote_skill_observation

# Each side has its own event sequence and entity generations.
WINDOWS = {'A':('sphinx',1495,48,7585,7895), 'B':('align2',295,33,7015,7351)}
KINDS = rb'entity|entity_removed|owner_pets|pet_target_operation|skill_broadcast|skill_result|skill_effects_other|attack_requested|combat|entity_state|player_growth|gold'
HEADER = re.compile(rb'^\{"id":([0-9]+),"type":"(' + KINDS + rb')",')


def read_window(seat):
    tag, epoch, entry, low, high = WINDOWS[seat]
    states = [snapshot('8a-03/'+seat+'-'+label) for label in (tag,'afterstun')]
    check([s['last_event_id'] for s in states]==[low, high] and all(
        (s['epoch'],s['entry_generation'],s['world']['map'],s['phase'])==(epoch,entry,'050','online')
        for s in states), 'checkpoint binding')
    folder = LOG_ROOT if seat=='A' else LOG_ROOT/'expansion/account/runtime'
    rows = []
    with (folder/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            header = HEADER.match(line)
            if not header or not low<int(header[1])<=high or b'"epoch":%d,'%epoch not in line:
                continue
            row = json.loads(line)
            if row['epoch']==epoch:
                rows.append(row)
    ids = [e['id'] for e in rows]
    check(ids==sorted(set(ids)), 'duplicate or reordered events')
    return states, rows


def records(events, kind):
    return [e for e in events if e['type']==kind]


def single(events, kind):
    matches = records(events,kind)
    check(len(matches)==1, 'event count')
    return matches[0]


def counts(states, expected):
    first, last = [s['packet_counts'] for s in states]
    fields = ('send:152','receive:153','receive:154','receive:69')
    check(tuple(last.get('zone:'+k,0)-first.get('zone:'+k,0) for k in fields)==expected,
          'cast, alarm, broadcast or effect count')


def monster(events, key, stop, generation):
    updates = [e['entity'] for e in records(events,'entity')
               if e['id']<stop and e['entity']['key']==key]
    check(updates and not any(e['key']==key and e['id']<stop for e in records(events,'entity_removed'))
          and all(e['entry_generation']==generation and e['resource']==73 and e['kind']==4 for e in updates),
          'target continuity')
    latest = updates[-1]
    check('4:'+str(latest['id'])==key, 'target identifier')
    check(latest['status']==0 and latest['hp']==389 and latest['cell']==latest['target']==[78,225],
          'target at cast')
    return latest


def observer(old, events, cast, actor):
    check((cast['entry_generation'],cast['source_kind'],cast['source_id'],cast['target_kind'],
           cast['skill'],cast['level'],cast['raw_result'])==(48,1,actor,4,15,3,1), 'broadcast')
    check(not any(k in cast for k in ('source','target','source_entry_generation','target_entry_generation')),
          'unexpected attribution')
    owner, source, target = '3:'+str(actor), '1:'+str(actor), '4:'+str(cast['target_id'])
    entities = {target:monster(events,target,cast['id'],8)}
    for key, gen, new_gen, removed, added in [(owner,10,26,7635,7644),(source,12,28,7637,7646)]:
        check(old['entities'][key]['entry_generation']==gen, 'prior appearance')
        changes = [r for r in events if r['id']<cast['id'] and
                   (r['type']=='entity_removed' and r['key']==key or
                    r['type']=='entity' and r['entity']['key']==key)]
        check([(r['type'],r['id']) for r in changes]==[('entity_removed',removed),('entity',added)],
              'replacement sequence')
        entities[key] = changes[1]['entity']
        check(entities[key]['entry_generation']==new_gen and entities[key]['cell']==[77,224],
              'replacement position')
    pet = entities[source]
    check((pet['resource'],pet['level'],pet['owner_entry_generation'])==(327,42,26), 'caster binding')
    # The earlier appearances suffice to rule out a first sighting. Do not
    # assert that this checkpoint captured the earliest sighting of each key.
    prior = {k:old['entities'][k]['entry_generation'] for k in entities}
    world = {'player':old['player'], 'entities':entities}
    check(all(entities[k]['id']==actor for k in (owner,source)) and prior[target]==8, 'actor or target')
    check(not remote_skill_observation(world, prior, cast), 'reused caster must not animate')
    # Counterfactual control, never merged into the historical observation.
    fresh = {k:e['entry_generation'] for k,e in entities.items()}
    check(remote_skill_observation(world, fresh, cast)==dict(
        source=source,source_entry_generation=28,target=target,target_entry_generation=8),
        'first appearance control')


def local(events, cast):
    steps = records(events,'pet_target_operation')
    check([r['id'] for r in steps]==[7076,7078,7081,7085], 'local operations')
    ops = [r['operation'] for r in steps]
    check(ops[0]['request_id'] and len({o['request_id'] for o in ops})==1 and all(
        o['kind']=='pet_target' and o['epoch']==295 and o['skill']==15 and o['level']==3 and o['expected']==dict(mp=73,cost=16)
        and o['caster']==dict(slot=1,generation=2,resource=327,level=42)
        and o['target']==dict(kind=4,id=cast['target_id'],generation=3,resource=73)
        for o in ops), 'caster or target mismatch')
    check([(o['status'],o['mp_observed'],o['result_observed'],o['raw_result']) for o in ops]==[
        ('pending',False,False,None),('pending',False,False,None),('pending',True,False,None),
        ('confirmed',True,True,1)], 'local receipt sequence')
    op = ops[-1]
    check(all(o['started_ms']==op['started_ms'] and o['cooldown_until']-o['started_ms']==5000
              for o in ops[1:]), 'local cooldown')
    updates = [r for r in records(events,'owner_pets') if 7072<=r['id']<=7081]
    check([r['id'] for r in updates]==[7072,7080], 'MP timing')
    stats = [r['pets']['0:1'] for r in updates]
    check([(p['generation'],p['resource'],p['stats'][11],p['stats'][13]) for p in stats]==
          [(2,327,73,73),(2,327,57,73)], 'MP debit')
    alarm = single(events,'skill_result')
    check(alarm['id']==7087 and (alarm['caster_kind'],alarm['target_kind'],alarm['target_id'],alarm['skill'],alarm['raw_result'])==
          (1,4,cast['target_id'],15,1), 'alarm identity')
    monster(events,'4:'+str(cast['target_id']),alarm['id'],3)
    return op['started_ms'], alarm


def finish(seen, sent, cast, start, alarm):
    offsets = [cast['bridge_ms']-start,alarm['bridge_ms']-start]
    check(all(0<=ms<100 for ms in offsets), 'observation window')
    for rows in (seen,sent):
        end = single(rows,'skill_effects_other')
        check(end['event']==dict(kind=4,entity=cast['target_id'],action=1,effects=[dict(skill=15,effect=4)]),
              'effect end')
        elapsed = end['bridge_ms']-start
        check(3000<=elapsed<3200, 'end window')
        offsets.append(elapsed)
    attacks = records(sent,'attack_requested')
    key = '4:'+str(cast['target_id'])
    check(attacks and attacks[0]['id']==7249 and attacks[0]['target']==key
          and attacks[0]['target_entry_generation']==3 and attacks[0]['bridge_ms']>start+max(offsets)
          and not any(e['key']==key and e['id']<7249 for e in records(sent,'entity_removed')),
          'attack after expiry')
    return [round(ms,2) for ms in offsets+[attacks[0]['bridge_ms']-start]]


def outcome(states, events, cast, *, caster):
    """Compare the same target through the late hit, never derive HP from damage."""
    key = '4:'+str(cast['target_id'])
    generation, opcode, xp, gold = (3,123,40500,2659202) if caster else (8,124,2000,0)
    updates = [r for r in records(events,'entity') if r['entity']['key']==key]
    check(not any(e['key']==key for e in records(events,'entity_removed')), 'removed target')
    health, effects = [], []
    for row in updates:
        mob = row['entity']
        check((mob['kind'],mob['resource'],mob['id'],mob['entry_generation'])==
              (4,73,cast['target_id'],generation), 'reused target')
        state = (mob['hp'],mob['status'])
        if not health or state!=health[-1]:
            health.append(state)
        status = mob.get('pet_skill_observations')
        if status is not None:
            check(caster and status['complete'] is False and status['epoch']==295 and
                  status['target']==dict(key=key,resource=73,entry_generation=generation),
                  'partial observation')
            current = (status['active_skills'],status['ended_skills'])
            if not effects or effects[-1][1]!=current:
                effects.append((row['id'],current))
    check(health==[(hp,0) for hp in (389,333,243,197,179,87)]+[(0,1)], 'target HP sequence')
    check(effects==([(7084,([15],[])),(7223,([],[15])),(7283,([],[]))] if caster else []),
          'stun sequence')
    attacks = records(events,'attack_requested')
    check([r['actor'] for r in attacks]==([3,0,1,2] if caster else []) and all(
        r['target']==key and r['target_entry_generation']==generation for r in attacks), 'actor group')
    hits = [r for r in records(events,'combat') if r['target']==key]
    check([(r['source'],r['damage']) for r in hits]==[
        (f"{slot}:{cast['source_id']}",amount) for slot,amount in
        [(3,56),(0,90),(1,46),(2,18),(0,92),(1,52)]], 'combat records')
    check(all(r['opcode']==opcode and r['target_entry_generation']==generation and
              r.get('received_after_death',False) is (i==5) for i,r in enumerate(hits)), 'late hit')
    death = single(events,'entity_state')
    check(death['key']==key and death['status']==1 and
          single(events,'skill_effects_other')['id']<hits[0]['id']<hits[-2]['id']<death['id']<hits[-1]['id'],
          'death order')
    first,last = [s['world']['player'] for s in states]
    growth = records(events,'player_growth')
    credit = [r for r in growth if 'experience' in r]
    check(len(credit)==1 and all(r['actor_kind']==3 and death['id']<r['id']<hits[-1]['id'] for r in growth)
          and int(credit[0]['experience'])==int(last['experience'])
          and int(last['experience'])-int(first['experience'])==xp, 'experience receipt')
    check([r['level'] for r in growth if 'level' in r]==([36] if caster else [])
          and (first['level'],last['level'])==((35,36) if caster else (31,31)), 'level')
    payments = records(events,'gold')
    check(len(payments)==int(caster) and int(last['gold'])-int(first['gold'])==gold and all(
        death['id']<r['id']<hits[-1]['id'] and r['gold']==int(last['gold']) for r in payments), 'gold receipt')


def review():
    with (ROOT/'multi-8a-03/timeline.ndjson').open() as stream:
        timeline = [json.loads(line) for line in stream]
    starts = [r for r in timeline if r['kind']=='start']
    check(sorted(r['seat'] for r in starts)==['A','B'], 'two clients')
    for module in ('standalone.py','gameplay.py','pet_target_skill.py'):
        expected = digest('924b51fd','gateway/'+module)
        check(all(r['gateway'][module]==expected for r in starts), 'gateway module')
    check([(r['seat'],r['kind'],r.get('status')) for r in timeline
           if r.get('path')=='api/skill/pet-target' and r['kind'] in ('request','response')]==[
               ('B','request',None),('B','response',200)], 'HTTP request count')
    a, seen = read_window('A')
    b, sent = read_window('B')
    counts(a,(0,0,1,1))
    counts(b,(1,1,0,1))
    cast = single(seen,'skill_broadcast')
    observer(a[0]['world'],seen,cast,b[0]['world']['player']['entity_id'])
    start, alarm = local(sent,cast)
    offsets = finish(seen,sent,cast,start,alarm)
    outcome(a,seen,cast,caster=False)
    outcome(b,sent,cast,caster=True)
    return offsets


if __name__=='__main__':
    try:
        print('8a-03: one cast, 16 MP, one unbound broadcast. Relative ms:', review())
    except (KeyError,TypeError,ValueError,IndexError,Mismatch,OSError):
        raise SystemExit('8a-03: incomplete or changed evidence') from None
