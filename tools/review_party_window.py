"""Replay private 7s-01 browser observations. No body, name or credential output."""
import json
from math import ceil
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest


BASE = {'A': '7r-04/A-final', 'D': '7r-04/D-final', 'E': '7r-03/E-final'}
WINDOW = ['received', 'before', 'restored', 'near']
OPS = {'A': ('invite', 'invalidated'), 'D': ('decline', 'sent_unconfirmed'), 'E': (None, None)}


def check_window(events, sent, answer):
    marks = [one(events, 'answer', tag=t) for t in WINDOW]
    check(len({(r['epoch'], r['entry'], r['revision'], r['ticket'], r['until'])
               for r in marks}) == 1, 'same invitation across refresh')
    edges = [r for r in events if r.get('ready_edge') is True and r['epoch'] == marks[0]['epoch']]
    check(len(edges) == 2 and
          edges[0]['mono'] < sent < marks[0]['mono'] < marks[1]['mono'] < edges[1]['mono'] <
          marks[2]['mono'] < marks[3]['mono'] < answer, 'refresh order')
    for m in marks:
        check(type(m['ticket']) is int and type(m['until']) is int and type(m['left']) is int
              and m['left'] == ceil((m['until'] - m['bridge']) / 1000)
              and m['buttons'] == ['accept', 'decline'] and m['fromA'], 'visible local window')
    a, b, c, d = (m['left'] for m in marks)
    check(30 >= a > b > c > d >= 1 and d <= 5, 'remaining seconds')
    check(25 < answer - sent < 30 and answer * 1000 < marks[0]['until'], 'late manual decline')
    check(one(events, 'answer', tag='after')['bridge'] > marks[0]['until'], 'past deadline')
    return [a, b, c, d]


def verify(rows, load=snapshot):
    check(set(r['seat'] for r in rows) == set(BASE), 'seats')
    check(not any(r['kind'] in ('requestfailed', 'denied', 'pageerror') for r in rows), 'browser')
    intents = matching(rows, 'intent')
    check([(r['seat'], r['action'], r['to']) for r in intents] ==
          [('A', 'invite', 'D'), ('D', 'decline', 'A')], 'manual actions')
    sent, answer = (r['mono'] for r in intents)
    checks = {}
    for seat, reference in BASE.items():
        ev = [r for r in rows if r['seat'] == seat]
        baseline = load(reference)
        start = one(ev, 'start')
        for path in ('web/social-ui.js', 'web/world-player.js', 'gateway/social_party_session.py'):
            folder, name = path.split('/')
            check(start[folder][name] == digest('e1ed6f46', path), 'source')
        epoch = baseline['epoch'] + 3
        check(start['epoch'] == epoch-1 and one(ev, 'released')['epoch'] == epoch+3, 'lease')
        login = ['api/login', 'api/characters/select']
        paths = login + (['api/party'] if seat != 'E' else []) + ['api/logout'] + login + ['api/logout']
        check([r['path'] for r in matching(ev, 'request')] == paths, 'request sequence')
        check([(r['path'], r['status']) for r in matching(ev, 'response')] ==
              [(p, 200) for p in paths], 'HTTP results')
        if seat != 'E':
            intent = one(ev, 'intent')
            check(one(ev, 'request', path='api/party')['mono'] <= intent['mono'] <
                  one(ev, 'response', path='api/party')['mono'] and
                  (intent['epoch'], intent['entry']) == (epoch, 4), 'scope')
        if seat == 'D':
            checks['remaining'] = check_window(ev, sent, answer)
        tags = ['initial'] + (WINDOW if seat == 'D' else ['waiting', 'during']) + ['result', 'after']
        check([r['tag'] for r in matching(ev, 'answer')] == tags + ['final'], 'panel coverage')
        check([r['tag'] for r in matching(ev, 'audit')] == tags + ['firstoff', 'final', 'off'], 'audits')
        for tag in tags + ['final']:
            screen = one(ev, 'answer', tag=tag)
            audit = one(ev, 'audit', tag=tag)
            state = load(f'7s-01/{seat}-{tag}')
            social = state['social']
            scope = (epoch+2, 9) if tag == 'final' else (epoch, 4)
            for r in (screen, audit):
                check((r['epoch'], r['entry']) == scope and r['phase'] == 'online', 'panel session')
            check((state['epoch'], state['entry_generation']) == scope and audit['connections'] == 1
                  and screen['shown'] and not screen['overflow'] and screen['journals']
                  and screen['seen'] == sorted(set(BASE)-{seat}), 'visible and connected')
            check(persistent(state) == persistent(baseline), 'asset or position change')
            if tag in ('initial', 'final'):
                compare(seat, baseline, state)
            active = tag in WINDOW
            check(all(screen[k] is active for k in ('notice', 'pageInvite', 'fromA')) and
                  social['party_invite'] is active and not screen['expired'] and
                  not social['party_size'] and not social['party_messages'] and
                  social['party_op'] == screen['status'], 'party visibility')
            if not active:
                check(all(screen[k] is None for k in ('until', 'ticket', 'left')) and
                      screen['buttons'] == [], 'private ticket')
            if tag in ('result', 'after'):
                check(screen['mono'] > answer and (screen['operation'], screen['status']) == OPS[seat]
                      and screen['rejected'] is (seat == 'A') and screen['declined'] is (seat == 'D'),
                      'manual result')
            else:
                check(not screen['rejected'] and not screen['declined'], 'premature result')
            if seat == 'E':
                check(screen['operation'] is None and screen['status'] is None, 'observer')
            if seat == 'A' and tag in ('waiting', 'during'):
                check(sent < screen['mono'] < answer and screen['status'] == 'sent_unconfirmed',
                      'sender pending')
        for tag, offset in [('firstoff', 1), ('off', 3)]:
            state = load(f'7s-01/{seat}-{tag}')
            check(state['phase'] == 'offline' and state['pending'] is None and
                  state['epoch'] == epoch + offset and not state['world']['player'] and
                  one(ev, 'audit', tag=tag)['connections'] == 0, 'logout')
        before, after = [load(f'7s-01/{seat}-{tag}')['packet_counts'] for tag in ('initial', 'after')]
        for direction in ('send', 'receive'):
            key = f'zone:{direction}:201'
            check(after.get(key, 0) - before.get(key, 0) == int(seat != 'E'), 'C9 count')
        if seat == 'E':
            check(all(not (r['party_op'] or r['party_invite'] or r['party_size'] or
                           r['party_messages']) for r in matching(ev, 'social')), 'observer stream')
    checks['request_gap_seconds'] = round(answer-sent, 3)
    return checks


if __name__ == '__main__':
    try:
        with (ROOT/'multi-7s-01'/'timeline.ndjson').open(encoding='utf8') as stream:
            print(json.dumps(verify(list(map(json.loads, stream)))))
    except Mismatch as err:
        sys.exit(str(err))
    except (ValueError, KeyError, IndexError, TypeError, OSError, subprocess.CalledProcessError):
        sys.exit('Invalid or missing party evidence')
