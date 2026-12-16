"""Read historical private events locally. Only aggregate counts leave this check."""
from collections import Counter
import json
import sys

from review_client_saves import ROOT, Mismatch, check
from review_tree_contacts import LOG_ROOT

sys.path.insert(0, str(ROOT.parent/'gateway'))
from gameplay import incoming_miss
from skill_effects import SelfSkillEffects

SOURCES = [(LOG_ROOT, 1415, 1942), (LOG_ROOT/'expansion/account/runtime', 229, 772),
           (LOG_ROOT/'client-7-10/observer/runtime', 1, 332),
           (LOG_ROOT/'client-7-10/founder/runtime', 1, 214),
           (LOG_ROOT/'client-7-10/outside/runtime', 1, 140)]
TYPES = tuple(b'"type":"' + key.encode() + b'"' for key in
              ('phase', 'snapshot', 'combat', 'entity', 'entity_removed', 'entity_state', 'skill_effects'))


def effects(state, epoch, actor):
    if not state:
        return None
    check(state['kind'] == 3 and state['entity'] == actor and state['epoch'] == epoch, 'effect owner')
    return SelfSkillEffects(epoch, actor, tuple((r['effect'], r['skill']) for r in state['effects']),
                            tuple(state['known_absent']), state['complete'])


def read_events(directory, first, last):
    with (directory/'standalone-events.ndjson').open('rb') as stream:
        for line in stream:
            prefix = line[:72]
            if not any(key in prefix for key in TYPES):
                continue
            e = json.loads(line)
            if first <= e['epoch'] <= last:
                yield e


def classify(rows):
    world = current = active = None
    counts = Counter()
    for event in rows:
        kind, epoch = event['type'], event['epoch']
        if epoch != current or (kind == 'phase' and event['phase'] != 'online'):
            world = active = None
        if kind == 'snapshot':
            state = event['state']
            world = state['world'] if state['ready'] and state['phase'] == 'online' else None
            if world:
                current, entry = epoch, state['entry_generation']
                actor = world['player']['entity_id']
                active = effects(world.get('skill_effects'), epoch, actor)
            continue
        if kind == 'combat' and event['source'].startswith('4:') and event['target'].startswith('3:'):
            counts['visible'] += 1
            if not world:
                counts['outside'] += 1
                continue
            if event['target'] != f'3:{actor}':
                counts['other'] += 1
                continue
            counts['owner'] += 1
            if active and active.complete and (1, 1) in active.active:
                counts['overlap'] += 1
            if event['flags'] == event['damage'] == event['extra'] == 0:
                counts['zeros'] += 1
            result = incoming_miss(event, world, epoch, entry, active)
            if result:
                counts['bound'] += 1
                if result['evasion_observed']:
                    counts['with_effect'] += 1
        if not world:
            continue
        entities = world['entities']
        if kind == 'skill_effects':
            active = effects(event['state'], epoch, actor)
            if active.complete and (1, 1) in active.active:
                counts['effect_updates'] += 1
        elif kind == 'entity':
            entities[event['entity']['key']] = event['entity']
        elif kind == 'entity_removed':
            entities.pop(event['key'], None)
        elif kind == 'entity_state' and event['key'] in entities:
            entities[event['key']]['status'] = event['status']
    return counts


def audit():
    counts = [classify(read_events(*source)) for source in SOURCES]
    check(counts == [
        Counter(visible=79, other=40, owner=39, zeros=31, bound=27, effect_updates=3),
        Counter(visible=254, other=38, owner=216, zeros=134, bound=99),
        Counter(visible=68, other=3, owner=65, zeros=43, bound=37), Counter(), Counter()
    ], 'historical scope or results changed')
    return sum(counts, Counter())


if __name__ == '__main__':
    try:
        print(dict(audit()))
    except (KeyError, IndexError, TypeError, OSError, ValueError, Mismatch):
        sys.exit('Missing or inconsistent local observations')
