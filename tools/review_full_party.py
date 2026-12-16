"""Recheck the private 7h-01 five-seat Chrome run. Never emit names, ids or message text."""
from collections import Counter
from copy import deepcopy
from itertools import groupby
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot


SEATS = 'ABCDE'
SIZES = {
    'A': [0, 3, 4, 0, 4, 3, 2, 0],
    'B': [0, 4, 0, 4, 3, 0],
    'C': [0, 2, 3, 4, 3, 2, 0],
    'D': [0, 2, 3, 4, 0],
    'E': [0],
}
# Include sender in recipients. Probes count matching SSE updates, not delivered messages.
MESSAGES = [('full', 'D', 'ABCD'), ('rejoin', 'B', 'ABCD'), ('after', 'A', 'ABC')]
POSITIONS = dict(A=[104,106], B=[108,106], C=[104,106], D=[104,106], E=[100,106])


def load(seat, tag):
    return snapshot(f'7h-01/{seat}-{tag}')


def verify_messages(rows):
    writes = [r for r in rows if r['kind'] == 'request' and r['path'] == 'api/chat/channel']
    check(len(writes) == len(MESSAGES), 'chat count')
    check([r['seat'] for r in rows if r['kind'] == 'composition' and r['commit']] ==
          [sender for _, sender, _ in MESSAGES], 'composition order')
    check(sum(r['kind'] == 'probe' for r in rows) == len(SEATS)*len(MESSAGES), 'probe count')
    for i, (tag, sender, audience) in enumerate(MESSAGES):
        check(writes[i]['seat'] == sender, 'sender')
        probes = [r for r in rows if r['kind'] == 'probe' and r['tag'] == tag]
        check(sorted(r['seat'] for r in probes) == list(SEATS), 'missing or duplicate observer')
        for probe in probes:
            check(probe['mono'] > writes[i]['mono'] and probe['events'] > 0, 'empty observation')
            if i+1 < len(writes):
                check(probe['mono'] < writes[i+1]['mono'], 'overlapping messages')
            expected = probe['seat'] in audience
            check(probe['snapshot'] is expected and probe['visible'] is expected, 'snapshot or page')
            check(0 <= probe['stream_matches'] <= probe['events'] and
                  (probe['stream_matches'] > 0) == expected, 'stream')
            if expected and probe['seat'] != sender:
                check(probe['stream_matches'] == 1, 'peer stream count')


def verify_timeline(seat, events):
    check(not any(r['kind'] in ('pageerror','requestfailed') for r in events), 'browser error')
    sizes = [r['party_size'] for r in events if r['kind'] == 'social'
             and r['event'] in ('party_state', 'snapshot')]
    check([k for k, _ in groupby(sizes)] == SIZES[seat], 'roster transitions')
    move, party, chat = 'api/move', 'api/party', 'api/chat/channel'
    sessions = {'A': [[move]*4 + [party], [chat, party]],
                'B': [[move]*2 + [party], [chat, move, party]],
                'C': [[party]*4], 'D': [[party, chat, party]], 'E': [[move]*9]}[seat]
    expected = []
    for actions in sessions + [[]]:
        expected.extend(['api/login', 'api/characters/select', *actions, 'api/logout'])
    check([r['path'] for r in events if r['kind'] == 'request'] == expected, 'request sequence')
    responses = [(r['path'], r['status']) for r in events if r['kind'] == 'response']
    check(Counter(responses) == Counter((path, 200) for path in expected), 'HTTP responses')
    tags = ['start', 'rejoin', 'relog'] if seat in 'AB' else ['start', 'relog']
    epochs = [load(seat, tag)['epoch'] for tag in tags]
    check(epochs == sorted(set(epochs)), 'independent entry')
    ready = [(r['epoch'], r['ready_edge']) for r in events if 'ready_edge' in r]
    check([k for k, _ in groupby(ready)] == [(e, state) for e in epochs for state in (True, False)],
          'login boundaries')
    required = ['start', 'full', 'reduced', 'ended', 'logout', 'relog', 'out']
    if seat in 'AB':
        required[1:1] = ['added']
        required[3:3] = ['incoming', 'pause', 'rejoin']
    elif seat in 'CD':
        required[2:2] = ['incoming'] if seat == 'C' else ['incoming','former']
    check([r['tag'] for r in events if r['kind'] == 'audit'] == required, 'audit sequence')
    for row in events:
        if row['kind'] != 'audit':
            continue
        saved = load(seat, row['tag'])
        check(row['epoch'] == saved['epoch'] and row['phase'] == saved['phase'] and
              not row['pending'] and saved['pending'] is None, 'checkpoint')
        check(row['connections'] == (1 if saved['phase'] == 'online' else 0), 'connection count')
    out = load(seat, 'out')
    check(out['phase'] == 'offline' and out['epoch'] > epochs[-1] and out['pending'] is None
          and out['world']['player'] is None, 'final logout')
    check([r['epoch'] for r in events if r['kind'] == 'released'] == [out['epoch']], 'release')


def verify_saves(seat, names):
    baseline = snapshot(('8t-01' if seat == 'E' else 'joint-audit-03') + f'/{seat}-relog')
    start, end = load(seat, 'start'), load(seat, 'relog')
    compare(seat, baseline, start)
    check(baseline['epoch'] < start['epoch'], 'baseline')
    initial = persistent(start)
    initial['player'].pop('cell')
    for tag in ['full', 'reduced', 'ended', 'relog'] + (['rejoin'] if seat in 'AB' else []):
        state = load(seat, tag)
        world = state['world']
        current = persistent(state)
        current['player'].pop('cell')
        check(current == initial, 'map, role, guild, pets, inventory, quests or skills')
        check(world['synthesis_techniques_complete'] is True and start['world']['synthesis_techniques_complete'] is True
              and world['synthesis_techniques'] == start['world']['synthesis_techniques'], 'techniques')
        check(not world['pickup_pending'] and state['social']['trade'] == 'idle', 'busy checkpoint')
        if tag in ('full', 'reduced', 'ended'):
            visible = [e['name'] for e in world['entities'].values() if e['kind'] == 3]
            check(len(visible) == 4 and set(visible) == names - {world['player']['name']}, 'visibility')
    full = load(seat, 'full')['social']
    check(full['party_size'] == (0 if seat == 'E' else 4) and not full['party_messages'], 'full roster')
    ended = load(seat, 'ended')
    check(not ended['social']['party_size'] and not ended['social']['party_invite'] and
          ended['social']['party_op'] == (None if seat == 'E' else 'observed'), 'disband')
    check(ended['social']['party_messages'] == dict(A=2,B=2,C=3,D=2,E=0)[seat], 'history')
    check(end['world']['player']['cell'] == ended['latest'][0]['target'] == POSITIONS[seat], 'relogin position')
    check(not end['social']['party_messages'], 'relogin chat')
    # The independent entry updates the actor handle and persists movement.
    expected = deepcopy(start)
    expected['world']['player']['cell'] = POSITIONS[seat]
    compare(seat, expected, end)


def audit():
    with (ROOT/'multi-7h-01'/'timeline.ndjson').open(encoding='utf8') as file:
        rows = [json.loads(line) for line in file]
    check({r['seat'] for r in rows} == set(SEATS), 'seat set')
    verify_messages(rows)
    names = {load(s, 'start')['world']['player']['name'] for s in SEATS}
    check(len(names) == len(SEATS), 'distinct names')
    for seat in SEATS:
        verify_timeline(seat, [r for r in rows if r['seat'] == seat])
        verify_saves(seat, names)
    print('Five seats, four members, three sends, fifteen probes, twelve entries and five releases OK')


if __name__ == '__main__':
    try:
        audit()
    except Mismatch as exc:
        sys.exit(f'7h-01 mismatch: {exc}')
    except (OSError, ValueError, TypeError, IndexError, KeyError):
        sys.exit('Missing or malformed 7h-01 evidence')
