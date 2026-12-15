"""Read-only audit of both 7c-03 histories, including the six active pets."""
from copy import deepcopy
from itertools import groupby
import json
import sys

from review_client_saves import ROOT, Mismatch, check, persistent, snapshot
from review_trial_menus import RUNTIME

# Pin the start of each original recording, never scan subsequent player sessions.
SOURCES = {
    'A': (RUNTIME, 2018620116, 2712, (1443, 1444, 1446), 23, 1, 561114, 98717517),
    'B': (RUNTIME/'expansion/account/runtime', 574741071, 2651, (254, 255, 258),
          22, 32, 1191898, 115008597),
}
TAGS = 'far2 far3 far4 near1 near2 near3 assist1 stop switched solo final verify2'.split()
# XP per eligible owner and active pet, GP recipient, balance delta
STEPS = {
    'far3': (400, 'B', 369982), 'far4': (600, 'A', 510059),
    'near2': (600, 'B', 417321), 'near3': (600, 'A', 556428),
    'assist1': (600, 'B', 370952), 'stop': (0, None, 0),
    'switched': (600, 'A', 370952), 'solo': (1300, 'B', 463690),
    'final': (0, None, 0),
}
MOB = '4:213'
ACTIVE = ('0:0', '0:1', '0:2')
SOUND = dict(kind='drop_sound', item_result=1, core_result=1)


def load(seat):
    root, offset, first, *_ = SOURCES[seat]
    states = {tag: snapshot(f'7c-03/{seat}-{tag}') for tag in TAGS}
    events = []
    with (root/'standalone-events.ndjson').open('rb') as stream:
        stream.seek(offset)
        for row in map(json.loads, stream):
            events.append(row)
            if row['id'] >= states['final']['last_event_id']:
                break
    check(events[0]['id'] == first and events[-1]['id'] == states['final']['last_event_id'],
          'history boundaries')
    return states, events


def paired_page(recordings):
    with (ROOT/'multi-7c-03/timeline.ndjson').open(encoding='utf8') as stream:
        timeline = list(map(json.loads, stream))
    audits = [r for r in timeline if r['kind'] == 'audit' and r['tag'] in ('near3','assist1')]
    check([(r['tag'], r['seat']) for r in audits] ==
          [(t, s) for t in ('near3','assist1') for s in 'AB'], 'paired snapshots')
    for r in audits:
        seat, tag = r['seat'], r['tag']
        state = recordings[seat][0][tag]
        check((r['epoch'], r['entry'], r['map'], r['connections'], r['pending']) ==
              (state['epoch'], state['entry_generation'], '023', 1, False), 'page entry')
        other = recordings['B' if seat == 'A' else 'A'][0][tag]['world']['player']
        visible = state['world']['entities']['3:'+str(other['entity_id'])]
        check(visible['name'] == other['name'] and
              visible['entry_generation'] == (17 if seat == 'A' else 36), 'peer identity')
    http = [r for r in timeline if audits[1]['mono'] < r['mono'] < audits[2]['mono']
            and r['kind'] in ('request','response')]
    check([(r['seat'], r['kind'], r['path'], r.get('status')) for r in http] ==
          [(s, kind, 'api/attack', status) for s in 'AB'
           for kind, status in [('request', None), ('response', 200)]], 'paired actions')
    check(0.037 < http[2]['mono'] - http[0]['mono'] < 0.039, 'paired timing')


def shared_target(seat, a, b, rows):
    generation = SOURCES[seat][5]
    actors = ['3:23', '3:22']
    local, remote = (123, 124) if seat == 'A' else (124, 123)
    check([(r['actor'], r['target']) for r in rows if r['type'] == 'attack_requested']
          == [(3, MOB)], 'target selection')
    entities = [a['world']['entities'][MOB]]
    entities.extend(r['entity'] for r in rows
                    if r['type'] == 'entity' and r['entity']['key'] == MOB)
    entities.append(b['world']['entities'][MOB])
    check(all((e['entry_generation'], e['resource'], e['max_hp']) == (generation, 247, 64)
              for e in entities), 'local target instance')
    check([v for v, _ in groupby(e['hp'] for e in entities)] == [64, 20, 0], 'HP path')
    check(not any(r['type'] == 'entity_removed' and r['key'] == MOB for r in rows), 'despawn')
    combat = [r for r in rows if r['type'] == 'combat']
    check([(r['source'], r['target'], r['opcode'], r['damage']) for r in combat] ==
          [(actors[0], MOB, local, 44), (MOB, actors[0], 124, 0),
           (actors[1], MOB, remote, 67)], 'mirrored hits')
    deaths = [r for r in rows if r['type'] == 'entity_state' and r['status'] == 1]
    check(len(deaths) == 1 and deaths[0]['key'] == MOB and deaths[0]['cell'] == [197, 137],
          'one death')
    drops = [r for r in rows if r['type'] == 'drop']
    check([{k: v for k, v in r['drop'].items() if k not in ('received_ms', 'generation')}
           for r in drops] == [dict(id=41, kind=0, cell=[198, 136], item=4375, count=1),
                              dict(id=42, kind=1, cell=[197, 137], resource=247, variant=1)],
          'item and core on ground')
    growth = next(r for r in rows if r['type'] == 'player_growth')
    handoffs = [r['state'] for r in rows if r['type'] == 'quest_handoff']
    check([(h['profile'], h['revision'], len(h['operations'])) for h in handoffs] ==
          ([('npc251-tree-handoff-v1', 0, 0)]*2 if seat == 'B' else []), 'handoff projection')
    check(combat[0]['id'] < deaths[0]['id'] < drops[0]['id'] < drops[1]['id']
          < combat[-1]['id'] < growth['id'], 'death before late hit')


def window(seat, tag, a, b, rows):
    amount, recipient, gp = STEPS[tag]
    xp = 0 if tag == 'solo' and seat == 'A' else amount
    paid = seat == recipient
    check(a['entry_generation'] == b['entry_generation'] and
          all(r['epoch'] == b['epoch'] for r in rows), 'window epoch')
    before, after = a['world'], b['world']
    owner = after['player']
    check(int(owner['experience']) - int(before['player']['experience']) == xp, 'owner XP')
    check(owner['gold'] - before['player']['gold'] == (gp if paid else 0), 'GP delta')
    for slot in ACTIVE:
        check(int(after['pets'][slot]['experience']) -
              int(before['pets'][slot]['experience']) == xp, 'pet XP')
    for opcode, expected in ((0x5f, int(paid)), (0xbe, int(paid)), (0xb6, 4 if xp else 0),
                             (0x42, 0), (0x43, 0)):
        key = f'zone:receive:{opcode}'
        check(b['packet_counts'].get(key, 0) - a['packet_counts'].get(key, 0) == expected,
              'packet delta')
    check([r['gold'] for r in rows if r['type'] == 'gold'] ==
          ([owner['gold']] if paid else []), 'gold notification')
    check([r['feedback'] for r in rows if r['type'] == 'battle_feedback'] ==
          ([SOUND] if paid else []), 'sound recipient')
    check([int(r['experience']) for r in rows if r['type'] == 'player_growth'] ==
          ([int(owner['experience'])] if xp else []), 'owner growth count')
    check([r['opcode'] for r in rows if r['type'] == 'owner_pets'] ==
          ([0xb6]*3 if xp else []), 'pet growth count')
    if tag == 'assist1':
        shared_target(seat, a, b, rows)


def audit(seat, states, events):
    _, _, _, epochs, actor, _, xp, gp = SOURCES[seat]
    check(all(x['id'] < y['id'] for x, y in zip(events, events[1:])), 'event order')
    saved = {tag: persistent(st) for tag, st in states.items()}
    initial = saved['far2']
    for i, tag in enumerate(TAGS):
        state, data = states[tag], saved[tag]
        far, relog = tag.startswith('far'), tag == 'verify2'
        check(state['epoch'] == epochs[0 if far else 2 if relog else 1], 'entry')
        check(data['map'] == '023' and data['player']['name'] == initial['player']['name'],
              'map or character')
        check(state['social']['party_size'] == (0 if tag in ('solo','final','verify2') else 2),
              'party membership')
        if not relog:
            check(state['world']['player']['entity_id'] == actor, 'local actor')
            peer = SOURCES['B' if seat == 'A' else 'A'][4]
            check((f'3:{peer}' in state['world']['entities']) == (not far), 'visibility')
        for key in ('quests', 'inventory', 'skills', 'skill_points'):
            check(data[key] == initial[key], key)
        check(data['pets'].keys() == initial['pets'].keys(), 'pet slots')
        for slot in ACTIVE:
            pet = data['pets'][slot]
            check(all(pet[k] == initial['pets'][slot][k] for k in
                      ('resource', 'level', 'sex', 'variant', 'name', 'slot')), 'active identity')
            # The original record stays at entry XP until a fresh snapshot.
            source = saved['verify2' if relog else 'far2' if far else 'near1']['pets'][slot]
            raw = bytes.fromhex(pet['record_hex'])
            check(len(raw) == 120 and int.from_bytes(raw[37:45], 'little') ==
                  int(source['experience']), 'entry record XP')
        if tag in STEPS:
            prev = states[TAGS[i-1]]
            selected = [r for r in events if prev['last_event_id'] < r['id'] <= state['last_event_id']]
            window(seat, tag, prev, state, selected)
    for before, after in [('far4', 'near1'), ('final', 'verify2')]:
        a, b = saved[before], saved[after]
        for key in ('experience', 'gold'):
            check(a['player'][key] == b['player'][key], 'entry balance')
        for slot in ACTIVE:
            check(a['pets'][slot]['experience'] == b['pets'][slot]['experience'], 'entry pet')
    a, b = deepcopy((saved['final'], saved['verify2']))
    check((int(b['player']['experience']), b['player']['gold']) == (xp, gp), 'final balance')
    check(states['final']['latest'][0]['target'] == b['player']['cell'], 'saved position')
    for player in (a['player'], b['player']):
        player.pop('cell')
        check(player.pop('status', 0) == 0, 'player status')
    check(a['player'] == b['player'], 'saved player')
    for slot, pet in a['pets'].items():
        other = b['pets'][slot]
        for key in ('origin', 'projection_revision', 'provenance', 'raw_hash'):
            pet.pop(key, None)
            other.pop(key, None)
        original, current = (bytes.fromhex(v.pop('record_hex')) for v in (pet, other))
        if slot in ACTIVE:
            original = original[:37] + int(pet['experience']).to_bytes(8, 'little') + original[45:]
        check(pet == other and original == current, 'saved pet')


def negatives(states, events):
    def corrupt(event):
        return next(row for row in events if row['id'] == event)
    mutations = (
        (corrupt(3887), 'damage', 20), (corrupt(3887), 'opcode', 124),
        (corrupt(3879)['entity'], 'entry_generation', 33),
        (corrupt(3882)['drop'], 'count', 2), (corrupt(3885)['feedback'], 'item_result', 0),
        (states['assist1']['packet_counts'], 'zone:receive:66', 12345),
        (states['assist1']['world']['player'], 'gold', 0),
        (states['solo']['social'], 'party_size', 2),
        (states['verify2']['world']['pets']['0:2'], 'record_hex', '00'*120),
        (states['verify2'], 'epoch', 255),
    )
    for obj, key, value in mutations:
        present, old = key in obj, obj.get(key)
        obj[key] = value
        try:
            audit('B', states, events)
        except Mismatch:
            pass
        else:
            raise Mismatch('negative accepted')
        finally:
            if present:
                obj[key] = old
            else:
                del obj[key]
    for event, reason in ((3883, 'gold notification'), (3888, 'owner growth count'),
                          (3880, 'one death'), (3885, 'sound recipient')):
        duplicate = dict(corrupt(event), id=event + 1)
        altered = [duplicate if r['id'] == duplicate['id'] else r for r in events]
        try:
            audit('B', states, altered)
        except Mismatch as error:
            check(str(error) == reason, 'wrong negative control')
        else:
            raise Mismatch('duplicate accepted')
    return len(mutations) + 4


if __name__ == '__main__':
    try:
        recordings = {seat: load(seat) for seat in 'AB'}
        paired_page(recordings)
        for seat, (states, events) in recordings.items():
            audit(seat, states, events)
        count = negatives(*recordings['B'])
        print(f'7c-03: 7 rewards, 2 controls, mirrored death and six pet saves. {count} negatives rejected.')
    except (OSError, KeyError, TypeError, ValueError, IndexError, Mismatch) as error:
        sys.exit(str(error) if isinstance(error, Mismatch) else 'Local evidence unavailable or malformed.')
