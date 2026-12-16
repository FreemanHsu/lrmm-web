"""Private historical combat audit for B48. No attribution from damage alone."""
from collections import Counter

from review_client_saves import check
from review_evasion_attacks import SOURCES, effects, read_events
from gameplay import counter_context


def classify(rows):
    counts = Counter()
    current = world = state = None
    for event in rows:
        kind, epoch = event['type'], event['epoch']
        if epoch != current or kind=='phase' and event['phase']!='online':
            world = state = None
        if kind=='snapshot':
            snapshot = event['state']
            world = snapshot['world'] if snapshot['ready'] and snapshot['phase']=='online' else None
            if world:
                current, entry = epoch, snapshot['entry_generation']
                actor = world['player']['entity_id']
                state = effects(world.get('skill_effects'), epoch, actor)
            continue
        if not world:
            continue
        entities = world['entities']
        if kind=='skill_effects':
            state = effects(event['state'],epoch,actor)
            if state and state.complete and (3,3) in state.active:
                counts['effect_updates'] += 1
        elif kind=='entity':
            entities[event['entity']['key']] = event['entity']
        elif kind=='entity_removed':
            entities.pop(event['key'],None)
        elif kind=='entity_state' and event['key'] in entities:
            entities[event['key']]['status'] = event['status']
        elif kind=='combat' and event['opcode']==123 and event['source']==f'3:{actor}' and event['target'].startswith('4:'):
            counts['private'] += 1
            if event['flags'] & 3 == 1 and event['damage']>0 and event['extra']==0:
                counts['shape'] += 1
            if state and state.complete and (3,3) in state.active:
                counts['during'] += 1
                if counter_context(event, world, epoch, entry, state):
                    counts['bound'] += 1
    return counts


if __name__=='__main__':
    expected = [(19,19,1),(131,105,0),(90,86,0),(0,0,0),(0,0,0)]
    for seat, (folder,first,_), last, (private,shape,updates) in zip(
            'ABCDE',SOURCES,[2016,772,332,246,145],expected,strict=True):
        result = classify(read_events(folder,first,last))
        check(result==Counter(private=private,shape=shape,effect_updates=updates),'attack totals')
        print(seat, first, last, *(f'{key}={result[key]}' for key in
                                   ('private','shape','effect_updates','during','bound')))
