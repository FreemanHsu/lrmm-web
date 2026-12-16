"""Replay 7s-01 and 7ak-01 observations. No body, name or credential output."""
from copy import deepcopy
import json
from math import ceil
import subprocess
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot
from review_guild_sessions import matching, one
from review_remote_appearances import digest


BASE = {'A': '7r-04/A-final', 'D': '7r-04/D-final', 'E': '7r-03/E-final'}
BOUND = {'A':'8au-01/A-final','D':'8au-01/D-final','E':'7aj-01/E-final'}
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


def verify(rows, load=snapshot, *, bound=False):
    baseline_refs = BOUND if bound else BASE
    run, revision = ('7ak-01','a81113ef') if bound else ('7s-01','e1ed6f46')
    check(set(r['seat'] for r in rows) == set(baseline_refs), 'seats')
    check(not any(r['kind'] in ('requestfailed', 'denied', 'pageerror') for r in rows), 'browser')
    intents = matching(rows, 'intent')
    check([(r['seat'], r['action'], r['to']) for r in intents] ==
          [('A', 'invite', 'D'), ('D', 'decline', 'A')], 'manual actions')
    sent, answer = (r['mono'] for r in intents)
    checks = {}
    for seat, reference in baseline_refs.items():
        ev = [r for r in rows if r['seat'] == seat]
        baseline = load(reference)
        start = one(ev, 'start')
        for path in ('web/social-ui.js', 'web/world-player.js', 'gateway/social_party_session.py'):
            folder, name = path.split('/')
            check(start[folder][name] == digest(revision, path), 'source')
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
            state = load(f'{run}/{seat}-{tag}')
            social = state['social']
            scope = (epoch+2, 9) if tag == 'final' else (epoch, 4)
            for r in (screen, audit):
                check((r['epoch'], r['entry']) == scope and r['phase'] == 'online', 'panel session')
            check((state['epoch'], state['entry_generation']) == scope and audit['connections'] == 1
                  and screen['shown'] and not screen['overflow'] and screen['journals']
                  and screen['seen'] == sorted(set(baseline_refs)-{seat}), 'visible and connected')
            check(persistent(state) == persistent(baseline), 'asset or position change')
            if tag in ('initial', 'final'):
                compare(seat, baseline, state)
            active = tag in WINDOW
            if bound and active:
                owner = load(f'{run}/A-initial')['world']['player']
                remote = state['world']['entities']['3:'+str(owner['entity_id'])]
                check(seat=='D' and remote['name']==owner['name'] and remote['kind']==3
                      and remote['cell']==owner['cell']==[117,99] and
                      type(screen['peerGeneration']) is int and
                      remote['entry_generation']==screen['peerGeneration']==screen['visibleA']>0,
                      'inviter appearance')
            elif bound:
                check(screen['peerGeneration'] is None,'private invitation')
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
            state = load(f'{run}/{seat}-{tag}')
            check(state['phase'] == 'offline' and state['pending'] is None and
                  state['epoch'] == epoch + offset and not state['world']['player'] and
                  one(ev, 'audit', tag=tag)['connections'] == 0, 'logout')
        before, after = [load(f'{run}/{seat}-{tag}')['packet_counts'] for tag in ('initial', 'after')]
        for direction in ('send', 'receive'):
            key = f'zone:{direction}:201'
            check(after.get(key, 0) - before.get(key, 0) == int(seat != 'E'), 'C9 count')
        if seat == 'E':
            check(all(not (r['party_op'] or r['party_invite'] or r['party_size'] or
                           r['party_messages']) for r in matching(ev, 'social')), 'observer stream')
    checks['request_gap_seconds'] = round(answer-sent, 3)
    if bound:
        marks = [r for r in rows if r['kind']=='answer' and r['tag'] in WINDOW]
        check(len({m['peerGeneration'] for m in marks})==1 and 29<answer-sent<30
              and checks['remaining'][-1]==1,'last second')
        checks['remaining_at_submit_ms'] = round(marks[0]['until'] - answer*1000)
    return checks


def check_appearance(rows):
    from functools import lru_cache
    load = lru_cache(maxsize=None)(snapshot)
    result = verify(rows,load,bound=True)
    for seat,tag,field,value in [
        ('D','received','peerGeneration',None),('D','before','peerGeneration',True),
        ('D','restored','visibleA',0),('D','near','left',2),
        ('D','restored','until',0),('D','after','expired',True),
        ('A','result','rejected',False),('E','during','peerGeneration',9),
        ('E','after','pageInvite',True),('D','final','buttons',['accept'])]:
        changed = deepcopy(rows)
        one([r for r in changed if r['seat']==seat],'answer',tag=tag)[field] = value
        try:
            verify(changed,load,bound=True)
        except Mismatch:
            continue
        check(False,'accepted modified panel evidence')
    return dict(result, rejected_variants=10)


if __name__ == '__main__':
    try:
        check(sys.argv[1:] in ([],['--bound'],['--runtime']),'arguments')
        with (ROOT/'multi-7s-01'/'timeline.ndjson').open(encoding='utf8') as stream:
            print(json.dumps(verify(list(map(json.loads, stream)))))
        if sys.argv[1:]:
            with (ROOT/'multi-7ak-01'/'timeline.ndjson').open(encoding='utf8') as stream:
                print(json.dumps(check_appearance(list(map(json.loads,stream)))))
        if sys.argv[1:]==['--runtime']:
            from review_counter_pair import audit
            from review_trade_history import TAILS
            from review_tree_survey import review
            audit()
            review(True,tails=dict(TAILS,A=2021,D=251,E=150))
    except Mismatch as err:
        sys.exit(str(err))
    except (ValueError, KeyError, IndexError, TypeError, OSError, subprocess.CalledProcessError):
        sys.exit('Invalid or missing party evidence')
