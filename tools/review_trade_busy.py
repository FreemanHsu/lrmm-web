"""Replay 7R from the private three-seat timelines. Never output game identities."""
from copy import deepcopy
import json
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest

SEATS = 'ADE'
MEET = [117, 99]
MOVES = dict(A=5, D=4, E=3)
INTENTS = [('A', 'invite', 'D'), ('D', 'accept', 'A'),
           ('E', 'invite', 'A'), ('A', 'cancel', 'D')]
FLOW = dict(A=['requesting', 'outgoing', 'open', 'cancelling', 'cancel_sent'],
            D=['incoming', 'accepting', 'open', 'cancelled'],
            E=['requesting', 'rejected'])
TRAFFIC = dict(A={'send:168': 1, 'receive:170': 2, 'send:175': 1},
               D={'send:169': 1, 'receive:170': 3},
               E={'send:168': 1, 'receive:170': 1})
SOURCES = ('web/social-ui.js', 'web/daily-route.js', 'web/frontier.js',
           'web/world-player.js', 'gateway/player_trade.py', 'gateway/player_trade_session.py')


def verify_flow(rows):
    intents = matching(rows, 'intent')
    check([(r['seat'], r['action'], r['to']) for r in intents] == INTENTS, 'trade order')
    left, right = intents[2]['mono'], intents[3]['mono']
    for seat in SEATS:
        events = [r for r in rows if r['seat'] == seat]
        views = matching(events, 'exchange')
        expected = (['outside', 'tried'] if seat == 'E' else ['invited', 'opened', 'retained'])
        check([v['tag'] for v in views] == ['initial', *expected, 'cancelled', 'final'], 'views')
        check(all(v['empty'] and v['journals'] and v['seen'] == sorted(set(SEATS)-{seat})
                  for v in views), 'offer, journal or visibility')
        start, final = (one(events, 'exchange', tag=tag) for tag in ('initial', 'final'))
        check(start['epoch'] < final['epoch'] and start['entry'] < final['entry'], 'fresh login')
        for v in (start, final):
            check(v['status'] == 'idle' and not v['locked'] and v['peer'] is None, 'idle')
        stream = matching(events, 'social', event='player_trade')
        check([e['trade'] for e in stream] == FLOW[seat], 'trade stream')
        revisions = [start['revision']] + [e['trade_revision'] for e in stream]
        check(revisions == sorted(set(revisions)), 'trade revisions')
        check(all(e['epoch'] == start['epoch'] for e in stream), 'trade epoch')
        check(not any(e['offers'] for e in matching(events, 'social')), 'stream disclosed quote')
        posts = matching(events, 'request', path='api/player-trade')
        actions = matching(events, 'intent')
        check(len(actions) == len(posts), 'unmatched request')
        for action, post in zip(actions, posts):
            check(post['mono'] <= action['mono'] and action['epoch'] == start['epoch']
                  and action['entry'] == start['entry'], 'request scope')
        closed = one(events, 'exchange', tag='cancelled')
        check(closed['status'] == FLOW[seat][-1] and closed['mono'] > right and
              not closed['locked'] and not closed['buttons'], 'terminal')
        if seat == 'E':
            before = one(events, 'exchange', tag='outside')
            tried = one(events, 'exchange', tag='tried')
            check(before['status'] == 'idle' and before['mono'] < left < tried['mono'] < right,
                  'third party order')
            check(all(not v['offers'] and not v['buttons'] for v in views), 'third party UI')
            for v in (tried, closed):
                check(v['peer'] == 'A' and v['matches'] and v['busy'] and
                      v['status'] == 'rejected' and not v['locked'] and
                      v['allowed'] == ['invite'], 'busy notice')
        else:
            peer = 'D' if seat == 'A' else 'A'
            opened, retained = (one(events, 'exchange', tag=t) for t in ('opened', 'retained'))
            check(opened['mono'] < left < retained['mono'] < right and
                  opened['revision'] == retained['revision'], 'displaced pair')
            for v in (opened, retained):
                check(v['status'] == 'open' and v['peer'] == peer and v['matches'] and
                      v['locked'] and v['unquoted'] and 'cancel' in v['buttons'] and
                      set(v['buttons']) <= {'cancel', 'gold', 'item'} and
                      set(v['allowed']) == {'cancel', 'item', 'gold'}, 'empty pair')


def verify_packets(seat, initial, cancelled):
    delta = {}
    for direction in ('send', 'receive'):
        for op in range(0xa8, 0xb0):
            key = f'{direction}:{op}'
            count = cancelled.get('zone:'+key, 0) - initial.get('zone:'+key, 0)
            if count:
                delta[key] = count
    check(delta == TRAFFIC[seat], 'trade traffic')


def verify():
    last = {s: snapshot(f'10ab-02/{s}-final')['epoch'] + 2 for s in SEATS}
    for n in (1, 2, 3, 4):
        seats = 'AD' if n == 4 else SEATS
        build = '51602659' if n == 4 else '0da076a6'
        run = f'7r-0{n}'
        rows = [json.loads(line) for line in (ROOT/f'multi-{run}/timeline.ndjson').read_text().splitlines()]
        check({r['seat'] for r in rows} == set(seats), 'unexpected seat')
        check(not any(r['kind'] in ('pageerror', 'denied') for r in rows), 'page failure')
        if n == 3:
            verify_flow(rows)
        for seat in seats:
            events = [r for r in rows if r['seat'] == seat]
            start = one(events, 'start')
            check(start['epoch'] == last[seat], 'continuity')
            for path in SOURCES:
                folder, file = path.split('/')
                check(start[folder][file] == digest(build, path), 'source version')
            steps = {1: [], 2: ['api/move'] * MOVES[seat],
                     4: ['api/move'] * (4 if seat == 'A' else 0),
                     3: ['api/player-trade'] * sum(k == seat for k, _, _ in INTENTS)}[n]
            login = ['api/login', 'api/characters/select']
            paths = login + steps + ['api/logout']
            if n > 1:
                paths += login + ['api/logout']
            requests = matching(events, 'request')
            replies = matching(events, 'response')
            check([r['path'] for r in requests] == paths == [r['path'] for r in replies], 'POSTs')
            check(all(q['mono'] < r['mono'] and r['status'] == 200
                      for q, r in zip(requests, replies)), 'HTTP')
            baseline = snapshot(f'10ab-02/{seat}-final')
            audits = matching(events, 'audit')
            check([a['tag'] for a in audits if a['phase'] == 'online'] ==
                  [v['tag'] for v in matching(events, 'exchange')], 'audit coverage')
            check([a['tag'] for a in audits if a['phase'] == 'offline'] ==
                  ([] if n == 1 else ['firstoff']) + ['off' if n >= 3 else 'closed'], 'logout')
            for a in audits:
                tag = a['tag']
                state = snapshot(f'{run}/{seat}-{tag}')
                check(state['epoch'] == a['epoch'] and state['entry_generation'] == a['entry']
                      and not a['pending'] and state['pending'] is None, 'scope')
                if a['phase'] == 'offline':
                    check(state['phase'] == 'offline' and a['connections'] == 0 and
                          not state['world']['player'], 'offline')
                    continue
                v = one(events, 'exchange', tag=tag)
                check(a['connections'] == 1 and v['epoch'] == a['epoch'] and v['empty'] and
                      v['journals'] and state['social']['trade'] == v['status'] and
                      state['social']['trade_revision'] == v['revision'] and
                      not state['social']['offers'], 'snapshot')
                ref = deepcopy(baseline)
                player = ref['world']['player']
                if n >= 3 or tag == 'meeting':
                    player['cell'] = MEET
                motion = [
                    m for m in state['latest'] if m['slot'] == 0]
                check(len(motion) == 1, 'owner motion')
                if n == 4 and seat == 'A' and tag in ('kelly', 'meeting'):
                    src, dst = ([125, 99], [126, 99]) if tag == 'kelly' else ([118, 99], MEET)
                    check(motion[0]['cell'] == src and motion[0]['target'] == dst, 'last step')
                elif tag == 'walked':
                    check(n == 2 and motion[0]['target'] == MEET and
                          one(events, 'arrival')['segments'] == MOVES[seat], 'walk')
                    player['cell'] = state['world']['player']['cell']
                else:
                    check(motion[0]['target'] == motion[0]['cell'] == player['cell'], 'position')
                check(persistent(state) == persistent(ref), 'asset mismatch')
                if n == 1 and seat == 'A':
                    check(state['social']['friends'] == 0, 'filtered first list')
                elif v['status'] == 'idle':
                    compare(seat, ref, state)
            if n == 3:
                verify_packets(seat, snapshot(f'{run}/{seat}-initial')['packet_counts'],
                               snapshot(f'{run}/{seat}-cancelled')['packet_counts'])
            if n == 4:
                check([a['tag'] for a in audits] ==
                      ['initial', 'kelly', 'meeting', 'firstoff', 'final', 'off'], 'return route')
                check([e['valid'] for e in matching(events, 'distance')] == [True, True], 'distance')
                other = 'A' if seat == 'D' else 'D'
                for tag in ('meeting', 'final'):
                    state = snapshot(f'{run}/{seat}-{tag}')
                    partner = snapshot(f'{run}/{other}-{tag}')['world']['player']
                    seen = [r for r in state['world']['entities'].values() if r['kind'] == 3
                            and r['name'] == partner['name'] and r['id'] == partner['entity_id']]
                    expected = [118, 99] if tag == 'meeting' and other == 'A' else MEET
                    check(len(seen) == 1 and seen[0]['cell'] == expected and
                          seen[0].get('target', seen[0]['cell']) == MEET, 'remote last step')
            release = one(events, 'released')
            check(release['epoch'] == audits[-1]['epoch'] and
                  release['mono'] > replies[-1]['mono'] and
                  release['mono'] > audits[-1]['mono'] > requests[-1]['mono'], 'release')
            last[seat] = release['epoch'] + 1
    return last


if __name__ == '__main__':
    try:
        print('7R verified, expected offline epochs', verify())
    except Mismatch as err:
        sys.exit(str(err))
    except (OSError, ValueError, KeyError, TypeError, IndexError, subprocess.CalledProcessError):
        sys.exit('7R evidence missing or invalid')
