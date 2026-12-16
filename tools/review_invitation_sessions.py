"""Check the local 7f, 10m and 10n evidence. No credentials, payloads or live I/O."""
from itertools import groupby
import json
import sys

from review_client_saves import ROOT, Mismatch, check, compare, persistent, snapshot


# C8 includes roster queries. Counts are aggregate observations, not delivery ACKs.
CASES = {
    '7f-01': {'C': (248, [('sender', 1, 0)]),
              'D': (45, [('received', 0, 1), ('refresh', 0, 1), ('expired', 0, 1)])},
    '10m-01': {'A': (1717, [('response', 2, 2)]), 'D': (40, [('response', 1, 1)])},
    '10n-01': {'A': (1722, [('after', 2, 1)]),
               'E': (38, [('preview', 0, 1), ('later', 0, 1), ('timeout', 0, 1), ('after', 0, 1)])},
}
LOGIN = ['api/login', 'api/characters/select']
INVITE = 'api/guild/invite'
MEMBERS = 'api/guild/members'


def requests(run, seat):
    if run == '7f-01':
        first = ['api/party'] if seat == 'C' else []
    else:
        first = [MEMBERS, INVITE, INVITE] if seat == 'A' else [INVITE] * (1 if seat == 'E' else 2)
    return LOGIN + first + ['api/logout'] + LOGIN + ([MEMBERS] if seat == 'A' else []) + ['api/logout']


def verify(run, rows, load=snapshot):
    case = CASES[run]
    check(set(r['seat'] for r in rows) == set(case), 'seats')
    check(not any(r['kind'] in ('requestfailed', 'pageerror') for r in rows), 'page or transport error')
    audits = {}
    for seat, (epoch, steps) in case.items():
        events = [r for r in rows if r['seat'] == seat]
        posts = [r for r in events if r['kind'] == 'request']
        expected = requests(run, seat)
        check([r['path'] for r in posts] == expected, 'requests')
        check([(r['path'], r['status']) for r in events if r['kind'] == 'response']
              == [(path, 200) for path in expected], 'responses')
        edges = [(r['epoch'], r['ready_edge']) for r in events if 'ready_edge' in r]
        check([k for k, _ in groupby(edges)] == [(e, ready) for e in (epoch, epoch+2)
                                                for ready in (True, False)], 'login or refresh')
        check([r['epoch'] for r in events if r['kind'] == 'released'] == [epoch+3], 'release')
        marks = [r for r in events if r['kind'] == 'audit']
        steps = [('start', 0, 0)] + steps + [('relog', 0, 0)]
        if seat == 'A':
            steps.append(('final', 1, 1))
        check([m['tag'] for m in marks] == [step[0] for step in steps] + ['out'], 'sequence')
        baseline = load(f'{run}/{seat}-start')
        for mark, (tag, sent, received) in zip(marks, steps):
            state = load(f'{run}/{seat}-{tag}')
            second = tag in ('relog', 'final')
            check(mark['epoch'] == state['epoch'] == epoch + 2*second and
                  mark['entry'] == state['entry_generation'] == (9 if second else 4) and
                  mark['phase'] == state['phase'] == 'online' and mark['pending'] is False and
                  mark['map'] == '057' and mark['connections'] == 1, 'audit scope')
            check(persistent(state) == persistent(baseline), 'save changes')
            if second:
                compare(seat, baseline, state)
            social = state['social']
            check(social['party_invite'] is (tag in ('received', 'refresh')), 'party visibility')
            check(social['party_op'] == ('sent_unconfirmed' if tag == 'sender' else None), 'party operation')
            opcode = 201 if run == '7f-01' else 200
            for direction, value in [('send', sent), ('receive', received)]:
                check(state['packet_counts'].get(f'zone:{direction}:{opcode}', 0) == value, 'zone count')
            audits[seat, tag] = mark['mono']
        out = load(f'{run}/{seat}-out')
        check(marks[-1]['connections'] == 0 and marks[-1]['phase'] == out['phase'] == 'offline'
              and marks[-1]['epoch'] == out['epoch'] == epoch+3 and out['pending'] is None, 'logout')
    if run == '7f-01':
        notices = [r for r in rows if r['seat'] == 'D' and r.get('event') == 'party_state']
        check([r['party_invite'] for r in notices] == [True, False], 'local deadline events')
        start, end = (r['mono'] for r in notices)
        check(start < audits['D', 'received'] < audits['D', 'refresh'] < end < audits['D', 'expired'],
              'refresh boundary')
        check(30 <= end-start < 31, 'local deadline')
        return len(audits), 'local removal', round(end-start, 3)
    posts = [r for r in rows if r['kind'] == 'request' and r['path'] == INVITE]
    peer = 'D' if run == '10m-01' else 'E'
    check([r['seat'] for r in posts] == ['A', 'A'] + [peer]*(2 if peer == 'D' else 1), 'invite order')
    start = posts[1]['mono']
    if peer == 'D':
        check(start < posts[2]['mono'] < posts[3]['mono'] < audits['D', 'response'], 'decline order')
        return len(audits), 'confirmation gap', round(posts[3]['mono']-start, 3)
    check(start < posts[2]['mono'] < audits['E', 'preview'] < audits['E', 'later']
          < start+30 < audits['E', 'timeout'] < audits['E', 'after'], 'no answer window')
    return len(audits), 'window without recipient send', round(audits['E', 'after']-start, 3)


if __name__ == '__main__':
    try:
        for run in CASES:
            with (ROOT/f'multi-{run}'/'timeline.ndjson').open(encoding='utf8') as source:
                count, label, seconds = verify(run, list(map(json.loads, source)))
            print(run, count, 'online audits OK,', label, seconds, 's')
    except Mismatch as exc:
        sys.exit('Invitation audit mismatch: '+str(exc))
    except (KeyError, IndexError, ValueError, TypeError, OSError):
        sys.exit('Missing or malformed local invitation evidence')
