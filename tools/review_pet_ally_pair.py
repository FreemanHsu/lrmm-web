"""Offline 8AE review. Read two private checkpoints and the original event archive."""
from collections import Counter
from copy import deepcopy
import json

from review_pet_shield_pair import (ROOT, RUNTIME, check, compare, digest, matching,
    matches_transfer_record, one, persistent, snapshot, verify_counts, verify_failure,
    verify_transfers)


def evidence():
    folder = ROOT/'multi-8ae-01'
    with (folder/'timeline.ndjson').open() as stream:
        rows = list(map(json.loads, stream))
    states = {(r['seat'],r['tag']):snapshot(f"8ae-01/{r['seat']}-{r['tag']}")
              for r in matching(rows,'audit')}
    vault = {tag:json.loads((folder/f'A-vault-{tag}.json').read_text())
             for tag in ('before','interim','restored','relog')}
    events = []
    with (RUNTIME/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(2890000000)  # Before 1890 in this local archive.
        stream.readline()
        for line in stream:
            if b'"epoch":189' not in line[:153]:
                continue
            e = json.loads(line)
            if e['epoch'] in (1890,1892,1894) and e['type'] in (
                    'storage_pet_operation','pet_operation','pet_positive_operation','skill_result'):
                events.append(e)
    return rows, states, vault, events


def verify_session(rows, states, seat, epochs, moves, *, version='8fb800bc', previous='7t-01',
                   location=(73,78), reads=(9,11), result='failed'):
    rr = [r for r in rows if r['seat']==seat]
    start = one(rr,'start')
    for file in ('remote-presence','pet-positive-presentation','gameplay-ui','pet-positive-ui','world-player'):
        check(start['web'][file+'.js']==digest(version,'web/'+file+'.js'),'source version')
    check(start['epoch']==epochs[0]-1 and one(rr,'released')['epoch']==epochs[-1]+1,'gateway')
    check([(r['epoch'],r['ready_edge']) for r in rr if 'ready_edge' in r]==
          [(n,b) for n in epochs for b in (True,False)],'login boundaries')
    expected = Counter({'api/login':3,'api/characters/select':3,'api/logout':3,'api/move':moves})
    if seat=='A':
        expected.update({'api/storage/open':reads[0],'api/storage/close':reads[0],'api/storage/pet_detail':reads[1],
                         'api/storage/pet':6,'api/pets/summon':2,'api/pets/recall':2,
                         'api/skill/pet-positive':1})
    check(Counter(r['path'] for r in matching(rr,'request'))==expected,'requests')
    check(Counter((r['path'],r['status']) for r in matching(rr,'response'))==
          Counter({(k,200):n for k,n in expected.items()}),'responses')
    check(not any(r['kind'] in ('denied','pageerror','requestfailed') for r in rr),'page')
    for r in matching(rr,'audit'):
        online = r['epoch'] in epochs
        st = states[seat,r['tag']]
        check(not r['pending'] and r['connections']==int(online) and r['epoch']==st['epoch']
              and r['phase']==st['phase']==('online' if online else 'offline'),'audit')
    before = deepcopy(states[seat,'initial'])
    compare(seat,snapshot(f'{previous}/{seat}-final'),before)
    before['world']['player']['cell'] = list(location)
    for tag in (('final','saved') if seat=='A' else ('final',)):
        current = states[seat,tag]
        compare(seat,before,current)
        check(current['epoch']==epochs[-1],'independent relog')
        if seat=='A':
            check(current['operations']['pet_positive_operation']==result,'retained result')


def verify_swap(states, vault, events, *, epochs=(1890,1892), location=(73,78), reentry='reentered'):
    # Same six warehouse transfers and four deployment moves as 8AB, in one run.
    checkpoints = {('01','A',tag):states['A',tag] for tag in ('initial','take','recall')}
    checkpoints['02','A','end'] = states['A','recovered']
    checkpoints['02','A','remove'] = states['A','remove']
    verify_transfers(events,vault,checkpoints,epochs=epochs)
    for slot,stored in (('1:2','3'),('1:6','4')):
        record = states['A','initial']['world']['pets'][slot]
        detail = vault['interim']['pet_details'][stored]
        check(matches_transfer_record(record['record_hex'],detail['record_hex'],readdress=True)
              and detail['stats']==record['stats'],'interim spare')
    ready,loaded = [states['A',t] for t in ('ready',reentry)]
    check(sorted(m['slot'] for m in ready['latest'] if not m['position_valid'])==[1,2,3],
          'before static sync')
    check(len(loaded['latest'])==4 and all(m['position_valid'] and m['target']==m['cell']==list(location)
          for m in loaded['latest']),'after static sync')
    old,new = [s['world']['pets'] for s in (ready,loaded)]
    check(set(old)==set(new)==set(states['A','initial']['world']['pets'])-{'1:2'},'deployment')
    for slot,pet in old.items():
        other = new[slot]
        check(pet['stats']==other['stats'],'pet stats')
        if slot=='0:1':
            check(all(pet[field]==other[field]==vault['before']['pet_details']['2'][field]
                      for field in ('resource','level','sex','variant','equipment_slots')),'caster')
        elif slot=='1:6':
            check(matches_transfer_record(pet['record_hex'],other['record_hex']),'companion')
        else:
            check(pet['record_hex']==other['record_hex'],'untouched record')


def verify_view(a, d, pair, *, location=(73,78), self_cast=False):
    hero,watcher = [s['world']['player'] for s in (a,d)]
    check(a['world']['map']==d['world']['map']=='057' and
          hero['cell']==watcher['cell']==list(location),'scene')
    for state,peer in ((a,watcher),(d,hero)):
        remote = state['world']['entities']['3:'+str(peer['entity_id'])]
        check(remote['name']==peer['name'] and remote['type']==peer['type'] and
              remote['cell']==peer['cell'] and not remote.get('target'),'mutual visibility')
    owner = d['world']['entities']['3:'+str(hero['entity_id'])]
    check(hero['type']==0 and pair['hero']==owner['entry_generation'],'owner generation')
    recipient = (1,278,35) if self_cast else (0,269,30)
    for slot,resource,level,key,observer in (
            (1,278,35,'caster','remote_source'), (*recipient,'target','remote_target')):
        local = a['world']['pets']['0:'+str(slot)]
        pet = d['world']['entities'][f"{slot}:{hero['entity_id']}"]
        check(local['resource']==pet['resource']==resource and local['level']==pet['level']==level
              and local['generation']==pair[key] and pet['entry_generation']==pair[observer]
              and pet['owner_entry_generation']==pair['hero'] and pet['status']==local['variant']==0
              and local['hp']>0 and local['stats_current'] and pet['cell']==hero['cell'],'pet binding')


def verify_cast(rows, states, events):
    a,b = [states['A',tag] for tag in ('before','recovered')]
    d,e = [states['D',tag] for tag in ('before','after')]
    pair = one(rows,'pair')
    verify_view(a,d,pair)
    verify_view(b,e,pair)
    check((a['epoch'],b['epoch'],d['epoch'],e['epoch'])==(1892,1892,163,163)
          and (a['last_event_id'],b['last_event_id'])==(457,464)
          and d['last_event_id']==e['last_event_id']==302,'cast window')
    check(persistent(a)==persistent(b) and persistent(d)==persistent(e)
          and a['world']['pets']['0:1']['stats'][10:14]==[634,66,634,66],'unchanged')
    check([r['operation'] for r in matching(rows,'intent')]==[
        'stash2','stash6','take','recall','summon','cast','remove','restore','put','back2','back6'],
        'single cast')
    target = dict(kind=0,id=a['world']['player']['entity_id'],entry_generation=a['entry_generation'],
                  generation=pair['target'],resource=269,level=30)
    verify_failure([r for r in events if r['epoch']!=1894],a,b,target)
    ops = [r for r in events if r['type']=='pet_positive_operation']
    check(len(ops)==4 and all(r['operation']['kind']=='pet_positive_other' for r in ops)
          and ops[-1]['epoch']==1894 and ops[-1]['operation']==dict(ops[-2]['operation'],prior_session=True)
          and len([r for r in events if r['type']=='skill_result'])==1,'replayed result')
    intent = one(rows,'intent',operation='cast')
    outcome = one(rows,'outcome')
    check(outcome['status']=='failed' and outcome['result'] and not outcome['effect']
          and not outcome['mp'],'UI receipt')
    canceled = one(rows,'audit',tag='canceled')
    verify_counts(states['A','reentered'],states['A','canceled'],cast=False)
    for seat,pre,post in (('A',a,b),('D',d,e)):
        rr = [r for r in rows if r['seat']==seat]
        samples = matching(rr,'cast_samples')
        check([s['tag'] for s in samples]==['prior','late','after'] and all(not s['rows'] for s in samples)
              and canceled['mono'] < samples[0]['mono'] < pair['mono'] < intent['mono']
              < outcome['mono'] < samples[1]['mono'] < samples[2]['mono']
              < one(rr,'audit',tag='recovered' if seat=='A' else 'after')['mono'],'sampling')
        verify_counts(pre,post,cast=seat=='A')


def verify(rows,states,vault,events):
    verify_session(rows,states,'A',(1890,1892,1894),9)
    verify_session(rows,states,'D',(161,163,165),8)
    verify_swap(states,vault,events)
    verify_cast(rows,states,events)


if __name__=='__main__':
    verify(*evidence())
    print('8ae: one failed other-pet cast, no broadcast, ten confirmed transfers and restored saves OK')
